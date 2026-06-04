import csv
import io
import logging
from typing import List, Any

logger = logging.getLogger(__name__)


def _to_dict(elem) -> dict:
    if hasattr(elem, "model_dump"):
        return elem.model_dump()
    if hasattr(elem, "dict"):
        return elem.dict()
    if hasattr(elem, "__dict__"):
        return elem.__dict__
    return elem


def generar_csv(elementos: List[Any]) -> bytes:
    """
    Genera un archivo CSV con dos secciones separadas por una línea en blanco:
    - Sección 1 "Cronometraje": elementos con categoría, duración promedio y número de muestras.
    - Sección 2 "Detalle Muestras": desglose de cada muestra (inicio en video y duración).
    """
    try:
        logger.info(f"Generando CSV para {len(elementos)} elementos.")

        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";")

        # ------------------------------------------------------------------
        # SECCIÓN 1: Cronometraje
        # ------------------------------------------------------------------
        writer.writerow(["CRONOMETRAJE"])
        writer.writerow(["N°", "Elemento", "Categoría", "Tipo Frecuencia", "Duración Promedio (seg)", "N° Muestras"])

        total_duracion = 0.0
        total_muestras_count = 0

        for elem in elementos:
            e = _to_dict(elem)
            duracion_prom = float(e.get("duracion_promedio", 0.0))
            num_muestras = len(e.get("muestras", []))
            total_duracion += duracion_prom
            total_muestras_count += num_muestras
            writer.writerow([
                int(e.get("numero", 0)),
                str(e.get("elemento", "")),
                str(e.get("categoria", "Tmanual")),
                str(e.get("tipo_frecuencia", "basico")),
                f"{duracion_prom:.1f}",
                num_muestras,
            ])

        writer.writerow(["Total", "", "", "", f"{total_duracion:.1f}", total_muestras_count])

        # Línea en blanco entre secciones
        writer.writerow([])

        # ------------------------------------------------------------------
        # SECCIÓN 2: Detalle Muestras
        # ------------------------------------------------------------------
        writer.writerow(["DETALLE MUESTRAS"])
        writer.writerow(["Elemento", "N° Muestra", "Inicio Video (seg)", "Duración (seg)"])

        for elem in elementos:
            e = _to_dict(elem)
            elemento_nombre = str(e.get("elemento", ""))
            for m in e.get("muestras", []):
                if isinstance(m, dict):
                    numero_m = int(m.get("numero", 0))
                    inicio_m = float(m.get("inicio_video", 0.0))
                    duracion_m = float(m.get("duracion", 0.0))
                else:
                    numero_m = int(getattr(m, "numero", 0))
                    inicio_m = float(getattr(m, "inicio_video", 0.0))
                    duracion_m = float(getattr(m, "duracion", 0.0))
                writer.writerow([elemento_nombre, numero_m, f"{inicio_m:.2f}", f"{duracion_m:.1f}"])

        logger.info("CSV generado con éxito.")
        return buffer.getvalue().encode("utf-8-sig")  # utf-8-sig para compatibilidad con Excel

    except Exception as e:
        logger.error(f"Error al generar el CSV: {str(e)}")
        raise e
