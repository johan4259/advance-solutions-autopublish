from datetime import datetime, timezone, timedelta
from content_generator import generate_daily_content
from publishers import publish_to_instagram_reel, publish_to_linkedin
from sheets_client import append_history_row, fetch_history, get_worksheet
from video_renderer import build_reel_video

DAYS_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def main():
    ws = get_worksheet()
    history = fetch_history(ws)
    content = generate_daily_content(history)

    mp4_path = build_reel_video(
        content["reel_scenes"], out_mp4="output/reel.mp4",
        prefer_gemini=content.get("_source") != "reserve",
        service=content["servicio"],
    )

    li_ok = True
    ig_ok = True
    notes = []

    try:
        li_id = publish_to_linkedin(content["linkedin_post"], mp4_path)
        notes.append(f"LI OK ({li_id})")
    except Exception as exc:
        li_ok = False
        notes.append(f"LI Error: {exc}")

    try:
        ig_id = publish_to_instagram_reel(mp4_path, content["ig_caption"])
        notes.append(f"IG OK ({ig_id})")
    except Exception as exc:
        ig_ok = False
        notes.append(f"IG Error: {exc}")

    bogota_tz = timezone(timedelta(hours=-5))
    now_co = datetime.now(bogota_tz)
    date_str = now_co.strftime("%Y-%m-%d")
    day_name = DAYS_ES[now_co.weekday()]
    status = "Publicado" if (li_ok and ig_ok) else "Pendiente"

    append_history_row(
        ws,
        [
            date_str,
            day_name,
            content["servicio"],
            content["tema"],
            content["hook"],
            status,
            " | ".join(notes),
        ],
    )

    if not (li_ok and ig_ok):
        raise RuntimeError(" | ".join(notes))


if __name__ == "__main__":
    main()

