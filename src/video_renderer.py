import asyncio
import base64
from functools import lru_cache
import html
import os
import time
import wave
import numpy as np
from PIL import Image
from pathlib import Path
import edge_tts
from google import genai
from google.genai import types
from moviepy import AudioFileClip, VideoClip, concatenate_videoclips
from playwright.sync_api import sync_playwright

GEMINI_TTS_MODELS = ["gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts"]
GEMINI_VOICE_NAME = "Orus"

EDGE_VOICE_NAME = "es-CO-GonzaloNeural"
EDGE_VOICE_RATE = "+11%"


def _save_pcm_wav(pcm_bytes: bytes, out_wav: Path):
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_bytes)


def _synthesize_gemini_tts(text: str, out_wav: Path) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    prompt = (
        "Lee exactamente este texto en español latinoamericano (acento colombiano suave), "
        "con tono conversacional, seguro, natural y con buen ritmo para un video corto:\n\n"
        f"{text}"
    )

    configs = [
        types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=GEMINI_VOICE_NAME
                    )
                )
            ),
        ),
        types.GenerateContentConfig(response_modalities=["AUDIO"]),
    ]

    for model_name in GEMINI_TTS_MODELS:
        for cfg in configs:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=cfg,
                )
                for part in response.candidates[0].content.parts:
                    if getattr(part, "inline_data", None) and part.inline_data.data:
                        _save_pcm_wav(part.inline_data.data, out_wav)
                        return True
            except Exception as exc:
                print(f"[TTS] {model_name} intento falló: {exc}")
    return False


async def _synthesize_edge_tts(text: str, out_mp3: Path):
    communicate = edge_tts.Communicate(
        text=text, voice=EDGE_VOICE_NAME, rate=EDGE_VOICE_RATE
    )
    await communicate.save(str(out_mp3))


def _synthesize_all(scenes: list[dict], work: Path, prefer_gemini: bool = True) -> list[str]:
    audio_paths: list[str] = []
    for idx, scene in enumerate(scenes):
        wav_path = work / f"scene_{idx}.wav"
        if prefer_gemini and _synthesize_gemini_tts(scene["voiceover"], wav_path):
            audio_paths.append(str(wav_path))
            if idx < len(scenes) - 1:
                time.sleep(21)  # Respetar límite Free Tier de 3 RPM
        else:
            mp3_path = work / f"scene_{idx}.mp3"
            asyncio.run(_synthesize_edge_tts(scene["voiceover"], mp3_path))
            audio_paths.append(str(mp3_path))
    return audio_paths


# Images are original editorial illustrations bundled with the repository.
# No image-generation, stock-photo or paid network dependency at runtime.
_VISUALS = {
    "Software a la medida": ("software", "SOFTWARE A LA MEDIDA"),
    "Automatización RPA": ("rpa", "AUTOMATIZACIÓN"),
    "Inteligencia artificial": ("ia", "INTELIGENCIA ARTIFICIAL"),
    "APIs e integraciones": ("api", "APIs E INTEGRACIONES"),
    "Cloud y despliegue": ("cloud", "CLOUD Y DESPLIEGUE"),
    "Soporte y seguridad web": ("security", "SEGURIDAD Y SOPORTE"),
}

@lru_cache(maxsize=8)
def _visual_uri(service: str) -> str:
    key, _ = _VISUALS.get(service, ("", "TECNOLOGÍA"))
    if not key:
        return ""
    try:
        path = Path(__file__).with_name(f"visual_{key}.png")
        return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    except OSError:
        return ""  # An absent image never prevents a valid editorial reel.


def _visual_hero(service: str, position: str) -> str:
    uri = _visual_uri(service)
    _, label = _VISUALS.get(service, ("", "TECNOLOGÍA"))
    if uri:
        visual = f'<img src="{uri}" alt="Ilustración editorial de {html.escape(label)}" />'
    else:
        # A deterministic, self-contained graphic fallback, never a remote URL.
        visual = """<svg viewBox="0 0 876 450" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustración de un proceso digital">
        <defs><linearGradient id="vbg"><stop stop-color="#142238"/><stop offset="1" stop-color="#263F51"/></linearGradient></defs>
        <rect width="876" height="450" fill="url(#vbg)"/>
        <path d="M180 224H690 M430 224V112 M430 224V337" stroke="#7798B0" stroke-width="4" fill="none" stroke-dasharray="11 12"/>
        <rect x="80" y="165" width="230" height="120" rx="24" fill="#152A40" stroke="#F4A263" stroke-width="3"/>
        <rect x="566" y="165" width="230" height="120" rx="24" fill="#152A40" stroke="#56CCD3" stroke-width="3"/>
        <rect x="331" y="80" width="210" height="290" rx="30" fill="#0B1424" stroke="#6B91AA" stroke-width="3"/>
        <path d="M380 153H492 M380 205H492 M380 257H462" stroke="#56CCD3" stroke-width="9" stroke-linecap="round"/>
        <path d="M145 206H245 M145 241H223 M626 206H735 M626 241H705" stroke="#A7B9CE" stroke-width="8" stroke-linecap="round"/>
        <circle cx="436" cy="327" r="16" fill="#F4A263"/></svg>"""
    return f'<div class="hero {position}">{visual}<span class="visual-label">ILUSTRACIÓN · {html.escape(label)}</span></div>'


def _render_scene_html(scene: dict, scene_index: int = 0, phase: int = 2, service: str = "") -> str:
    kind = ("hook", "problem", "solution", "close")[scene_index % 4]
    section = ("EL GANCHO", "DIAGNÓSTICO", "LA SOLUCIÓN", "EL OBJETIVO")[scene_index % 4]
    head = str(scene.get("headline", ""))
    part = str(scene.get("highlight", ""))
    headline = html.escape(head)
    highlight = html.escape(part)
    if highlight and highlight in headline:
        headline = headline.replace(highlight, f'<span class="accent">{highlight}</span>', 1)
    heading_size = 84 if len(head) <= 42 else 70 if len(head) <= 62 else 58
    voice = str(scene.get("voiceover", ""))
    caption_size = 31 if len(voice) <= 135 else 28 if len(voice) <= 200 else 24
    body_html = ""
    sub = str(scene.get("subtext", ""))
    if kind == "hook":
        body_html += _visual_hero(service, "hero-hook")
    if sub and kind != "close":
        body_html += f'<p class="subtext">{html.escape(sub)}</p>'
    if kind == "problem":
        labels = scene.get("terminal_lines") or []
        cards = "".join(
            f'<div class="diagnostic-row"><span class="state-symbol state-{i}">{("01", "02", "03")[i]}</span><div class="state-text">{html.escape(line)}</div></div>'
            for i, line in enumerate(labels[:3])
        )
        body_html += f'<div class="diagnostic"><div class="micro-label">MAPA DEL PROCESO · EJEMPLO</div>{cards}</div>'
    if kind == "solution":
        cards = ""
        for i, step in enumerate((scene.get("steps") or [])[:3]):
            # Avoid displaying prefixed numbering twice; retain meaningful text.
            chunks = step.split(" ", 1)
            label = chunks[1] if len(chunks) == 2 and chunks[0].rstrip(".):").isdigit() else step
            cards += f'<div class="step-card"><span class="step-num">{i+1:02d}</span><span class="step-txt">{html.escape(label)}</span></div>'
        body_html += f'<div class="steps-wrap">{cards}</div>'
    if kind == "close":
        body_html += _visual_hero(service, "hero-close")
        if scene.get("cta_button"):
            body_html += f'<div class="cta-btn">{html.escape(scene["cta_button"])}</div>'
    captions = html.escape(voice)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Grotesk:wght@700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{width:1080px;height:1920px;background:radial-gradient(ellipse at 80% 15%,#273A50,#0B1424 68%);color:#EDF4FD;
     font-family:'DM Sans',Arial,sans-serif;padding:120px 120px 320px 84px;display:flex;flex-direction:column;overflow:hidden;position:relative;}}
  body[data-kind="problem"] {{background:radial-gradient(ellipse at 90% 30%,#31262E,#0B1424 65%);}}
  body[data-kind="solution"] {{background:radial-gradient(ellipse at 80% 29%,#173D47,#0B1424 60%);}}
  body[data-kind="close"] {{background:radial-gradient(ellipse at 20% 25%,#352B29,#0B1424 68%);}}
  .top-bar {{height:112px;flex:none;display:flex;flex-direction:column;justify-content:space-between;position:relative;}}
  .brand {{font-family:'Space Grotesk',Arial,sans-serif;font-size:31px;letter-spacing:2px;text-transform:uppercase;
    font-weight:700;display:flex;align-items:center;gap:19px;}}
  .brand::before {{content:"";height:40px;width:9px;border-radius:5px;background:#F4A263;}}
  .section {{display:flex;justify-content:space-between;align-items:center;color:#F4A263;font-size:22px;letter-spacing:2.6px;font-weight:700;}}
  .section span:last-child {{color:#94A9BF;}}
  .scene-track {{position:absolute;left:84px;right:120px;top:247px;height:8px;border-radius:5px;background:#34475E;}}
  .main {{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:27px;margin:42px 0 24px;}}
  .main h1 {{font-family:'Space Grotesk','DM Sans',Arial,sans-serif;font-size:{heading_size}px;line-height:1.06;letter-spacing:-1px;text-wrap:balance;overflow-wrap:anywhere;}}
  .accent {{color:#F4A263;}}
  body[data-kind="solution"] .accent {{color:#56CCD3;}}
  .subtext {{font-size:36px;color:#BCD0E0;line-height:1.28;overflow-wrap:anywhere;}}
  .hero {{flex-shrink:1;min-height:230px;height:460px;border-radius:32px;position:relative;overflow:hidden;display:flex;
          background:#142238;box-shadow:0 22px 56px rgba(0,0,0,.38);border:1px solid rgba(194,215,230,.18);}}
  .hero-close {{height:390px;}}
  .hero img,.hero svg {{width:100%;height:100%;object-fit:cover;display:block;}}
  .hero-close img {{object-position:58% 52%;}}
  .visual-label {{position:absolute;top:22px;left:22px;color:#EDF4FD;padding:13px 18px;background:#102035;
    border:1px solid #3B536A;border-radius:12px;font-size:18px;font-weight:700;letter-spacing:1px;max-width:calc(100% - 44px);}}
  .diagnostic {{border-radius:30px;border:1px solid #41566C;background:linear-gradient(140deg,#243B51,#102034);
      padding:32px 30px;display:flex;flex-direction:column;gap:20px;}}
  .micro-label {{color:#A6BDD0;font-size:22px;font-weight:700;letter-spacing:2px;padding:4px 8px 8px;}}
  .diagnostic-row,.step-card {{display:flex;align-items:center;gap:22px;background:rgba(8,20,35,.75);border:1px solid #3C5269;
      border-radius:20px;min-height:111px;padding:20px 24px;transition:opacity .14s linear;}}
  .diagnostic-row:last-child {{border-color:#F4A263;background:#352B2B;}}
  .state-symbol,.step-num {{flex:none;width:76px;height:76px;border-radius:38px;display:grid;place-items:center;font-weight:700;
        font-size:32px;border:3px solid #56CCD3;background:#163D4A;color:#56CCD3;}}
  .state-1,.state-2 {{border-color:#F4A263;background:#3E3029;color:#F4A263;}}
  .state-text,.step-txt {{font-size:36px;line-height:1.2;font-weight:500;overflow-wrap:anywhere;}}
  .steps-wrap {{display:flex;flex-direction:column;gap:22px;position:relative;}}
  .step-card {{position:relative;min-height:132px;background:linear-gradient(120deg,#20394D,#102134);border-color:#3A6971;}}
  .step-card:not(:last-child)::after {{content:"";position:absolute;height:22px;width:3px;left:61px;top:100%;background:#56CCD3;}}
  .cta-btn {{background:#F4A263;color:#0B1424;font-weight:700;font-size:36px;line-height:1.18;text-align:center;padding:26px 30px;
       border-radius:18px;overflow-wrap:anywhere;}}
  .caption-box {{flex:none;border-top:1px solid #34465B;padding:20px 3px 0;color:#DCE9F6;font-size:{caption_size}px;line-height:1.27;overflow-wrap:anywhere;}}
  .caption-label {{color:#94A9BF;font-size:18px;letter-spacing:2px;margin-bottom:10px;font-weight:700;}}
  body[data-phase="0"] .diagnostic-row:nth-child(n+3),body[data-phase="0"] .step-card:nth-child(n+2),
  body[data-phase="0"] .cta-btn,body[data-phase="0"] .subtext {{opacity:.16;}}
  body[data-phase="1"] .diagnostic-row:last-child,body[data-phase="1"] .step-card:last-child {{opacity:.18;}}
</style></head><body data-kind="{kind}" data-phase="{phase}">
  <div class="top-bar"><div class="brand">Advance Solutions</div><div class="section"><span>{section}</span><span>0{scene_index+1}/04</span></div></div>
  <div class="scene-track"></div>
  <div class="main"><h1>{headline}</h1>{body_html}</div>
  <div class="caption-box"><div class="caption-label">EN PALABRAS CLARAS</div>{captions}</div>
</body></html>"""


def _animated_scene(frame_paths: list[str], duration: float, scene_index: int) -> VideoClip:
    """Revelación progresiva y barra fluida; conserva el tamaño vertical Full HD."""
    frames = [np.array(Image.open(path).convert("RGB")) for path in frame_paths]
    if any(frame.shape != (1920, 1080, 3) for frame in frames):
        raise ValueError("Las escenas deben ser 1080x1920 RGB")
    n = len(frames)
    period = duration / n

    def render_frame(t):
        t = max(0.0, min(float(t), duration))
        idx = min(n - 1, int(t / period))
        elapsed = t - idx * period
        # Transición breve, sin flashes. El texto nuevo permanece el resto de la fase.
        if idx > 0 and elapsed < 0.14:
            alpha = elapsed / 0.14
            image = np.asarray(frames[idx - 1] * (1 - alpha) + frames[idx] * alpha, dtype=np.uint8)
        else:
            image = frames[idx].copy()
        progress = (scene_index + min(1.0, t / duration)) / 4
        width = int(876 * progress)
        image[247:255, 84:84 + width] = (242, 140, 56)
        return image

    return VideoClip(frame_function=render_frame, duration=duration)


def build_reel_video(scenes: list[dict], out_mp4: str = "output/reel.mp4", prefer_gemini: bool = True, service: str = "") -> str:
    work = Path("renders")
    work.mkdir(parents=True, exist_ok=True)
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)

    audio_paths = _synthesize_all(scenes, work, prefer_gemini=prefer_gemini)
    clips = []
    audio_clips = []
    final = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for idx, scene in enumerate(scenes):
                # El gancho y cierre tienen dos momentos; el diagnóstico y los tres pasos, tres.
                phases = (0, 1, 2) if idx in (1, 2) else (0, 2)
                page.set_content(_render_scene_html(scene, idx, phases[0], service), wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                page.evaluate("Promise.all(Array.from(document.images).map(img => img.decode()))")
                images = []
                for phase in phases:
                    page.evaluate("(phase) => { document.body.dataset.phase = String(phase) }", phase)
                    page.wait_for_timeout(160)
                    path = str(work / f"scene_{idx}_{phase}.png")
                    page.screenshot(path=path)
                    images.append(path)

                audio_clip = AudioFileClip(audio_paths[idx])
                audio_clips.append(audio_clip)
                duration = max(audio_clip.duration + 0.35, 3.0)
                clips.append(_animated_scene(images, duration, idx).with_audio(audio_clip))
            browser.close()

        final = concatenate_videoclips(clips, method="compose")
        final.write_videofile(
            out_mp4, fps=30, codec="libx264", audio_codec="aac",
            preset="medium", threads=4,
        )
    finally:
        if final is not None:
            final.close()
        for clip in clips:
            clip.close()
        for audio in audio_clips:
            audio.close()
    return out_mp4

