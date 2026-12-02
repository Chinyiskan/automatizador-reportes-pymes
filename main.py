"""Punto de entrada CLI del Automatizador de Reportes para PyMEs."""

import argparse
import os
import time
from pathlib import Path

from src.config import DEFAULT_COMPANY
from src.loader import load_local_files, load_google_sheet
from src.cleaner import clean_and_consolidate
from src.charts import generate_charts
from src.excel_reporter import build_excel_report
from src.pdf_reporter import build_pdf_report
from src.notifier import send_email_report, send_telegram_report


def run_pipeline(
    input_dir: Path,
    output_dir: Path,
    company_name: str = DEFAULT_COMPANY,
    google_sheet_id: str | None = None,
    worksheet_name: str = "Ventas",
    credentials_file: str = "credentials.json",
    send_email: bool = False,
    send_telegram: bool = False,
) -> dict:
    start = time.perf_counter()
    output_dir = Path(output_dir)
    charts_dir = output_dir / "charts"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("1/5 Cargando fuentes de datos...")
    if google_sheet_id:
        datasets = load_google_sheet(google_sheet_id, worksheet_name, credentials_file)
    else:
        datasets = load_local_files(input_dir)

    print("2/5 Limpiando y consolidando registros...")
    clean_df, audit = clean_and_consolidate(datasets)

    print("3/5 Generando gráficas ejecutivas...")
    chart_paths = generate_charts(clean_df, charts_dir)

    print("4/5 Construyendo reporte en Excel (.xlsx)...")
    excel_path = build_excel_report(clean_df, audit, output_dir / "Reporte_Consolidado_Ventas.xlsx", company_name)

    print("5/5 Construyendo reporte ejecutivo en PDF (.pdf)...")
    pdf_path = build_pdf_report(clean_df, audit, chart_paths, output_dir / "Reporte_Ejecutivo_Ventas.pdf", company_name)

    if send_email:
        print("-> Enviando reporte por correo electrónico (SMTP)...")
        send_email_report([excel_path, pdf_path], audit, company_name)

    if send_telegram:
        print("-> Enviando reporte por Telegram...")
        send_telegram_report([excel_path, pdf_path], audit, company_name)

    elapsed = time.perf_counter() - start
    print(f"\nProceso completado en {elapsed:.2f} segundos.")
    print(f"  - Excel generado: {excel_path}")
    print(f"  - PDF generado:   {pdf_path}")
    print(f"  - Ingresos consolidados: ${audit['ingresos_totales']:,.0f} ({audit['registros_validos_finales']} facturas válidas)")
    return {"excel": excel_path, "pdf": pdf_path, "audit": audit, "elapsed": elapsed}


def parse_args():
    parser = argparse.ArgumentParser(description="Automatizador de Reportes de Ventas para PyMEs (Excel + PDF)")
    parser.add_argument("--input", type=Path, default=Path("data/raw"), help="Carpeta con archivos .xlsx y .csv")
    parser.add_argument("--output", type=Path, default=Path("output"), help="Carpeta de salida para los reportes")
    parser.add_argument("--company", type=str, default=DEFAULT_COMPANY, help="Nombre de la empresa en el reporte")
    parser.add_argument("--google-sheet-id", type=str, default=os.getenv("GOOGLE_SHEET_ID") or None, help="ID de Google Sheet (opcional)")
    parser.add_argument("--worksheet", type=str, default=os.getenv("GOOGLE_WORKSHEET_NAME", "Ventas"), help="Pestaña de Google Sheet")
    parser.add_argument("--credentials", type=str, default=os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json"), help="JSON de Service Account")
    parser.add_argument("--send-email", action="store_true", help="Enviar reportes por correo SMTP")
    parser.add_argument("--send-telegram", action="store_true", help="Enviar reportes por Telegram Bot")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(
        input_dir=args.input,
        output_dir=args.output,
        company_name=args.company,
        google_sheet_id=args.google_sheet_id,
        worksheet_name=args.worksheet,
        credentials_file=args.credentials,
        send_email=args.send_email,
        send_telegram=args.send_telegram,
    )
