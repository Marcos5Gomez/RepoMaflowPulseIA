import os
import logging
import json
from typing import Any, Dict, List, Tuple
import cv2
from PIL import Image
import google.generativeai as genai
from dotenv import load_dotenv

# Cargar variables de entorno del archivo .env
load_dotenv()

# Configurar el registrador de eventos (logger)
logger = logging.getLogger(__name__)

# Configurar la clave de API de Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    logger.error("No se encontró la variable GEMINI_API_KEY en las variables de entorno (.env).")
else:
    genai.configure(api_key=GEMINI_API_KEY)

# Intervalo de captura de frames en segundos (configurable)
FRAME_INTERVAL_SECONDS = 5


class GeminiServiceError(Exception):
    """Excepción base para errores relacionados con el servicio de Gemini."""
    pass


class GeminiUploadError(GeminiServiceError):
    """Excepción que ocurre durante la extracción de frames o procesamiento del video."""
    pass


class GeminiAnalysisError(GeminiServiceError):
    """Excepción que ocurre durante el análisis del video con el modelo de Gemini."""
    pass


def extract_frames(file_path: str, interval_seconds: int = None) -> Tuple[List[Image.Image], float, int]:
    """
    Extrae fotogramas del video a intervalos regulares o dinámicos para optimizar el consumo de tokens
    en la API de Gemini, enviando imágenes en lugar del video completo.

    Args:
        file_path (str): Ruta local del archivo de video.
        interval_seconds (int): Intervalo en segundos entre cada captura de frame. Si es None, se calcula
                                dinámicamente según la duración del video (5-10 segundos).

    Returns:
        Tuple[List[Image.Image], float, int]: Lista de imágenes PIL extraídas, duración total del video en segundos
                                              y el intervalo real de segundos utilizado.

    Raises:
        FileNotFoundError: Si el archivo de video no existe localmente.
        GeminiUploadError: Si no se puede abrir el video o no se extraen frames.
    """
    if not os.path.exists(file_path):
        error_msg = f"El archivo de video no existe en la ruta especificada: {file_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    try:
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            error_msg = f"No se pudo abrir el archivo de video: {file_path}"
            logger.error(error_msg)
            raise GeminiUploadError(error_msg)

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        video_duration = total_frames / fps if fps > 0 else 0.0

        # Intervalo dinámico reducido para mayor cobertura temporal del video
        if interval_seconds is None:
            if video_duration < 60:
                interval_seconds = 2
            elif video_duration < 120:
                interval_seconds = 3
            elif video_duration < 180:
                interval_seconds = 4
            else:
                interval_seconds = 5

        frame_interval = max(1, int(fps * interval_seconds))

        logger.info(f"Video: {video_duration:.1f}s, {fps:.0f} FPS, extrayendo 1 frame cada {interval_seconds}s...")

        frames = []
        timestamps = []   # segundo exacto en el video de cada frame capturado
        frame_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % frame_interval == 0:
                timestamp = round(frame_count / fps, 2) if fps > 0 else 0.0
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb_frame)
                # Redimensionar para reducir el consumo de tokens en Gemini
                pil_image.thumbnail((512, 512))
                frames.append(pil_image)
                timestamps.append(timestamp)
            frame_count += 1

        cap.release()

        if not frames:
            error_msg = "No se pudieron extraer frames del video."
            logger.error(error_msg)
            raise GeminiUploadError(error_msg)

        logger.info(f"Se extrajeron {len(frames)} frames del video correctamente.")
        return frames, timestamps, video_duration, interval_seconds

    except Exception as e:
        if isinstance(e, (GeminiServiceError, FileNotFoundError)):
            raise
        error_msg = f"Error inesperado al extraer frames del video: {str(e)}"
        logger.error(error_msg)
        raise GeminiUploadError(error_msg) from e


def analyze_video(frames: List[Image.Image], timestamps: List[float], video_duration: float, interval_seconds: int = FRAME_INTERVAL_SECONDS, descripcion: str = "") -> Dict[str, Any]:
    """
    Envía los frames extraídos a gemini-2.5-flash para realizar un análisis de cronometraje
    industrial utilizando el prompt configurado.

    Args:
        frames (List[Image.Image]): Lista de imágenes PIL extraídas del video.
        video_duration (float): Duración total del video en segundos.
        interval_seconds (int): Intervalo en segundos entre cada captura de frame.

    Returns:
        Dict[str, Any]: El JSON deserializado con el cronometraje de los elementos identificados.

    Raises:
        GeminiAnalysisError: Si ocurre un error de comunicación, análisis o si la respuesta no es un JSON válido.
    """
    # Validar que la API Key esté configurada
    if not os.getenv("GEMINI_API_KEY"):
        error_msg = "GEMINI_API_KEY no configurada. Por favor, añádela a tu archivo .env."
        logger.error(error_msg)
        raise GeminiAnalysisError(error_msg)

    # Bloque de contexto adicional aportado por el usuario
    contexto_adicional = ""
    if descripcion and descripcion.strip():
        contexto_adicional = (
            f"CONTEXTO DEL OPERADOR (usa esta información para mejorar tu análisis):\n"
            f"\"{descripcion.strip()}\"\n\n"
        )

    prompt_exacto = (
    f"{contexto_adicional}"
    f"Eres un experto senior en cronometraje industrial directo por observación de video.\n"
    f"TU MISIÓN: Identificar los ciclos reales de trabajo del operario y medir cuánto tarda cada acción.\n"
    f"IDIOMA: Toda la información textual (campo 'elemento') debe estar escrita en castellano.\n\n"

    f"REGLAS DE ORO (INCUMPLIMIENTO = ERROR CRÍTICO):\n"
    f"1. PROHIBIDO MTM/TMU: No desgloses acciones en micro-movimientos (alcanzar, coger, mover). "
    f"Cronometra la ACCIÓN COMPLETA (ej: 'Montar pieza' o 'Atornillar base').\n"
    f"2. TIEMPOS REALES: Usa solo los tiempos observados en los frames etiquetados. "
    f"No dupliques ocurrencias reales ni inventes acciones que no ocurrieron.\n"
    f"3. SIN RESÚMENES: No incluyas NUNCA un elemento que resuma todo el video o que dure lo mismo que el video completo.\n"
    f"4. COBERTURA TOTAL — REGLA OBLIGATORIA: El análisis DEBE cubrir el 100% del video, desde el segundo 0 hasta el segundo {video_duration:.1f}.\n"
    f"   Todo segundo del video pertenece a algún elemento. Los huecos entre acciones principales son también\n"
    f"   elementos válidos: desplazamientos, recolocaciones, esperas, búsqueda de herramientas, giros, transiciones.\n"
    f"   Descríbelos con precisión (ej: 'Desplazamiento a zona de montaje', 'Espera de pieza', 'Recolocación').\n"
    f"   Categoría: 'Tmanual' si el operario se mueve o actúa, 'Tmaquina' si la máquina actúa sola y sin operario.\n"
    f"   COMPROBACIÓN FINAL obligatoria antes de responder: suma todos los (inicio_video + duracion) de la última\n"
    f"   muestra de cada elemento. El resultado debe alcanzar el segundo {video_duration:.1f}. Si no llega, añade\n"
    f"   el elemento de transición que falta hasta cubrir el total.\n\n"
    f"5. AGRUPACIÓN DE ACCIONES — distingue dos casos:\n"
    f"   a) REPETICIÓN DENTRO DE UN MISMO BLOQUE: la misma acción ocurre varias veces seguidas "
    f"o dentro de la misma fase del ciclo, sin que intervengan acciones diferentes entre medias. "
    f"→ UN SOLO elemento con todas esas repeticiones como muestras individuales.\n"
    f"      Ejemplo: atornillar tuerca 1, tuerca 2, tuerca 3 seguidas = 1 elemento con 3 muestras.\n"
    f"   b) MISMA ACCIÓN EN DISTINTA POSICIÓN DEL CICLO: el mismo tipo de acción reaparece "
    f"después de que hayan ocurrido otras acciones diferentes. "
    f"→ ELEMENTO SEPARADO para cada posición; NO los fusiones aunque sean idénticos.\n"
    f"      Ejemplo: Ciclo = Coger pieza(x3) → Soldar → Inspeccionar → Coger pieza(x2). "
    f"El primer bloque 'Coger pieza' y el segundo son ELEMENTOS DISTINTOS (E1 y E4). "
    f"Ambos se marcan como tipo_frecuencia 'frecuencial' porque ese tipo de acción aparece "
    f"en múltiples posiciones del ciclo.\n"
    f"   REGLA CLAVE: si entre dos ocurrencias del mismo tipo de acción hay al menos otra acción "
    f"diferente → son elementos distintos.\n"

    f"6. CATEGORÍAS — árbol de decisión estricto (elige UNA de las tres):\n"
    f"   \"Tmanual\"        → El OPERARIO ejecuta la acción con sus manos o cuerpo Y la máquina NO está en ciclo simultáneo.\n"
    f"                       Ejemplos: coger, colocar, ensamblar, atornillar, pulsar, mover, inspeccionar con manos.\n"
    f"   \"Tmaquina\"       → Una MÁQUINA actúa de forma autónoma Y el operario NO realiza ninguna operación en paralelo.\n"
    f"                       El operario podría apartarse. Ejemplos: ciclo de prensa, CNC, robot soldador, transportador.\n"
    f"   \"Tmaquina marcha\" → El OPERARIO realiza una acción A LA VEZ que una MÁQUINA realiza otra labor simultáneamente.\n"
    f"                       IMPORTANTE - REGLA CRÍTICA DE TIEMPO:\n"
    f"                       - Este elemento registra SOLO la acción del OPERARIO.\n"
    f"                       - NUNCA suma su tiempo al tiempo total del ciclo, porque ocurre simultáneamente con un Tmaquina.\n"
    f"                       - Se reporta con su tiempo real medido, pero para cálculos de tiempo de ciclo se ignora.\n"
    f"                       - Siempre debe tener grupo_simultaneo asignado, vinculándose al elemento Tmaquina correspondiente.\n"
    f"                       CAMPO OBLIGATORIO 'grupo_simultaneo': asigna el mismo número entero a TODOS los elementos\n"
    f"                       (tanto Tmaquina como Tmaquina marcha) que ocurren simultáneamente.\n"
    f"                       Cada momento de simultaneidad distinto tiene su propio número de grupo único.\n"
    f"                       Ejemplo con dos momentos de simultaneidad distintos en el video:\n"
    f"                         E2 'Inspeccionar pieza' Tmaquina marcha grupo_simultaneo=1 (segundo 5-7)\n"
    f"                         E3 'Ciclo de prensa' Tmaquina grupo_simultaneo=1 (segundo 5-9)\n"
    f"                           → E2 NO suma al tiempo total; E3 sí. Tiempo del grupo = 9-5 = 4 segundos.\n"
    f"                         E7 'Preparar siguiente pieza' Tmaquina marcha grupo_simultaneo=2 (segundo 42-45)\n"
    f"                         E8 'Transporte en banda' Tmaquina grupo_simultaneo=2 (segundo 42-46)\n"
    f"                           → E7 NO suma; E8 sí. Tiempo del grupo = 46-42 = 4 segundos.\n"
    f"                       Para elementos que NO son Tmaquina marcha, grupo_simultaneo debe ser null.\n\n"

    f"7. TIPO DE FRECUENCIA — clasifica obligatoriamente en UNA de estas dos opciones:\n"
    f"   - \"frecuencial\": la acción aparece MÁS DE UNA VEZ en el video (es parte del ciclo repetitivo del proceso).\n"
    f"   - \"basico\":      la acción aparece UNA SOLA VEZ en el video (preparación, ajuste puntual, arranque, fin de lote, etc.).\n"
    f"   REGLA: si el elemento tiene 2 o más muestras → siempre \"frecuencial\". Si solo tiene 1 muestra, razona si es parte del ciclo o es un evento único.\n\n"

    f"8. DURACIÓN MÍNIMA: Ninguna muestra puede tener una duración inferior a 2 segundos.\n"
    f"   Si una acción real dura menos de 2s, fusiónala con la acción inmediatamente anterior o posterior\n"
    f"   que tenga más relación con ella. Nunca reportes una muestra con duracion < 2.0.\n\n"
    f"9. DURACIÓN PROMEDIO: Calcula duracion_promedio como la media aritmética real de todas las muestras del elemento.\n\n"

    f"10. TIMESTAMPS — REGLA CRÍTICA PARA inicio_video Y duracion:\n"
    f"   Cada imagen que recibes está precedida de una etiqueta con su segundo exacto en el video,\n"
    f"   por ejemplo: '[Segundo 12.50s]'. Esos son los únicos tiempos fiables.\n"
    f"   - inicio_video: usa el timestamp del frame donde la acción EMPIEZA a observarse.\n"
    f"   - duracion: calcula la diferencia entre el frame donde la acción TERMINA y el frame donde EMPIEZA.\n"
    f"   - Si la acción empieza entre dos frames, usa el timestamp del frame anterior (donde todavía no ha empezado)\n"
    f"     más una estimación parcial basada en lo que se ve en el frame siguiente.\n"
    f"   - NO inventes tiempos. NO uses el intervalo fijo para calcular: usa los timestamps etiquetados.\n\n"

    f"11. MUESTRAS EXACTAS — REGLA CRÍTICA:\n"
    f"    Si una acción se realiza N veces, el elemento debe tener EXACTAMENTE N muestras, ni más ni menos.\n"
    f"    - No dupliques ni fusiones ocurrencias reales dentro del mismo elemento.\n"
    f"    - Cada muestra representa UNA ocurrencia real observada en el video.\n"
    f"    - IMPORTANTE: esta regla prohíbe duplicar muestras dentro de un elemento, NO prohíbe crear\n"
    f"      elementos de transición para cubrir los huecos entre acciones (ver Regla 4).\n\n"

    f"12. ORDEN CRONOLÓGICO GLOBAL — REGLA CRÍTICA:\n"
    f"    a) EXCLUSIVIDAD: Ninguna muestra puede solapar la ventana de tiempo de una muestra de otro elemento distinto,\n"
    f"       EXCEPTO los pares 'Tmaquina marcha' que son simultáneos por definición.\n\n"
    f"    b) ORDEN ESTRICTO ENTRE ELEMENTOS: La numeración de elementos DEBE reflejar el orden cronológico\n"
    f"       de su PRIMERA aparición en el video. Regla de verificación:\n"
    f"       Para todo par de elementos consecutivos N y N+1:\n"
    f"         muestras[0].inicio_video del elemento N  <  muestras[0].inicio_video del elemento N+1\n"
    f"       Ejemplo CORRECTO:   E5 primera muestra → segundo 20,  E6 primera muestra → segundo 28.\n"
    f"       Ejemplo INCORRECTO: E5 primera muestra → segundo 38,  E6 primera muestra → segundo 28.\n"
    f"       (E5 aparece después de E6 → ERROR: renumera para que el orden sea cronológico).\n\n"
    f"    c) ORDEN INTERNO: Las muestras dentro de un mismo elemento deben estar ordenadas\n"
    f"       cronológicamente (muestra 1 < muestra 2 < muestra 3 por inicio_video).\n\n"
    f"    d) COHERENCIA GLOBAL: Aunque los elementos frecuenciales se repiten, la numeración se fija\n"
    f"       por su PRIMERA ocurrencia. Una muestra posterior de E5 puede caer después de la primera\n"
    f"       muestra de E6, pero NUNCA la primera muestra de E5 puede ser posterior a la primera de E6.\n\n"

    f"Video de {video_duration:.1f}s con un frame capturado cada {interval_seconds}s.\n\n"
    f"Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta, "
    f"sin explicaciones, sin texto adicional, sin bloques de código markdown:\n"
    f"{{\n"
    f"  \"elementos\": [\n"
    f"    {{\n"
    f"      \"numero\": 1,\n"
    f"      \"elemento\": \"Descripción de la acción completa\",\n"
    f"      \"categoria\": \"Tmanual\",\n"
    f"      \"tipo_frecuencia\": \"frecuencial\",\n"
    f"      \"grupo_simultaneo\": null,\n"
    f"      \"muestras\": [\n"
    f"        {{\"numero\": 1, \"duracion\": 2.5, \"inicio_video\": 0.5}},\n"
    f"        {{\"numero\": 2, \"duracion\": 2.4, \"inicio_video\": 15.0}}\n"
    f"      ],\n"
    f"      \"duracion_promedio\": 2.45\n"
    f"    }}\n"
    f"  ]\n"
    f"}}\n"
)

    try:
        logger.info(f"Iniciando el análisis de {len(frames)} frames con gemini-2.5-flash...")

        # Cargar el modelo (configurable por variable de entorno, por defecto gemini-2.0-flash)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        model = genai.GenerativeModel(model_name)

        # Configurar la respuesta como tipo JSON para garantizar su validez
        generation_config = {
            "response_mime_type": "application/json"
        }

        # Construir el contenido: frames intercalados con sus timestamps + prompt
        contents = []
        for img, ts in zip(frames, timestamps):
            contents.append(f"[Segundo {ts:.2f}s]")
            contents.append(img)
        contents.append(prompt_exacto)

        # Realizar la llamada de análisis
        response = model.generate_content(
            contents=contents,
            generation_config=generation_config
        )

        if not response or not response.text:
            error_msg = "El modelo Gemini no devolvió ninguna respuesta o el contenido está vacío."
            logger.error(error_msg)
            raise GeminiAnalysisError(error_msg)

        logger.info("Análisis de Gemini completado. Procesando respuesta...")

        # Intentar deserializar la respuesta de tipo JSON
        try:
            resultado_json = json.loads(response.text)
            logger.info("Respuesta decodificada como JSON correctamente.")
            return resultado_json
        except json.JSONDecodeError as jde:
            error_msg = f"La respuesta de Gemini no es un JSON válido: {response.text}"
            logger.error(f"{error_msg}. Error: {str(jde)}")
            raise GeminiAnalysisError(error_msg) from jde

    except Exception as e:
        if isinstance(e, GeminiServiceError):
            raise
        error_msg = f"Error inesperado durante el análisis del video en Gemini: {str(e)}"
        logger.error(error_msg)
        raise GeminiAnalysisError(error_msg) from e
