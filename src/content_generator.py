import json
import os
import re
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
  [0,"Cotizaciones que se enfrían en WhatsApp","El cliente pidió precio el lunes. El viernes, nadie le respondió.","Cotización sin seguimiento","Una consulta puede quedar perdida entre conversaciones, archivos y personas. No falta interés: falta un proceso visible.","Consulta recibida","Responsable sin asignar","Seguimiento vencido","Registra consulta, responsable y fecha","Muestra pendientes en una bandeja única","Avisa antes de que venza el plazo"],
  [1,"Devoluciones que nadie termina de cerrar","¿La devolución está autorizada, recibida o todavía en camino?","La devolución sin estado","Cuando cada área tiene una versión diferente del caso, responderle al cliente implica llamar a tres personas.","Estado comercial","Estado de bodega","Estado de reembolso","Define los estados del caso","Registra cada cambio con responsable","Muestra solo los casos retrasados"],
  [2,"IA que dice no sé","Una IA útil no necesita responderlo todo. Necesita saber cuándo escalar.","Respuestas sin respaldo","Un asistente de empresa debe distinguir la información comprobada de lo que no puede responder con seguridad.","Pregunta del usuario","Fuente autorizada","Escalar si falta evidencia","Limita las fuentes al conocimiento aprobado","Prueba preguntas ambiguas y fuera de alcance","Deriva las dudas a una persona"],
  [3,"Leads que se quedan en un formulario","Tu formulario funciona. El problema empieza después de enviar.","Leads sin seguimiento","Si una consulta llega al correo, pero nunca se refleja en el CRM, es difícil saber quién la atendió y qué ocurrió.","Formulario enviado","Registro en CRM ausente","Responsable pendiente","Define un identificador por consulta","Conecta el formulario con el CRM","Registra el resultado y alerta ante fallos"],
  [4,"Tu página necesita un simulacro","No esperes a que la web falle para comprobar cómo avisaría.","Fallo sin aviso","Un servicio puede parecer disponible por fuera mientras una función crítica está fallando.","Página responde","Proceso interno falla","Alerta sin configurar","Prueba una función clave con datos ficticios","Define una señal de salud comprobable","Asigna un responsable para cada alerta"],
  [5,"La cuenta que todos usan","Si diez personas usan la misma cuenta, ¿quién hizo el cambio?","Cambios sin autor","Compartir una cuenta borra la trazabilidad y hace difícil retirar el acceso cuando alguien sale del equipo.","Usuario compartido","Acción sin autor","Acceso difícil de revocar","Crea cuentas individuales","Asigna permisos por función","Conserva un historial de cambios"],
  [0,"Un tablero que sí mueve decisiones","Un tablero bonito que nadie usa no está ayudando al negocio.","Indicadores sin acción","Una gráfica sirve cuando el equipo sabe qué decisión debe tomar si el indicador cambia.","Indicador visible","Umbral acordado","Responsable de la acción","Elige una decisión que se repite","Define un dato y su umbral","Vincula el resultado con una acción"],
  [1,"El cierre de caja explicado","Si el cierre de caja no cuadra, no empieces copiando más datos.","Diferencias sin identificar","Antes de automatizar, importa identificar qué movimientos faltan, sobran o tienen un importe distinto.","Movimiento de caja","Registro del sistema","Diferencia por revisar","Identifica cada movimiento","Cruza importes y referencias","Separa las excepciones para revisión"],
  [2,"IA para encontrar información interna","Antes de comprar otra herramienta de IA, formula esta pregunta: ¿dónde está la información correcta?","Fuentes dispersas","Un asistente no mejora un proceso si obtiene información de documentos obsoletos o contradictorios.","Documento vigente","Fuente de la respuesta","Dato sin confirmar","Identifica documentos autorizados y vigentes","Prueba preguntas con respuestas conocidas","Solicita revisión si falta información"],
  [3,"Cuando dos listas dicen cosas distintas","¿Ventas y soporte hablan del mismo cliente, pero con correos diferentes?","Identidad duplicada","Sin una clave estable, dos sistemas pueden registrar al mismo cliente como si fueran personas distintas.","ID de cliente","Correo y contacto","Conflicto detectado","Define una clave de identidad estable","Reconcilia coincidencias dudosas","Registra cambios entre sistemas"],
  [4,"Tu sistema tarda más cada mes","Una página lenta no siempre necesita un servidor más caro.","Cuello de botella invisible","Puede haber consultas repetidas, recursos pesados o una integración lenta. Aumentar capacidad sin medir no revela qué falla.","Tiempo de respuesta","Consulta lenta","Recurso pesado","Mide las rutas que usa el cliente","Identifica la espera dominante","Optimiza y compara antes de escalar"],
  [5,"El enlace que no debió compartirse","¿Cualquiera con el enlace puede ver esa carpeta de clientes?","Documentos con acceso abierto","Compartir documentos es útil; dejar permisos abiertos innecesariamente expone información que debería tener acceso limitado.","Acceso por enlace","Datos de clientes","Permiso sin responsable","Revisa el alcance del enlace","Aplica acceso por función","Audita cambios y retira permisos sobrantes"],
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


# Editorial objectives and scene tags are internal metadata, not public copy.
_INTERNAL_LABEL = re.compile(
    r"^(?:el |la )?(?:gancho(?: principal)?|hook|objetivo(?: editorial)?|"
    r"cta|call to action|llamada a la accion|copy|caption|"
    r"voiceover|voz en off|narracion|escena(?: [0-9]+)?)"
    r"(?:\s*[:：–—-]|\s*$)", re.IGNORECASE
)


def _reject_editorial_label(text):
    for line in str(text).splitlines():
        normalized = _normal(line).strip(" *#_-•>`")
        normalized = normalized.replace("**", "").replace("__", "")
        normalized = re.sub(r"^\d{1,2}[.)]?\s+", "", normalized)
        if _INTERNAL_LABEL.match(normalized):
            raise ValueError("Etiqueta editorial interna en texto público")


def _validate_content(data, history):
    if not isinstance(data, dict):
        raise ValueError("Contenido no es objeto JSON")
    for key in ("servicio", "tema", "hook", "linkedin_post", "ig_caption"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Campo inválido: {key}")
    for key in ("linkedin_post", "ig_caption", "hook", "tema"):
        _reject_editorial_label(data[key])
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
        for key in ("headline", "voiceover", "highlight", "subtext", "cta_button"):
            if scene.get(key):
                _reject_editorial_label(scene[key])
        for key in ("subtext", "terminal_title", "cta_button"):
            if key in scene and not isinstance(scene[key], str):
                raise ValueError(f"Campo de escena inválido: {key}")
    for idx, key in ((1, "terminal_lines"), (2, "steps")):
        lines = scenes[idx].get(key)
        if not isinstance(lines, list) or len(lines) != 3 or not all(isinstance(x, str) and x.strip() for x in lines):
            raise ValueError(f"Escena sin tres {key}")
        for line in lines:
            _reject_editorial_label(line)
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
        # Alterna intención editorial sin cambiar el formato que consume el renderer.
        slot = len(history) % 3
        intros = (
            f"{hook}\n\n{detail}\n\nAntes de comprar software, revisa estas tres cosas:\n",
            f"{hook}\n\n{detail}\n\nAsí se vería un proceso mejor diseñado:\n",
            f"{hook}\n\n{detail}\n\nUna forma de empezar, sin reemplazar todo:\n",
        )
        endings = (
            "Guarda este diagnóstico para la próxima reunión de procesos y compártelo con quien administra la operación.",
            "¿Cuál de estos tres controles falta en tu empresa? Cuéntanos el caso.",
            "¿Te está pasando? En Advance Solutions podemos ayudarte a identificar el cuello de botella. Conoce nuestro trabajo: https://advance-solutions.vercel.app/",
        )
        reels_cta = (
            "Guárdalo para revisar tu proceso",
            "Cuéntanos qué falla en tu empresa",
            "Conoce Advance Solutions · link en bio",
        )
        reel_close = (
            "Guarda esta idea y revísala con tu equipo. Somos Advance Solutions.",
            "¿Cuál de estos pasos te falta? Cuéntanoslo. Somos Advance Solutions.",
            "Si este problema te suena, conoce nuestro trabajo en el enlace de la bio. Advance Solutions.",
        )
        post = (
            intros[slot]
            + f"• {step1}.\n• {step2}.\n• {step3}.\n\n"
            + "Mide el tiempo de resolución y las excepciones antes y después; así sabrás si el cambio ayuda.\n\n"
            + endings[slot]
            + "\n\n#AdvanceSolutions #Automatización #TransformaciónDigital"
        )
        data = {
            "servicio": service,
            "tema": topic,
            "hook": hook,
            "linkedin_post": post,
            "ig_caption": f"{hook}\n\n{detail}\n\n{reels_cta[slot]}. #AdvanceSolutions #TecnologíaParaEmpresas #TransformaciónDigital",
            "reel_scenes": [
                {"tag": "HOOK", "headline": topic, "highlight": " ".join(topic.split()[-2:]), "subtext": "¿Te pasa en tu empresa?", "voiceover": hook},
                {"tag": "01 · EL PROBLEMA", "headline": problem, "highlight": " ".join(problem.split()[-2:]), "terminal_title": "advance-solutions / diagnostico", "terminal_lines": [line1, line2, line3], "voiceover": detail},
                {"tag": "02 · ARQUITECTURA", "headline": "Tres pasos para resolverlo", "highlight": "Tres pasos", "steps": [f"01 {step1}", f"02 {step2}", f"03 {step3}"], "voiceover": f"Primero, {step1[0].lower() + step1[1:]}. Luego, {step2[0].lower() + step2[1:]}. Y finalmente, {step3[0].lower() + step3[1:]}."},
                {"tag": "03 · ADVANCE SOLUTIONS", "headline": "Construimos soluciones, no solo código.", "highlight": "soluciones", "cta_button": reels_cta[slot], "voiceover": reel_close[slot]},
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

    # Los tres días mantienen el horario existente, pero persiguen objetivos editoriales diferentes.
    editorial_goal = {1: "ALCANCE: una observación sorprendente y compartible, sin prometer cifras",
                      3: "AUTORIDAD: mini diagnóstico que la persona pueda guardar y aplicar",
                      5: "CONVERSIÓN: problema concreto, cómo lo abordaríamos y una invitación natural a conversar"}.get(
        now_co.weekday(), "VALOR: diagnóstico breve, claro y compartible")
    prompt = f"""Eres director creativo, community manager B2B y arquitecto de soluciones de Advance Solutions (https://advance-solutions.vercel.app/).
Fecha Colombia: {today_str}. Objetivo de esta publicación: {editorial_goal}.
Audiencia: dueños de pequeñas y medianas empresas, líderes de operaciones, ventas, tecnología y finanzas en Colombia y Latinoamérica. Quieren menos trabajo repetitivo, información confiable y clientes mejor atendidos.

SERVICIOS REALES:
{", ".join(SERVICES)}

ESTRATEGIA EDITORIAL:
- Una sola idea valiosa por publicación. Haz que alguien piense "eso ocurre aquí" en el primer segundo.
- Antes de escribir, considera internamente tres ángulos muy distintos y elige el que tenga el dolor más reconocible, el mejor ejemplo y la mayor utilidad para compartir o guardar. No muestres ese razonamiento.
- Alterna formatos: microhistoria de un día de trabajo, antes/después ilustrativo, mito vs realidad, mini diagnóstico, decisión de arquitectura, checklist o error frecuente. Nunca repitas el mismo enfoque, expresión de apertura, titular ni servicio de forma consecutiva.
- No expliques tecnología por moda. Muestra un proceso concreto, una decisión y su consecuencia para el negocio. El valor es enseñar algo aplicable, no hablar todo el tiempo de nosotros.
- En lugar de prometer resultados, usa consecuencias verificables o un ejemplo explícitamente hipotético: "Imagina 20 solicitudes al día..." Un cálculo debe ser coherente, con supuestos visibles. No inventes clientes, testimonios, ahorros, estadísticas, tendencias, investigaciones, premios ni resultados. No cites fuentes externas inexistentes. No uses información privada de empresas.
- Voz colombiana/latinoamericana natural: frases cortas, cálidas y específicas. No "revoluciona tu negocio", "en la era digital", "el futuro es ahora", "Top 5 herramientas", ni promesas de viralidad. No lenguaje alarmista o provocación vacía.
- Identidad: "Construimos soluciones, no solo código." Menciona Advance Solutions de forma orgánica al final, sin repetir el nombre en todas las frases.
- Una sola llamada a la acción acorde al objetivo: compartir/guardar en alcance, conversación en autoridad, solicitar diagnóstico o conocer el portafolio en conversión. Nada de pedir likes, comentarios, compartir y cotizar todo a la vez.

NO REPETIR este historial, ni reformular el mismo problema con otro título (último servicio: "{last_service}"):
{past_block}

VIDEO VERTICAL FULL HD (4 escenas, aproximadamente 20–35 s):
1. Entra directo en el conflicto; nada de saludo, logo largo ni frases institucionales. Titular que se entienda sin voz.
2. Visualiza un caso concreto: tres señales, estados o elementos de un flujo. Texto legible, no código decorativo.
3. Entrega la solución en tres acciones que se puedan recordar. Evita repetir literalmente la voz en el titular.
4. Cierra con el beneficio y una única CTA breve, honesta y útil.
Los textos de tarjetas deben ser muy cortos, con máximo 40 caracteres por línea o paso. Highlight debe aparecer literalmente dentro del headline. Escribe voz conversacional (aprox. 55–75 palabras en total): no leer listas ni usar abreviaturas que suenen raras. No inventes visuales que el renderer no puede representar. Los nombres internos (gancho, hook, objetivo, CTA, etiqueta, escena) son solo instrucciones: jamás los imprimas ni narres como encabezados o rótulos en la pieza, el texto ni la voz. Redacta directamente el mensaje natural, sin prefijos como «Gancho:» u «Objetivo:».

Responde SOLO JSON válido, misma estructura; sin Markdown ni texto adicional:
{{
  "servicio": "Uno de los seis servicios exactos",
  "tema": "Título específico y nuevo, máx 8 palabras",
  "hook": "Primera frase del conflicto, máx 14 palabras",
  "linkedin_post": "90–160 palabras de LinkedIn: gancho como primera línea, párrafos cortos, mini ejemplo identificado como ilustrativo, 2–3 decisiones aplicables y una CTA. Si objetivo conversión, usa URL literal https://advance-solutions.vercel.app/. Máximo 3 hashtags relevantes.",
  "ig_caption": "25–55 palabras, apertura distinta de LinkedIn, un beneficio guardable o compartible y una CTA. Máximo 4 hashtags específicos; si se cita enlace de la bio, no enlaces Markdown.",
  "reel_scenes": [
    {{
      "tag": "01 · EL GANCHO",
      "headline": "Título visual contundente de 4–7 palabras",
      "highlight": "2–3 palabras del headline literal",
      "subtext": "Contexto concreto en 4–7 palabras",
      "voiceover": "Apertura oral natural de 9–13 palabras."
    }},
    {{
      "tag": "02 · EL PROBLEMA",
      "headline": "Problema visible, máx 7 palabras",
      "highlight": "2–3 palabras del headline",
      "terminal_title": "CASO ILUSTRATIVO / DIAGNÓSTICO",
      "terminal_lines": ["Estado 1, máx 40 caracteres", "Estado 2, máx 40 caracteres", "Consecuencia, máx 40 caracteres"],
      "voiceover": "Microejemplo hablado, 14–20 palabras."
    }},
    {{
      "tag": "03 · LA SOLUCIÓN",
      "headline": "Decisión concreta, máx 7 palabras",
      "highlight": "2–3 palabras del headline",
      "steps": ["01 Acción breve", "02 Acción breve", "03 Acción breve"],
      "voiceover": "Tres acciones en lenguaje natural, 19–25 palabras."
    }},
    {{
      "tag": "04 · ADVANCE SOLUTIONS",
      "headline": "Beneficio real, máx 7 palabras",
      "highlight": "2–3 palabras del headline",
      "cta_button": "Una invitación, máx 8 palabras",
      "voiceover": "Cierre que cumple el objetivo y menciona Advance Solutions, 10–15 palabras."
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


