import asyncio
import html
import os
import time
import wave
from pathlib import Path
import edge_tts
from google import genai
from google.genai import types
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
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


def _render_scene_html(scene: dict) -> str:
    tag = html.escape(scene.get("tag", ""))
    headline = html.escape(scene.get("headline", ""))
    highlight = html.escape(scene.get("highlight", ""))
    if highlight and highlight in headline:
        headline_html = headline.replace(
            highlight, f'<span class="accent">{highlight}</span>', 1
        )
    else:
        headline_html = headline

    body_html = ""
    if scene.get("subtext"):
        body_html += f'<p class="subtext">{html.escape(scene["subtext"])}</p>'

    if scene.get("terminal_lines"):
        t_title = html.escape(scene.get("terminal_title", "advance-solutions / flow"))
        lines_html = "".join(
            f'<div class="term-line"><span class="prompt">&gt;</span> {html.escape(line)}</div>'
            for line in scene["terminal_lines"]
        )
        body_html += f"""
        <div class="terminal-card">
          <div class="term-header">
            <span class="dots"><i></i><i></i><i></i></span>
            <span class="term-title">{t_title}</span>
          </div>
          <div class="term-body">{lines_html}</div>
        </div>
        """

    if scene.get("steps"):
        steps_html = ""
        for s in scene["steps"]:
            parts = s.split(" ", 1)
            num = html.escape(parts[0])
            txt = html.escape(parts[1] if len(parts) > 1 else "")
            steps_html += f'<div class="step-card"><span class="step-num">{num}</span><span class="step-txt">{txt}</span></div>'
        body_html += f'<div class="steps-wrap">{steps_html}</div>'

    if scene.get("cta_button"):
        body_html += f'<div class="cta-btn">{html.escape(scene["cta_button"])}</div>'

    captions = html.escape(scene.get("voiceover", ""))

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px;
    height: 1920px;
    background: radial-gradient(circle at 80% 15%, #142237 0%, #0B1424 60%);
    color: #E9EFF8;
    font-family: 'DM Sans', sans-serif;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 130px 120px 430px 84px;
  }}
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid rgba(233,239,248,0.12);
    padding-bottom: 24px;
  }}
  .brand {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 26px;
    letter-spacing: 3px;
    color: #C7D3E3;
    text-transform: uppercase;
  }}
  .tag-pill {{
    background: rgba(242, 140, 56, 0.14);
    border: 1px solid #F28C38;
    color: #F4A263;
    padding: 10px 22px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 22px;
    font-weight: 600;
  }}
  .main {{
    display: flex;
    flex-direction: column;
    gap: 36px;
    margin: auto 0;
  }}
  h1 {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 66px;
    line-height: 1.12;
    color: #E9EFF8;
  }}
  .accent {{ color: #F28C38; }}
  .subtext {{
    font-size: 38px;
    line-height: 1.35;
    color: #C7D3E3;
  }}
  .terminal-card {{
    background: #101E30;
    border: 1px solid rgba(233,239,248,0.14);
    border-radius: 24px;
    overflow: hidden;
    box-shadow: 0 24px 60px rgba(0,0,0,0.45);
  }}
  .term-header {{
    background: #142237;
    padding: 20px 28px;
    display: flex;
    align-items: center;
    gap: 20px;
    border-bottom: 1px solid rgba(233,239,248,0.10);
  }}
  .dots {{ display: flex; gap: 10px; }}
  .dots i {{
    width: 16px; height: 16px; border-radius: 50%; display: inline-block;
    background: #F28C38; opacity: 0.85;
  }}
  .dots i:nth-child(2) {{ background: #F4A263; opacity: 0.65; }}
  .dots i:nth-child(3) {{ background: #8195AB; opacity: 0.55; }}
  .term-title {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 24px;
    color: #8195AB;
  }}
  .term-body {{
    padding: 32px 30px;
    display: flex;
    flex-direction: column;
    gap: 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 30px;
    line-height: 1.4;
    color: #E9EFF8;
  }}
  .prompt {{ color: #F28C38; margin-right: 12px; }}
  .steps-wrap {{ display: flex; flex-direction: column; gap: 20px; }}
  .step-card {{
    background: #101E30;
    border: 1px solid rgba(233,239,248,0.12);
    border-radius: 22px;
    padding: 26px 30px;
    display: flex;
    align-items: center;
    gap: 24px;
  }}
  .step-num {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 42px;
    color: #F28C38;
    min-width: 68px;
  }}
  .step-txt {{
    font-size: 34px;
    line-height: 1.3;
    color: #E9EFF8;
  }}
  .cta-btn {{
    background: #F28C38;
    color: #101827;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 36px;
    font-weight: 700;
    padding: 30px 36px;
    border-radius: 20px;
    text-align: center;
    margin-top: 12px;
  }}
  .caption-box {{
    background: rgba(16, 30, 48, 0.92);
    border-left: 6px solid #F28C38;
    border-radius: 14px;
    padding: 22px 28px;
    font-size: 30px;
    line-height: 1.35;
    color: #E9EFF8;
  }}
</style>
</head>
<body>
  <div class="top-bar">
    <div class="brand">Advance Solutions</div>
    <div class="tag-pill">{tag}</div>
  </div>
  <div class="main">
    <h1>{headline_html}</h1>
    {body_html}
  </div>
  <div class="caption-box">{captions}</div>
</body>
</html>"""


def build_reel_video(scenes: list[dict], out_mp4: str = "output/reel.mp4", prefer_gemini: bool = True) -> str:
    work = Path("renders")
    work.mkdir(parents=True, exist_ok=True)
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)

    audio_paths = _synthesize_all(scenes, work, prefer_gemini=prefer_gemini)

    clips = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})

        for idx, scene in enumerate(scenes):
            audio_path = audio_paths[idx]
            img_path = str(work / f"scene_{idx}.png")

            html_str = _render_scene_html(scene)
            page.set_content(html_str, wait_until="networkidle")
            page.screenshot(path=img_path)

            audio_clip = AudioFileClip(audio_path)
            duration = max(audio_clip.duration + 0.35, 3.0)
            img_clip = ImageClip(img_path).with_duration(duration).with_audio(audio_clip)
            clips.append(img_clip)

        browser.close()

    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(
        out_mp4,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        threads=4,
    )
    return out_mp4

