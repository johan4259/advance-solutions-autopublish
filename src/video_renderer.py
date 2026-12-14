import asyncio
import html
from pathlib import Path
import edge_tts
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
from playwright.sync_api import sync_playwright

VOICE_NAME = "es-CO-GonzaloNeural"
VOICE_RATE = "+11%"


async def _synthesize_all(scenes: list[dict], work: Path):
    for idx, scene in enumerate(scenes):
        out_mp3 = str(work / f"scene_{idx}.mp3")
        communicate = edge_tts.Communicate(
            text=scene["voiceover"], voice=VOICE_NAME, rate=VOICE_RATE
        )
        await communicate.save(out_mp3)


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
    padding: 150px 84px 230px 84px;
  }}
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid rgba(233,239,248,0.12);
    padding-bottom: 28px;
  }}
  .brand {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 28px;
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
    font-size: 24px;
    font-weight: 600;
  }}
  .main {{
    display: flex;
    flex-direction: column;
    gap: 44px;
    margin: auto 0;
  }}
  h1 {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 74px;
    line-height: 1.12;
    color: #E9EFF8;
  }}
  .accent {{ color: #F28C38; }}
  .subtext {{
    font-size: 40px;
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
    padding: 22px 28px;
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
    padding: 36px 32px;
    display: flex;
    flex-direction: column;
    gap: 22px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 32px;
    line-height: 1.4;
    color: #E9EFF8;
  }}
  .prompt {{ color: #F28C38; margin-right: 12px; }}
  .steps-wrap {{ display: flex; flex-direction: column; gap: 24px; }}
  .step-card {{
    background: #101E30;
    border: 1px solid rgba(233,239,248,0.12);
    border-radius: 22px;
    padding: 30px 34px;
    display: flex;
    align-items: center;
    gap: 28px;
  }}
  .step-num {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 46px;
    color: #F28C38;
    min-width: 72px;
  }}
  .step-txt {{
    font-size: 36px;
    line-height: 1.3;
    color: #E9EFF8;
  }}
  .cta-btn {{
    background: #F28C38;
    color: #101827;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 38px;
    font-weight: 700;
    padding: 34px 40px;
    border-radius: 20px;
    text-align: center;
    margin-top: 16px;
  }}
  .caption-box {{
    background: rgba(16, 30, 48, 0.88);
    border-left: 6px solid #F28C38;
    border-radius: 14px;
    padding: 24px 30px;
    font-size: 32px;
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


def build_reel_video(scenes: list[dict], out_mp4: str = "output/reel.mp4") -> str:
    work = Path("renders")
    work.mkdir(parents=True, exist_ok=True)
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)

    # 1) Generar todos los audios antes de abrir Playwright para evitar conflicto de event loop
    asyncio.run(_synthesize_all(scenes, work))

    clips = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})

        for idx, scene in enumerate(scenes):
            audio_path = str(work / f"scene_{idx}.mp3")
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
