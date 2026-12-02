"""Generación de reporte profesional en Excel (.xlsx) con formato, fórmulas y gráficas."""

from pathlib import Path
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference

HEADER_FILL = PatternFill("solid", fgColor="1B365D")
SUBHEADER_FILL = PatternFill("solid", fgColor="E8EEF5")
ZEBRA_FILL = PatternFill("solid", fgColor="F7F9FC")
TOTAL_FILL = PatternFill("solid", fgColor="DCE6F1")
KPI_FILL = PatternFill("solid", fgColor="F0F4F8")

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="1B365D")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="555555")
BOLD_FONT = Font(name="Calibri", size=11, bold=True, color="1B365D")
NORMAL_FONT = Font(name="Calibri", size=10, color="222222")

THIN_BORDER = Border(
    left=Side(style="thin", color="D5DCE4"),
    right=Side(style="thin", color="D5DCE4"),
    top=Side(style="thin", color="D5DCE4"),
    bottom=Side(style="thin", color="D5DCE4"),
)


def _style_table(ws, start_row: int, end_row: int, num_cols: int, currency_cols: set[int] = None, int_cols: set[int] = None):
    currency_cols = currency_cols or set()
    int_cols = int_cols or set()

    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=start_row, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER
    ws.row_dimensions[start_row].height = 24

    for r in range(start_row + 1, end_row + 1):
        is_zebra = (r - start_row) % 2 == 0
        for c in range(1, num_cols + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = NORMAL_FONT
            cell.border = THIN_BORDER
            if is_zebra:
                cell.fill = ZEBRA_FILL
            if c in currency_cols:
                cell.number_format = '"$"#,##0'
                cell.alignment = Alignment(horizontal="right")
            elif c in int_cols:
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left")


def _auto_adjust_widths(ws, min_width: int = 12, max_width: int = 34):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                val = "$99,999,999"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 4, max_width))


def build_excel_report(df: pd.DataFrame, audit: dict, output_path: Path, company_name: str) -> Path:
    """Crea un libro de Excel con 5 pestañas listas para gerencia."""
    wb = openpyxl.Workbook()

    # --- Pestaña 1: Resumen Ejecutivo ---
    ws_res = wb.active
    ws_res.title = "Resumen Ejecutivo"
    ws_res.views.sheetView[0].showGridLines = True

    ws_res["A1"] = f"REPORTE CONSOLIDADO DE VENTAS — {company_name.upper()}"
    ws_res["A1"].font = TITLE_FONT
    ws_res["A2"] = f"Periodo analizado: {audit['fecha_inicio']} al {audit['fecha_fin']} | Generado automáticamente en Python"
    ws_res["A2"].font = SUBTITLE_FONT

    kpis = [
        ("Ingresos Totales", audit["ingresos_totales"], '"$"#,##0'),
        ("Facturas Válidas", audit["registros_validos_finales"], "#,##0"),
        ("Unidades Vendidas", audit["unidades_totales"], "#,##0"),
        ("Ticket Promedio", audit["ticket_promedio"], '"$"#,##0'),
        ("Archivos Procesados", audit["archivos_procesados"], "#,##0"),
    ]
    for idx, (label, val, num_fmt) in enumerate(kpis, start=1):
        c_lbl = ws_res.cell(row=4, column=idx, value=label)
        c_lbl.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c_lbl.fill = HEADER_FILL
        c_lbl.alignment = Alignment(horizontal="center")
        c_lbl.border = THIN_BORDER

        c_val = ws_res.cell(row=5, column=idx, value=val)
        c_val.font = Font(name="Calibri", size=14, bold=True, color="1B365D")
        c_val.fill = KPI_FILL
        c_val.alignment = Alignment(horizontal="center")
        c_val.number_format = num_fmt
        c_val.border = THIN_BORDER
    ws_res.row_dimensions[4].height = 22
    ws_res.row_dimensions[5].height = 28

    # Tabla resumen por Sucursal dentro de Resumen Ejecutivo
    ws_res["A7"] = "Resumen de Ventas por Sucursal / Canal"
    ws_res["A7"].font = BOLD_FONT

    by_branch = (
        df.groupby("sucursal", as_index=False)
        .agg(facturas=("factura_id", "count"), unidades=("cantidad", "sum"), ingresos=("total_venta", "sum"))
        .sort_values("ingresos", ascending=False)
    )
    headers_b = ["Sucursal / Canal", "Facturas", "Unidades", "Ingresos Totales", "% Participación"]
    for c_i, h in enumerate(headers_b, start=1):
        ws_res.cell(row=8, column=c_i, value=h)

    total_rev = by_branch["ingresos"].sum() or 1
    for r_offset, row in enumerate(by_branch.itertuples(index=False), start=9):
        ws_res.cell(row=r_offset, column=1, value=row.sucursal)
        ws_res.cell(row=r_offset, column=2, value=int(row.facturas))
        ws_res.cell(row=r_offset, column=3, value=int(row.unidades))
        ws_res.cell(row=r_offset, column=4, value=float(row.ingresos))
        pct_cell = ws_res.cell(row=r_offset, column=5, value=float(row.ingresos) / total_rev)
        pct_cell.number_format = "0.0%"

    last_b_row = 8 + len(by_branch)
    _style_table(ws_res, 8, last_b_row, 5, currency_cols={4}, int_cols={2, 3})
    for r in range(9, last_b_row + 1):
        ws_res.cell(row=r, column=5).number_format = "0.0%"
        ws_res.cell(row=r, column=5).alignment = Alignment(horizontal="right")

    # Fila de TOTAL con fórmulas dinámicas de Excel
    tot_row = last_b_row + 1
    ws_res.cell(row=tot_row, column=1, value="TOTAL GENERAL")
    ws_res.cell(row=tot_row, column=2, value=f"=SUM(B9:B{last_b_row})")
    ws_res.cell(row=tot_row, column=3, value=f"=SUM(C9:C{last_b_row})")
    ws_res.cell(row=tot_row, column=4, value=f"=SUM(D9:D{last_b_row})")
    ws_res.cell(row=tot_row, column=5, value=f"=SUM(E9:E{last_b_row})")
    for c in range(1, 6):
        cell = ws_res.cell(row=tot_row, column=c)
        cell.font = BOLD_FONT
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER
    ws_res.cell(row=tot_row, column=2).number_format = "#,##0"
    ws_res.cell(row=tot_row, column=3).number_format = "#,##0"
    ws_res.cell(row=tot_row, column=4).number_format = '"$"#,##0'
    ws_res.cell(row=tot_row, column=5).number_format = "0.0%"

    # Gráfica nativa de Excel en Resumen Ejecutivo
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Ingresos por Sucursal / Canal"
    chart.y_axis.title = "Ingresos (COP)"
    chart.x_axis.title = "Sucursal"
    data_ref = Reference(ws_res, min_col=4, min_row=8, max_row=last_b_row)
    cats_ref = Reference(ws_res, min_col=1, min_row=9, max_row=last_b_row)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.legend = None
    chart.width = 18
    chart.height = 10
    ws_res.add_chart(chart, f"A{tot_row + 2}")
    _auto_adjust_widths(ws_res, min_width=18)

    # --- Pestaña 2: Por Producto y Categoría ---
    ws_prod = wb.create_sheet("Por Producto")
    by_prod = (
        df.groupby(["producto", "categoria"], as_index=False)
        .agg(facturas=("factura_id", "count"), unidades=("cantidad", "sum"), ingresos=("total_venta", "sum"))
        .sort_values("ingresos", ascending=False)
    )
    ws_prod.append(["Producto", "Categoría", "Facturas", "Unidades", "Ingresos Totales"])
    for row in by_prod.itertuples(index=False):
        ws_prod.append([row.producto, row.categoria, int(row.facturas), int(row.unidades), float(row.ingresos)])
    _style_table(ws_prod, 1, 1 + len(by_prod), 5, currency_cols={5}, int_cols={3, 4})
    ws_prod.freeze_panes = "A2"
    ws_prod.auto_filter.ref = f"A1:E{1 + len(by_prod)}"
    _auto_adjust_widths(ws_prod)

    # --- Pestaña 3: Por Vendedor ---
    ws_vend = wb.create_sheet("Por Vendedor")
    by_vend = (
        df.groupby("vendedor", as_index=False)
        .agg(facturas=("factura_id", "count"), unidades=("cantidad", "sum"), ingresos=("total_venta", "sum"))
        .sort_values("ingresos", ascending=False)
    )
    ws_vend.append(["Vendedor / Canal", "Facturas", "Unidades", "Ingresos Totales"])
    for row in by_vend.itertuples(index=False):
        ws_vend.append([row.vendedor, int(row.facturas), int(row.unidades), float(row.ingresos)])
    _style_table(ws_vend, 1, 1 + len(by_vend), 4, currency_cols={4}, int_cols={2, 3})
    ws_vend.freeze_panes = "A2"
    ws_vend.auto_filter.ref = f"A1:D{1 + len(by_vend)}"
    _auto_adjust_widths(ws_vend)

    # --- Pestaña 4: Datos Consolidados (Limpios) ---
    ws_data = wb.create_sheet("Datos Consolidados")
    cols_display = [
        "ID Factura", "Fecha", "Sucursal", "Vendedor", "Producto",
        "Categoría", "Cantidad", "Precio Unitario", "Total Venta",
        "Método Pago", "Estado", "Archivo Origen"
    ]
    ws_data.append(cols_display)
    for r_idx, row in enumerate(df.itertuples(index=False), start=2):
        ws_data.append([
            row.factura_id,
            row.fecha.strftime("%Y-%m-%d"),
            row.sucursal,
            row.vendedor,
            row.producto,
            row.categoria,
            int(row.cantidad),
            float(row.precio_unitario),
            f"=G{r_idx}*H{r_idx}",
            row.metodo_pago,
            row.estado,
            row.archivo_origen,
        ])
    _style_table(ws_data, 1, 1 + len(df), len(cols_display), currency_cols={8, 9}, int_cols={7})
    ws_data.freeze_panes = "A2"
    ws_data.auto_filter.ref = f"A1:L{1 + len(df)}"
    _auto_adjust_widths(ws_data)

    # --- Pestaña 5: Auditoría de Limpieza ---
    ws_aud = wb.create_sheet("Auditoría de Limpieza")
    ws_aud.append(["Métrica de Control de Calidad", "Valor"])
    audit_rows = [
        ("Archivos procesados", audit["archivos_procesados"]),
        ("Filas crudas leídas en total", audit["filas_crudas_leidas"]),
        ("Filas vacías o totales manuales eliminados", audit["filas_vacias_o_totales_eliminadas"]),
        ("Facturas duplicadas eliminadas", audit["duplicados_eliminados"]),
        ("Registros con datos inválidos eliminados (cantidades <= 0, etc.)", audit["registros_invalidos_eliminados"]),
        ("Pedidos anulados/cancelados excluidos de ingresos", audit["pedidos_anulados_excluidos"]),
        ("Categorías faltantes completadas automáticamente", audit["categorias_faltantes_completadas"]),
        ("Registros válidos consolidados", audit["registros_validos_finales"]),
    ]
    for metric, val in audit_rows:
        ws_aud.append([metric, val])
    _style_table(ws_aud, 1, 1 + len(audit_rows), 2, int_cols={2})
    _auto_adjust_widths(ws_aud, min_width=20, max_width=60)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
