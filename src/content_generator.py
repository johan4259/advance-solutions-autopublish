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

PRIMARY_MODEL = "gemini-3.8-flash"
RESERVE_TOPICS = [
  [
    1,
    "Conciliar facturas sin copiar celdas",
    "¿Cuántas horas pierdes conciliando facturas en Excel?",
    "Conciliación hecha a mano",
    "Cuando cada factura se compara manualmente, un error de digitación puede ocultar una diferencia de pago.",
    "Número y proveedor",
    "Importe y vencimiento",
    "Excepciones para revisión",
    "Unifica los archivos con un identificador de factura",
    "Compara importes y fechas mediante reglas verificables",
    "Envía solo las diferencias a revisión"
  ],
  [
    3,
    "Pedidos duplicados entre sistemas",
    "¿Tu tienda vende una vez y registra el pedido dos veces?",
    "Pedidos sin identidad única",
    "Cuando un sistema reintenta el envío y el otro crea otro registro, el equipo termina corrigiendo inventarios y facturas.",
    "Evento recibido",
    "Clave de pedido repetida",
    "Riesgo: inventario inconsistente",
    "Define un identificador único por pedido",
    "Registra los eventos procesados antes de confirmar",
    "Reintenta solo los eventos que quedaron pendientes"
  ],
  [
    0,
    "Aprobaciones que se pierden por correo",
    "¿Sabes quién tiene pendiente la próxima aprobación de tu solicitud?",
    "Aprobaciones sin trazabilidad",
    "Si las solicitudes viven en correos sueltos, nadie tiene una vista confiable del responsable actual ni de los tiempos.",
    "Solicitud sin estado",
    "Responsable desconocido",
    "Impacto: retrasos evitables",
    "Centraliza las solicitudes con su responsable",
    "Define reglas de escalamiento y plazos",
    "Muestra el historial de decisiones y pendientes"
  ],
  [
    2,
    "Clasificar solicitudes con revisión humana",
    "¿Tu equipo revisa el mismo tipo de mensaje todos los días?",
    "Bandeja saturada de solicitudes",
    "Clasificar tickets a mano consume tiempo y puede ocultar asuntos urgentes entre mensajes de baja prioridad.",
    "Categorías definidas",
    "Confianza de clasificación",
    "Revisión de casos inciertos",
    "Define categorías con ejemplos reales anonimizados",
    "Prueba el clasificador con casos no vistos",
    "Envía predicciones inciertas a revisión humana"
  ],
  [
    4,
    "Despliegues con reversión comprobada",
    "¿Qué pasa si una actualización rompe tu sistema en producción?",
    "Despliegues sin plan de retorno",
    "Publicar una versión sin poder volver atrás puede convertir un cambio pequeño en una interrupción prolongada del servicio.",
    "Versión estable identificada",
    "Pruebas de salud",
    "Ruta de recuperación",
    "Conserva una versión conocida y estable",
    "Prueba el despliegue en un entorno separado",
    "Define y ensaya el procedimiento de reversión"
  ],
  [
    5,
    "Permisos de cuentas que nadie revisa",
    "¿Tienes usuarios que todavía pueden acceder después de cambiar de rol?",
    "Permisos acumulados sin control",
    "Cuando las cuentas conservan privilegios anteriores, aumenta el riesgo de acceso innecesario y se complica cualquier auditoría.",
    "Roles por función",
    "Permisos sobrantes",
    "Registro de cambios",
    "Inventaría accesos y asigna responsables",
    "Aplica permisos mínimos según la función",
    "Programa revisiones y registra las correcciones"
  ],
  [
    1,
    "Reportes mensuales sin archivos dispersos",
    "¿Cada cierre de mes empieza buscando cuál Excel es el definitivo?",
    "Versiones que no coinciden",
    "Los reportes elaborados con copias dispersas pueden mezclar cifras de distintos cortes sin que el equipo se dé cuenta.",
    "Fuente de datos definida",
    "Fecha de corte visible",
    "Errores de versión",
    "Establece una fuente y un corte único",
    "Valida totales y campos obligatorios",
    "Entrega el reporte con sus controles de calidad"
  ],
  [
    3,
    "Integraciones con alertas de fallos",
    "¿Te enteras de que una integración falló cuando ya reclama el cliente?",
    "Errores que nadie monitorea",
    "Una integración que falla silenciosamente deja datos incompletos aunque el resto de las aplicaciones parezca funcionar con normalidad.",
    "Último envío confirmado",
    "Datos pendientes",
    "Alerta por fallos",
    "Registra cada envío y su resultado",
    "Define reintentos con límites",
    "Alerta cuando una falla requiere intervención"
  ],
  [
    0,
    "Inventario actualizado en tiempo real",
    "¿Tu equipo promete productos que el inventario todavía muestra disponibles?",
    "Existencias sin coordinación",
    "Si ventas y almacén trabajan con registros separados, una reserva puede no reflejarse a tiempo en el resto de la operación.",
    "Producto y unidad",
    "Estado de reserva",
    "Movimientos auditables",
    "Centraliza el registro de existencias",
    "Registra reservas y movimientos por separado",
    "Valida la disponibilidad antes de confirmar"
  ],
  [
    2,
    "Extracción de datos verificable",
    "¿Un documento digital termina convertido en horas de digitación?",
    "Documentos sin estructura",
    "Leer cada formulario manualmente ralentiza el proceso; confiar ciegamente en la extracción automática también puede introducir errores.",
    "Campos esperados",
    "Valores extraídos",
    "Validación por excepción",
    "Define los campos y sus formatos",
    "Extrae datos y conserva referencia al original",
    "Valida reglas y revisa casos ambiguos"
  ],
  [
    4,
    "Recuperación de copias de seguridad",
    "¿Sabes si tus copias de seguridad realmente se pueden restaurar?",
    "Copias sin pruebas de recuperación",
    "Tener archivos respaldados no demuestra que una aplicación pueda volver a funcionar con ellos después de un fallo.",
    "Respaldo reciente",
    "Restauración de prueba",
    "Tiempo de recuperación",
    "Define qué datos requieren respaldo",
    "Ensaya la restauración en un entorno aislado",
    "Documenta tiempos y resultados de recuperación"
  ],
  [
    5,
    "Alertas de vencimiento de certificados",
    "¿Una fecha olvidada puede dejar inaccesible tu plataforma?",
    "Certificados sin seguimiento",
    "Cuando un certificado expira sin aviso, los usuarios pueden perder acceso a servicios y el equipo debe reaccionar de urgencia.",
    "Certificado y dominio",
    "Fecha de vencimiento",
    "Responsable de renovación",
    "Inventaría certificados y responsables",
    "Configura alertas antes del vencimiento",
    "Valida la renovación y registra el cambio"
  ]
]


def _normal(value):
    import unicodedata
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", str(value).casefold()) if not unicodedata.combining(c)).split())


def _seen(history, field, value):
    return any(_normal(row.get(field, "")) == _normal(value) for row in history)


def _validate_content(data, history):
    if not isinstance(data, dict):
        raise ValueError("Contenido no es objeto JSON")
    for key in ("servicio", "tema", "hook", "linkedin_post", "ig_caption"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Campo inválido: {key}")
    if data["servicio"] not in SERVICES:
        raise ValueError("Servicio no reconocido")
    if history and _normal(data["servicio"]) == _normal(history[-1].get("Servicio / Pilar", "")):
        raise ValueError("Servicio consecutivo")
    if _seen(history, "Tema", data["tema"]) or _seen(history, "Hook Principal", data["hook"]):
        raise ValueError("Tema o gancho ya publicado")
    scenes = data.get("reel_scenes")
    if not isinstance(scenes, list) or len(scenes) != 4:
        raise ValueError("Se requieren cuatro escenas")
    for scene in scenes:
        if not isinstance(scene, dict):
            raise ValueError("Escena inválida")
        for key in ("tag", "headline", "highlight", "voiceover"):
            if not isinstance(scene.get(key), str) or not scene[key].strip():
                raise ValueError(f"Escena sin {key}")
        for key in ("subtext", "terminal_title", "cta_button"):
            if key in scene and not isinstance(scene[key], str):
                raise ValueError(f"Campo de escena inválido: {key}")
    for idx, key in ((1, "terminal_lines"), (2, "steps")):
        lines = scenes[idx].get(key)
        if not isinstance(lines, list) or len(lines) != 3 or not all(isinstance(x, str) and x.strip() for x in lines):
            raise ValueError(f"Escena sin tres {key}")
    if not scenes[0].get("subtext") or not scenes[3].get("cta_button"):
        raise ValueError("Falta entrada o cierre")
    return data


def _available_models(client):
    discovered = []
    try:
        for model in client.models.list():
            name = (getattr(model, "name", "") or "").removeprefix("models/")
            actions = getattr(model, "supported_actions", []) or []
            if (
                name.startswith("gemini-") and "flash" in name
                and ("generateContent" in actions or "generate_content" in actions)
                and not any(part in name for part in ("tts", "image", "audio", "live", "robotics", "embedding", "preview", "experimental", "-exp"))
                and name != PRIMARY_MODEL
            ):
                discovered.append(name)
    except Exception as e:
        print(f"[Gemini] No se pudo listar modelos ({type(e).__name__}); se usa el modelo principal.")
    discovered = sorted(set(discovered), key=lambda name: ("lite" not in name, name))
    return [PRIMARY_MODEL, *discovered[:2]]


def _generate_with_models(client, prompt, config, history):
    for model in _available_models(client):
        for attempt in range(2 if model == PRIMARY_MODEL else 1):
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                data = _validate_content(_parse_json_response(response.text or ""), history)
                print(f"[Gemini] Contenido válido con {model}")
                return data
            except genai_errors.APIError as e:
                code = getattr(e, "code", None)
                print(f"[Gemini] {model}, intento {attempt + 1}: HTTP {code}")
                if code not in (408, 429, 500, 502, 503, 504, 529):
                    break
                if model == PRIMARY_MODEL and attempt == 0:
                    time.sleep(8)
            except Exception as e:
                print(f"[Gemini] {model}: {type(e).__name__}; probando alternativa.")
                break
    return None


def _reserve_content(history):
    last = _normal(history[-1].get("Servicio / Pilar", "")) if history else ""
    for idx, topic, hook, problem, detail, line1, line2, line3, step1, step2, step3 in RESERVE_TOPICS:
        service = SERVICES[idx]
        if _normal(service) == last or _seen(history, "Tema", topic) or _seen(history, "Hook Principal", hook):
            continue
        post = (
            f"{hook}\n\n{detail}\n\n"
            "No es necesario reemplazar todo el sistema para resolverlo. Conviene empezar por el cuello de botella real, entender qué datos utiliza el equipo y definir qué resultado necesita la operación.\n\n"
            f"Una solución técnica podría comenzar así:\n"
            f"1. {step1}. El objetivo es reducir ambigüedades antes de automatizar.\n"
            f"2. {step2}. Contrasta el resultado con casos reales de prueba, incluyendo registros incompletos y excepciones.\n"
            f"3. {step3}. Define quién interviene cuando el proceso requiere revisión.\n\n"
            "Antes de escalar, mide el tiempo del proceso y la cantidad de incidencias con una muestra representativa. Compara esos resultados con la situación inicial y documenta las decisiones. La tecnología debe simplificar la operación, no añadir otro problema.\n\n"
            "¿Este punto está afectando a tu equipo? En Advance Solutions diseñamos soluciones a la medida del negocio. https://advance-solutions.vercel.app/\n"
            "#Automatización #TransformaciónDigital #AdvanceSolutions"
        )
        data = {
            "servicio": service,
            "tema": topic,
            "hook": hook,
            "linkedin_post": post,
            "ig_caption": f"{hook} {detail} Hablemos de cómo resolverlo. Cotiza en el enlace de la bio. #Tecnología #Automatización #Empresas #TransformaciónDigital #AdvanceSolutions",
            "reel_scenes": [
                {"tag": "HOOK", "headline": topic, "highlight": " ".join(topic.split()[-2:]), "subtext": "Un problema real de negocio", "voiceover": hook},
                {"tag": "01 · EL PROBLEMA", "headline": problem, "highlight": " ".join(problem.split()[-2:]), "terminal_title": "advance-solutions / diagnostico", "terminal_lines": [line1, line2, line3], "voiceover": detail},
                {"tag": "02 · ARQUITECTURA", "headline": "Tres pasos para resolverlo", "highlight": "Tres pasos", "steps": [f"01 {step1}", f"02 {step2}", f"03 {step3}"], "voiceover": f"Primero, {step1[0].lower() + step1[1:]}. Luego, {step2[0].lower() + step2[1:]}. Y finalmente, {step3[0].lower() + step3[1:]}."},
                {"tag": "03 · ADVANCE SOLUTIONS", "headline": "Construimos soluciones, no solo código.", "highlight": "soluciones", "cta_button": "Cotiza tu proyecto en el link de la bio", "voiceover": "Si esto te está pasando, hablemos. En Advance Solutions diseñamos tecnología para resolver tu problema."},
            ],
        }
        print(f"[Reserva] Tema validado: {topic}")
        return _validate_content(data, history)
    raise RuntimeError("No quedan temas de reserva inéditos; revisar el banco editorial antes de publicar.")


def _parse_json_response(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()
    return json.loads(cleaned)


def generate_daily_content(history: list[dict]) -> dict:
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
    try:
        with genai.Client(
            api_key=os.environ["GEMINI_API_KEY"],
            http_options=types.HttpOptions(timeout=20000, retry_options=types.HttpRetryOptions(attempts=1)),
        ) as client:
            content = _generate_with_models(client, prompt, config, history)
            if content is not None:
                return content
    except Exception as e:
        print(f"[Gemini] Servicio no disponible ({type(e).__name__}).")
    print("[Reserva] Activando contenido editorial sin dependencia de Gemini.")
    content = _reserve_content(history)
    content["_source"] = "reserve"
    return content

