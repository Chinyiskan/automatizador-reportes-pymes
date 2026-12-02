"""Generación de reporte ejecutivo en PDF usando ReportLab."""

from pathlib import Path
from datetime import datetime
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)

NAVY = colors.HexColor("#1B365D")
STEEL = colors.HexColor("#3B6998")
LIGHT_BG = colors.HexColor("#F4F6F9")
BORDER = colors.HexColor("#D5DCE4")
TEXT_DARK = colors.HexColor("#222222")
TEXT_MUTED = colors.HexColor("#5D6D7E")


def build_pdf_report(
    df: pd.DataFrame,
    audit: dict,
    chart_paths: dict[str, Path],
    output_path: Path,
    company_name: str,
) -> Path:
    """Construye un reporte ejecutivo en PDF con KPIs, tablas y gráficas."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Heading1"],
        fontSize=18, textColor=NAVY, spaceAfter=4, leading=22
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"],
        fontSize=9.5, textColor=TEXT_MUTED, spaceAfter=14
    )
    section_style = ParagraphStyle(
        "SectionHeader", parent=styles["Heading2"],
        fontSize=12.5, textColor=NAVY, spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "BodyCustom", parent=styles["Normal"],
        fontSize=9.5, textColor=TEXT_DARK, leading=13.5, spaceAfter=8
    )

    elements = []

    # Encabezado
    elements.append(Paragraph(f"Reporte Ejecutivo de Ventas — {company_name}", title_style))
    gen_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    elements.append(
        Paragraph(
            f"Periodo: <b>{audit['fecha_inicio']}</b> al <b>{audit['fecha_fin']}</b> &nbsp;|&nbsp; "
            f"Fuentes consolidadas: <b>{audit['archivos_procesados']} archivos</b> &nbsp;|&nbsp; "
            f"Generado: {gen_time}",
            subtitle_style,
        )
    )

    # Tarjetas KPI
    kpi_data = [
        ["INGRESOS TOTALES", "FACTURAS VÁLIDAS", "UNIDADES VENDIDAS", "TICKET PROMEDIO"],
        [
            f"${audit['ingresos_totales']:,.0f}",
            f"{audit['registros_validos_finales']:,}",
            f"{audit['unidades_totales']:,}",
            f"${audit['ticket_promedio']:,.0f}",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.8 * inch] * 4)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
        ("TEXTCOLOR", (0, 1), (-1, 1), NAVY),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 13),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 12))

    # Resumen de limpieza automática
    elements.append(Paragraph("1. Resumen de Automatización y Calidad de Datos", section_style))
    elements.append(
        Paragraph(
            f"El proceso consolidó automáticamente <b>{audit['filas_crudas_leidas']} filas crudas</b> "
            f"provenientes de {audit['archivos_procesados']} archivos heterogéneos (Excel y CSV). "
            f"Se eliminaron <b>{audit['duplicados_eliminados']} duplicados</b>, "
            f"<b>{audit['filas_vacias_o_totales_eliminadas']} filas vacías/totales manuales</b>, "
            f"<b>{audit['registros_invalidos_eliminados']} registros inválidos</b> y se excluyeron "
            f"<b>{audit['pedidos_anulados_excluidos']} pedidos anulados</b>. Además, se completaron "
            f"<b>{audit['categorias_faltantes_completadas']} categorías faltantes</b> por coincidencia de producto.",
            body_style,
        )
    )

    # Tabla por Sucursal
    elements.append(Paragraph("2. Desempeño por Sucursal / Canal", section_style))
    by_branch = (
        df.groupby("sucursal", as_index=False)
        .agg(facturas=("factura_id", "count"), unidades=("cantidad", "sum"), ingresos=("total_venta", "sum"))
        .sort_values("ingresos", ascending=False)
    )
    total_rev = by_branch["ingresos"].sum() or 1
    branch_rows = [["Sucursal / Canal", "Facturas", "Unidades", "Ingresos (COP)", "Participación"]]
    for row in by_branch.itertuples(index=False):
        branch_rows.append([
            row.sucursal,
            f"{int(row.facturas):,}",
            f"{int(row.unidades):,}",
            f"${row.ingresos:,.0f}",
            f"{(row.ingresos / total_rev) * 100:.1f}%",
        ])

    t_branch = Table(branch_rows, colWidths=[2.3 * inch, 1.0 * inch, 1.0 * inch, 1.6 * inch, 1.3 * inch])
    t_branch.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(t_branch)
    elements.append(Spacer(1, 10))

    if "sucursales" in chart_paths and chart_paths["sucursales"].exists():
        elements.append(Image(str(chart_paths["sucursales"]), width=6.5 * inch, height=3.45 * inch))

    elements.append(PageBreak())

    # Página 2: Categorías, Productos y Tendencia
    elements.append(Paragraph("3. Análisis por Categoría y Productos Destacados", section_style))
    if "categorias" in chart_paths and chart_paths["categorias"].exists():
        elements.append(Image(str(chart_paths["categorias"]), width=6.5 * inch, height=3.45 * inch))
        elements.append(Spacer(1, 8))

    by_prod = (
        df.groupby(["producto", "categoria"], as_index=False)
        .agg(unidades=("cantidad", "sum"), ingresos=("total_venta", "sum"))
        .sort_values("ingresos", ascending=False)
    )
    prod_rows = [["Producto", "Categoría", "Unidades", "Ingresos (COP)"]]
    for row in by_prod.itertuples(index=False):
        prod_rows.append([row.producto, row.categoria, f"{int(row.unidades):,}", f"${row.ingresos:,.0f}"])

    t_prod = Table(prod_rows, colWidths=[2.8 * inch, 1.5 * inch, 1.1 * inch, 1.8 * inch])
    t_prod.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), STEEL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(t_prod)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("4. Tendencia Diaria de Ventas", section_style))
    if "tendencia" in chart_paths and chart_paths["tendencia"].exists():
        elements.append(Image(str(chart_paths["tendencia"]), width=6.6 * inch, height=3.0 * inch))

    doc.build(elements)
    return output_path
