import json
import os
import time
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import errors as genai_errors
from google.genai import types


SERVICES = [
    "Software a la medida",
    "Automatización RPA",
    "Inteligencia artificial",
    "APIs e integraciones",
    "Cloud y despliegue",
    "Soporte y seguridad web",
]

FALLBACK_MODELS = [
    "gemini-3.8-flash",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]


def _call_gemini_with_fallback(
    client: genai.Client,
    prompt: str,
    config: types.GenerateContentConfig,
) -> str:
    last_err = None
    for model_name in FALLBACK_MODELS:
        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                if response and response.text:
                    print(f"[Gemini] Respuesta generada con {model_name} (intento {attempt})")
                    return response.text
                raise RuntimeError(f"Respuesta vacía de {model_name}")
            except genai_errors.ServerError as e:
                last_err = e
                wait = 10 * attempt
                print(
                    f"[Gemini] {model_name} devolvió error de servidor (intento {attempt}/3): {e}. "
                    f"Reintentando en {wait}s..."
                )
                time.sleep(wait)
            except genai_errors.APIError as e:
                code = getattr(e, "code", None)
                last_err = e
                if code == 404:
                    print(f"[Gemini] {model_name} no disponible (404). Probando siguiente modelo...")
                    break
                if code in (429, 500, 503, 504):
                    wait = 15 * attempt
                    print(
                        f"[Gemini] {model_name} devolvió {code} (intento {attempt}/3). "
                        f"Reintentando en {wait}s..."
                    )
                    time.sleep(wait)
                else:
                    raise
    raise last_err or RuntimeError("No se pudo obtener respuesta de ningún modelo de Gemini.")


def _parse_json_response(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()
    return json.loads(cleaned)


def generate_daily_content(history: list[dict]) -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    bogota_tz = timezone(timedelta(hours=-5))
    now_co = datetime.now(bogota_tz)
    today_str = now_co.strftime("%Y-%m-%d")

    past_topics = [
        f"- [{h.get('Servicio / Pilar', '')}] {h.get('Tema', '')} | Hook: {h.get('Hook Principal', '')}"
        for h in history[-30:]
        if h.get("Tema")
    ]
    past_block = "\n".join(past_topics) if past_topics else "Ninguno aún."

    last_service = history[-1].get("Servicio / Pilar", "") if history else ""

    prompt = f"""Eres el estratega de contenido y director creativo de Advance Solutions ([https://advance-solutions.vercel.app/](https://advance-solutions.vercel.app/)).
Fecha actual (Colombia): {today_str}

Servicios de Advance Solutions:
{", ".join(SERVICES)}

Enfoque obligatorio de la marca:
- "Construimos soluciones, no solo código."
- "Cada solución parte del problema del negocio, no de una tecnología de moda."
- Tono consultivo, cercano (tuteo respetuoso), técnico pero claro para gerentes, empresas y emprendedores en Latinoamérica.
- PROHIBIDO contenido genérico tipo "Top 5 herramientas de IA" o frases vacías.

Reglas clave para el voiceover del video (MUY IMPORTANTE):
- Escribe como alguien hablando directo a cámara en un Reel, NO como un artículo leído.
- Usa frases cortas, preguntas directas y pausas naturales con comas y puntos suspensivos ("Mira lo que pasa...", "¿Te ha pasado que...", "El problema no es ese...").
- Evita palabras rebuscadas o acartonadas ("desenlace", "en aras de", "coadyuvar"). Usa español latinoamericano natural y ágil.

Temas y hooks ya usados (PROHIBIDO REPETIR tema, ángulo o servicio consecutivo; el último fue "{last_service}"):
{past_block}

Investiga problemas reales y concretos que viven empresas en crecimiento (operación, ventas, integraciones, seguridad, automatización, IA aplicada) y elige UN tema nuevo y específico.
Genera la respuesta ÚNICAMENTE en formato JSON válido con esta estructura exacta:
{{
  "servicio": "Uno de los 6 servicios",
  "tema": "Título corto y específico (máx 8 palabras)",
  "hook": "Frase gancho de fricción real (máx 18 palabras)",
  "linkedin_post": "Post completo para LinkedIn (150-240 palabras, gancho fuerte en la primera línea, 3 puntos concretos de negocio/arquitectura, cierre con pregunta y link [https://advance-solutions.vercel.app/](https://advance-solutions.vercel.app/), máximo 4 hashtags al final).",
  "ig_caption": "Descripción corta para Instagram Reels (máx 70 palabras + CTA al link de la bio + 5 hashtags relevantes).",
  "reel_scenes": [
    {{
      "tag": "HOOK",
      "headline": "Frase corta impactante (máx 9 palabras)",
      "highlight": "2-4 palabras clave de headline para resaltar en naranja",
      "subtext": "Subtítulo breve de contexto (máx 10 palabras)",
      "voiceover": "Gancho hablado directo y natural, con ritmo de Reel y pregunta o afirmación fuerte (10-16 palabras)."
    }},
    {{
      "tag": "01 · EL PROBLEMA",
      "headline": "Cuál es el cuello de botella real (máx 8 palabras)",
      "highlight": "2-3 palabras clave",
      "terminal_title": "advance-solutions / diagnostico",
      "terminal_lines": [
        "Linea tecnica corta 1",
        "Linea tecnica corta 2",
        "Impacto: dato o consecuencia real"
      ],
      "voiceover": "Explicación conversacional y directa del problema operativo, usando frases cortas (18-26 palabras)."
    }},
    {{
      "tag": "02 · ARQUITECTURA",
      "headline": "Cómo se resuelve paso a paso (máx 8 palabras)",
      "highlight": "2-3 palabras clave",
      "steps": [
        "01 Paso uno corto",
        "02 Paso dos corto",
        "03 Paso tres corto"
      ],
      "voiceover": "Explicación ágil y natural de cómo se resuelve en 3 pasos claros (22-30 palabras)."
    }},
    {{
      "tag": "03 · ADVANCE SOLUTIONS",
      "headline": "Construimos soluciones, no solo código.",
      "highlight": "soluciones",
      "cta_button": "Cotiza tu proyecto en el link de la bio",
      "voiceover": "Cierre cercano invitando a escribirnos o cotizar en Advance Solutions (12-18 palabras)."
    }}
  ]
}}
"""

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.75,
    )
    raw_text = _call_gemini_with_fallback(client, prompt, config)
    return _parse_json_response(raw_text)
