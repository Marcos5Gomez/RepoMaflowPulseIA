import io
import logging
from typing import List, Any
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

logger = logging.getLogger(__name__)


def _to_dict(elem) -> dict:
    if hasattr(elem, "model_dump"):
        return elem.model_dump()
    if hasattr(elem, "dict"):
        return elem.dict()
    if hasattr(elem, "__dict__"):
        return elem.__dict__
    return elem


def generar_excel(elementos: List[Any], estudio_info: dict = None) -> bytes:
    """
    Genera un archivo Excel profesional con dos hojas:
    - Hoja 1 "Ficha": Información del proceso, tabla de elementos y resumen
    - Hoja 2 "Elementos": Tabla detallada de todos los elementos
    """
    try:
        logger.info(f"Generando Excel para {len(elementos)} elementos.")
        
        # ─── Paleta de colores ─────────────────────────────────────────
        C_WHITE   = "FFFFFFFF"
        C_BLACK   = "FF1F1F1F"
        C_RED     = "FFCC0000"
        C_DARKBG  = "FF2D2D2D"      # cabeceras oscuras
        C_GRAY_D  = "FF595959"      # gris oscuro
        C_GRAY_M  = "FFA0A0A0"      # gris medio
        C_GRAY_L  = "FFD9D9D9"      # gris claro
        C_GRAY_VL = "FFF5F5F5"      # gris muy claro
        C_GREEN   = "FF548235"      # verde
        
        # ─── Funciones auxiliares para estilos ─────────────────────────
        def mk_fill(argb):
            return PatternFill(start_color=argb, end_color=argb, fill_type="solid")
        
        def mk_thin(argb=C_BLACK):
            return Side(style="thin", color=argb)
        
        def mk_all_borders(argb=C_BLACK):
            return Border(left=mk_thin(argb), right=mk_thin(argb), 
                         top=mk_thin(argb), bottom=mk_thin(argb))
        
        def apply_style(cell, style_dict):
            if "fill" in style_dict:
                cell.fill = style_dict["fill"]
            if "font" in style_dict:
                cell.font = style_dict["font"]
            if "alignment" in style_dict:
                cell.alignment = style_dict["alignment"]
            if "border" in style_dict:
                cell.border = style_dict["border"]
        
        # ─── Alineaciones ──────────────────────────────────────────────
        a_cc = Alignment(horizontal="center", vertical="center", wrap_text=True)
        a_lc = Alignment(horizontal="left", vertical="center", wrap_text=True)
        
        # ─── Estilos nombrados ─────────────────────────────────────────
        s_header = {
            "fill": mk_fill(C_DARKBG),
            "font": Font(bold=True, color=C_WHITE, size=10),
            "alignment": a_cc,
            "border": mk_all_borders(C_BLACK)
        }
        
        s_header_m1 = {
            "fill": mk_fill(C_DARKBG),
            "font": Font(bold=True, color=C_RED, size=11),
            "alignment": a_cc,
            "border": mk_all_borders(C_BLACK)
        }
        
        s_header_m2 = {
            "fill": mk_fill(C_GRAY_D),
            "font": Font(bold=True, color=C_WHITE, size=11),
            "alignment": a_cc,
            "border": mk_all_borders(C_BLACK)
        }
        
        s_header_mn = {
            "fill": mk_fill(C_GRAY_L),
            "font": Font(bold=True, color=C_BLACK, size=11),
            "alignment": a_cc,
            "border": mk_all_borders(C_BLACK)
        }
        
        s_label = {
            "fill": mk_fill(C_GRAY_L),
            "font": Font(bold=True, color=C_BLACK, size=9),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_value = {
            "font": Font(color=C_BLACK, size=9),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_nos = {
            "fill": mk_fill(C_DARKBG),
            "font": Font(bold=True, color=C_WHITE, size=10),
            "alignment": a_cc,
            "border": mk_all_borders(C_BLACK)
        }
        
        s_data_m1 = {
            "font": Font(bold=True, color=C_RED, size=9),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_data_m2 = {
            "fill": mk_fill(C_GRAY_VL),
            "font": Font(bold=True, color=C_GRAY_D, size=9),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_data_mn = {
            "font": Font(bold=True, color=C_BLACK, size=9),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_sum_lbl = {
            "fill": mk_fill(C_GRAY_L),
            "font": Font(bold=True, color=C_BLACK, size=9),
            "alignment": a_lc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        s_sum_val = {
            "fill": mk_fill(C_GRAY_VL),
            "font": Font(bold=True, color=C_BLACK, size=11),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        }
        
        # ─── Crear Workbook ────────────────────────────────────────────
        workbook = Workbook()
        
        # ===== HOJA 1: FICHA =====
        ws = workbook.active
        ws.title = "Ficha"
        
        # Configurar columnas
        ws.column_dimensions['A'].width = 2
        ws.column_dimensions['B'].width = 6
        for col in ['C', 'D', 'E', 'F', 'G', 'H']:
            ws.column_dimensions[col].width = 14
        ws.column_dimensions['I'].width = 13
        ws.column_dimensions['J'].width = 13
        ws.column_dimensions['K'].width = 14
        ws.column_dimensions['L'].width = 9
        ws.column_dimensions['M'].width = 17
        ws.column_dimensions['N'].width = 17
        
        # ── Rows 1-2: Logo ────────────────────────────────────────────
        ws.row_dimensions[1].height = 35
        ws.row_dimensions[2].height = 35
        ws.merge_cells("B1:C2")
        apply_style(ws['B1'], {"fill": mk_fill(C_GREEN), "border": mk_all_borders(C_BLACK), "alignment": a_cc})
        ws['B1'].value = "MAFLOW"
        
        # ── Row 3: Nombre del proceso ──────────────────────────────────
        ws.row_dimensions[3].height = 22
        ws.merge_cells("B3:C3")
        apply_style(ws['B3'], s_label)
        ws['B3'].value = "Nombre del proceso:"
        
        ws.merge_cells("D3:J3")
        apply_style(ws['D3'], s_value)
        ws['D3'].value = estudio_info.get("operation", "") if estudio_info else ""
        
        ws.merge_cells("K3:N4")
        apply_style(ws['K3'], {**s_header, "font": Font(bold=True, size=12, color=C_WHITE)})
        ws['K3'].value = "RESPONSABLE"
        
        # ── Row 4: Referencia ──────────────────────────────────────────
        ws.row_dimensions[4].height = 22
        ws.merge_cells("B4:C4")
        apply_style(ws['B4'], s_label)
        ws['B4'].value = "Referencia:"
        
        ws.merge_cells("D4:J4")
        apply_style(ws['D4'], s_value)
        ws['D4'].value = estudio_info.get("reference", "") if estudio_info else ""
        
        # ── Rows 5-6: Equipam. seguridad ──────────────────────────────
        ws.row_dimensions[5].height = 22
        ws.row_dimensions[6].height = 22
        ws.merge_cells("B5:C6")
        apply_style(ws['B5'], s_label)
        ws['B5'].value = "Equipam. de seguridad:"
        
        ws.merge_cells("D5:J6")
        apply_style(ws['D5'], s_value)
        ws['D5'].value = "Botas de seguridad, guantes de montaje y protección auditiva"
        
        ws.merge_cells("K5:K6")
        apply_style(ws['K5'], s_label)
        ws['K5'].value = "Realizado"
        
        ws.merge_cells("L5:N6")
        apply_style(ws['L5'], s_value)
        ws['L5'].value = estudio_info.get("analyst", "") if estudio_info else ""
        
        # ── Rows 7-8: Herramientas ────────────────────────────────────
        ws.row_dimensions[7].height = 22
        ws.row_dimensions[8].height = 22
        ws.merge_cells("B7:C8")
        apply_style(ws['B7'], s_label)
        ws['B7'].value = "Herramientas utilizadas:"
        
        ws.merge_cells("D7:J8")
        apply_style(ws['D7'], s_value)
        ws['D7'].value = ""
        
        ws.merge_cells("K7:K8")
        apply_style(ws['K7'], s_label)
        ws['K7'].value = "Aprobado"
        
        ws.merge_cells("L7:N8")
        apply_style(ws['L7'], s_value)
        ws['L7'].value = ""
        
        # ── Rows 9-10: Piezas ─────────────────────────────────────────
        ws.row_dimensions[9].height = 22
        ws.row_dimensions[10].height = 22
        ws.merge_cells("B9:C10")
        apply_style(ws['B9'], s_label)
        ws['B9'].value = "Piezas utilizadas (ref.):"
        
        ws.merge_cells("D9:J10")
        apply_style(ws['D9'], s_value)
        ws['D9'].value = ""
        
        ws.merge_cells("K9:K10")
        apply_style(ws['K9'], s_label)
        ws['K9'].value = "Informado"
        
        ws.merge_cells("L9:N10")
        apply_style(ws['L9'], s_value)
        ws['L9'].value = ""
        
        # ── Row 11: Cabeceras columnas ─────────────────────────────────
        ws.row_dimensions[11].height = 24
        apply_style(ws['B11'], s_header)
        ws['B11'].value = "Nº"
        
        ws.merge_cells("C11:E11")
        apply_style(ws['C11'], s_header_m1)
        ws['C11'].value = "MÁQUINA 1"
        
        ws.merge_cells("F11:H11")
        apply_style(ws['F11'], s_header_m2)
        ws['F11'].value = "MÁQUINA 2"
        
        ws.merge_cells("I11:J11")
        apply_style(ws['I11'], s_header_mn)
        ws['I11'].value = "Manual"
        
        apply_style(ws['K11'], s_header)
        ws['K11'].value = "OP(CATEGORÍA)"
        
        apply_style(ws['L11'], s_header)
        ws['L11'].value = "T(SEG)"
        
        ws.merge_cells("M11:N11")
        apply_style(ws['M11'], s_header)
        ws['M11'].value = "OBSERVACIONES"
        
        # ── Filas de datos ────────────────────────────────────────────
        cat_map = {"Tmanual": "TMANUAL", "Tmaquina": "TMAQ", "Tmaquina marcha": "TMAQ MARCHA"}
        data_start = 12
        
        for idx, elem in enumerate(elementos):
            e = _to_dict(elem)
            row_num = data_start + idx
            ws.row_dimensions[row_num].height = 28
            
            # Calcular duración por pieza (duración_promedio de elemento)
            dur_prom = float(e.get("duracion_promedio", 0.0))
            
            # Nº
            apply_style(ws[f'B{row_num}'], s_nos)
            ws[f'B{row_num}'].value = idx + 1
            
            # MÁQUINA 1 (C-E)
            ws.merge_cells(f'C{row_num}:E{row_num}')
            apply_style(ws[f'C{row_num}'], s_data_m1)
            ws[f'C{row_num}'].value = e.get("elemento", "")
            
            # MÁQUINA 2 (F-H)
            ws.merge_cells(f'F{row_num}:H{row_num}')
            apply_style(ws[f'F{row_num}'], s_value)
            ws[f'F{row_num}'].value = ""
            
            # Manual (I-J)
            ws.merge_cells(f'I{row_num}:J{row_num}')
            apply_style(ws[f'I{row_num}'], s_data_mn)
            ws[f'I{row_num}'].value = ""
            
            # OP(CATEGORÍA)
            apply_style(ws[f'K{row_num}'], s_value)
            categoria = e.get("categoria", "Tmanual")
            ws[f'K{row_num}'].value = cat_map.get(categoria, categoria)
            
            # T(SEG)
            apply_style(ws[f'L{row_num}'], s_value)
            ws[f'L{row_num}'].value = round(dur_prom, 2) if dur_prom > 0 else ""
            
            # OBSERVACIONES
            ws.merge_cells(f'M{row_num}:N{row_num}')
            apply_style(ws[f'M{row_num}'], {**s_value, "alignment": a_lc})
            ws[f'M{row_num}'].value = ""
        
        # ── Resumen ────────────────────────────────────────────────────
        sum_start = data_start + len(elementos) + 2
        
        for r in [sum_start, sum_start + 1, sum_start + 2]:
            ws.row_dimensions[r].height = 22
        
        # TIEMPO PIEZA · 100%
        ws.merge_cells(f'B{sum_start}:G{sum_start}')
        apply_style(ws[f'B{sum_start}'], s_sum_lbl)
        ws[f'B{sum_start}'].value = "TIEMPO PIEZA (SEG)  ·  100%"
        apply_style(ws[f'H{sum_start}'], s_sum_val)
        
        total_dur = sum(float(_to_dict(e).get("duracion_promedio", 0.0)) for e in elementos)
        ws[f'H{sum_start}'].value = round(total_dur, 2) if total_dur > 0 else "—"
        
        # PIEZAS / HORA · 100%
        ws.merge_cells(f'B{sum_start + 1}:G{sum_start + 1}')
        apply_style(ws[f'B{sum_start + 1}'], s_sum_lbl)
        ws[f'B{sum_start + 1}'].value = "PIEZAS / HORA  ·  100%"
        apply_style(ws[f'H{sum_start + 1}'], s_sum_val)
        
        piezas_hora = round(3600 / total_dur, 1) if total_dur > 0 else 0
        ws[f'H{sum_start + 1}'].value = piezas_hora if piezas_hora > 0 else "—"
        
        # PIEZAS / TURNO · 100%
        ws.merge_cells(f'B{sum_start + 2}:G{sum_start + 2}')
        apply_style(ws[f'B{sum_start + 2}'], s_sum_lbl)
        ws[f'B{sum_start + 2}'].value = "PIEZAS / TURNO  ·  100%"
        apply_style(ws[f'H{sum_start + 2}'], s_sum_val)
        
        piezas_turno = round(piezas_hora * 8, 0) if piezas_hora > 0 else 0
        ws[f'H{sum_start + 2}'].value = piezas_turno if piezas_turno > 0 else "—"
        
        # ── Bloque foto grande ────────────────────────────────────────
        pb_start = sum_start + 4
        pb_end = pb_start + 5
        for r in range(pb_start, pb_end + 1):
            ws.row_dimensions[r].height = 40
        ws.merge_cells(f'B{pb_start}:N{pb_end}')
        apply_style(ws[f'B{pb_start}'], {
            "fill": mk_fill(C_GRAY_L),
            "font": Font(bold=True, size=10, color=C_GRAY_D),
            "alignment": a_cc,
            "border": mk_all_borders(C_GRAY_M)
        })
        ws[f'B{pb_start}'].value = "ESPACIO PARA INSERTAR FOTOS EXPLICATIVAS DE CADA PROCESO O INDICACIONES ADICIONALES"
        
        # ── Versión + Tiempos Totales ──────────────────────────────────
        v_start = pb_end + 2
        for r in range(v_start, v_start + 5):
            ws.row_dimensions[r].height = 18
        
        # Tiempos Totales en columnas B-H
        ws.merge_cells(f'B{v_start}:H{v_start}')
        apply_style(ws[f'B{v_start}'], s_header)
        ws[f'B{v_start}'].value = "TIEMPOS TOTALES"
        
        ws.merge_cells(f'B{v_start + 1}:G{v_start + 1}')
        apply_style(ws[f'B{v_start + 1}'], s_sum_lbl)
        ws[f'B{v_start + 1}'].value = "T. OPERARIO"
        apply_style(ws[f'H{v_start + 1}'], s_sum_val)
        ws[f'H{v_start + 1}'].value = round(total_dur, 3) if total_dur > 0 else "—"
        
        ws.merge_cells(f'B{v_start + 2}:G{v_start + 2}')
        apply_style(ws[f'B{v_start + 2}'], s_sum_lbl)
        ws[f'B{v_start + 2}'].value = "T. MÁQUINA"
        apply_style(ws[f'H{v_start + 2}'], s_sum_val)
        ws[f'H{v_start + 2}'].value = "—"
        
        # Versión en columnas L-N
        ws.merge_cells(f'L{v_start}:N{v_start}')
        apply_style(ws[f'L{v_start}'], s_header)
        ws[f'L{v_start}'].value = "VERSION DEL DOCUMENTO"
        
        apply_style(ws[f'L{v_start + 1}'], s_label)
        ws[f'L{v_start + 1}'].value = "Nombre"
        ws.merge_cells(f'M{v_start + 1}:N{v_start + 1}')
        apply_style(ws[f'M{v_start + 1}'], s_label)
        ws[f'M{v_start + 1}'].value = "Fecha"
        
        apply_style(ws[f'L{v_start + 2}'], s_value)
        ws[f'L{v_start + 2}'].value = "Creación"
        ws.merge_cells(f'M{v_start + 2}:N{v_start + 2}')
        apply_style(ws[f'M{v_start + 2}'], s_value)
        ws[f'M{v_start + 2}'].value = datetime.now().strftime("%Y-%m-%d")
        
        # ===== HOJA 2: ELEMENTOS =====
        ws2 = workbook.create_sheet("Elementos")
        
        h_style2 = {
            "font": Font(bold=True, color=C_WHITE, size=11),
            "fill": mk_fill(C_DARKBG),
            "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
            "border": mk_all_borders(C_BLACK)
        }
        
        d_style2 = {
            "font": Font(size=10),
            "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
            "border": mk_all_borders(C_GRAY_M)
        }
        
        headers = ["Nº", "Elemento", "Categoría", "Tipo Frecuencia", "Duración Promedio", "Nº Muestras"]
        
        header_row = ws2.append(headers)
        for cell in ws2[1]:
            apply_style(cell, h_style2)
        
        for idx, elem in enumerate(elementos):
            e = _to_dict(elem)
            muestras = e.get("muestras", [])
            num_muestras = len(muestras)
            dur_prom = float(e.get("duracion_promedio", 0.0))
            
            row = [
                idx + 1,
                e.get("elemento", ""),
                e.get("categoria", ""),
                e.get("tipo_frecuencia", ""),
                round(dur_prom, 4) if dur_prom > 0 else "",
                num_muestras
            ]
            ws2.append(row)
            
            for cell in ws2[idx + 2]:
                apply_style(cell, d_style2)
        
        ws2.column_dimensions['A'].width = 6
        ws2.column_dimensions['B'].width = 35
        ws2.column_dimensions['C'].width = 15
        ws2.column_dimensions['D'].width = 15
        ws2.column_dimensions['E'].width = 18
        ws2.column_dimensions['F'].width = 12
        
        # ── Descarga ────────────────────────────────────────────────
        buffer = io.BytesIO()
        workbook.save(buffer)
        buffer.seek(0)
        
        logger.info("Excel generado con éxito.")
        return buffer.getvalue()
        
    except Exception as e:
        logger.error(f"Error al generar el Excel: {str(e)}")
        raise e
