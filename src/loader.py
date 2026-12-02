"""Carga de archivos Excel (.xlsx/.xls), CSV y hojas de Google Sheets."""

from pathlib import Path
import csv
import re
import pandas as pd
import openpyxl

from src.config import COLUMN_ALIASES

ALL_KNOWN_HEADERS = {alias.lower().strip() for aliases in COLUMN_ALIASES.values() for alias in aliases}


def _infer_branch_from_filename(filename: str) -> str:
    """Infiere el nombre de la sucursal/canal a partir del nombre del archivo."""
    name = filename.lower()
    mapping = [
        ("norte", "Sucursal Norte"),
        ("sur", "Sucursal Sur"),
        ("centro", "Sucursal Centro"),
        ("shopify", "E-Commerce"),
        ("ecommerce", "E-Commerce"),
        ("web", "E-Commerce"),
        ("mayorista", "Distribuidor Mayorista"),
        ("distribuidor", "Distribuidor Mayorista"),
    ]
    for keyword, label in mapping:
        if keyword in name:
            return label
    clean_stem = re.sub(r"[_\-]+", " ", Path(filename).stem).strip().title()
    return clean_stem or "General"


def _detect_excel_header_row(filepath: Path, sheet_name=0, max_rows: int = 10) -> int:
    """Detecta automáticamente en qué fila comienzan los encabezados reales de un Excel."""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.worksheets[sheet_name] if isinstance(sheet_name, int) else wb[sheet_name]
    best_row = 0
    best_score = -1

    for idx, row in enumerate(ws.iter_rows(max_row=max_rows, values_only=True)):
        values = [str(cell).strip().lower() for cell in row if cell is not None]
        score = sum(1 for v in values if v in ALL_KNOWN_HEADERS)
        if score > best_score:
            best_score = score
            best_row = idx
    wb.close()
    return best_row


def _detect_csv_delimiter(filepath: Path) -> str:
    """Detecta automáticamente si el CSV usa coma, punto y coma o tabulador."""
    sample = filepath.read_text(encoding="utf-8-sig", errors="replace")[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        return ";" if sample.count(";") > sample.count(",") else ","


def load_local_files(input_dir: Path) -> list[tuple[str, pd.DataFrame]]:
    """Lee todos los archivos .xlsx, .xls y .csv de una carpeta."""
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise FileNotFoundError(f"La carpeta de entrada no existe: {input_dir}")

    datasets = []
    files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".xlsx", ".xls", ".csv"} and not p.name.startswith("~$")
    )

    if not files:
        raise ValueError(f"No se encontraron archivos Excel o CSV en: {input_dir}")

    for filepath in files:
        if filepath.suffix.lower() == ".csv":
            sep = _detect_csv_delimiter(filepath)
            df = pd.read_csv(filepath, sep=sep, encoding="utf-8-sig")
        else:
            header_row = _detect_excel_header_row(filepath)
            df = pd.read_excel(filepath, header=header_row)

        df["_archivo_origen"] = filepath.name
        df["_sucursal_inferida"] = _infer_branch_from_filename(filepath.name)
        datasets.append((filepath.name, df))

    return datasets


def load_google_sheet(sheet_id: str, worksheet_name: str, credentials_file: str) -> list[tuple[str, pd.DataFrame]]:
    """Lee datos directamente desde una hoja de Google Sheets usando una Service Account."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError as exc:
        raise ImportError(
            "Para usar Google Sheets instala: pip install gspread google-auth"
        ) from exc

    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = Credentials.from_service_account_file(credentials_file, scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(sheet_id)
    worksheet = sheet.worksheet(worksheet_name)
    records = worksheet.get_all_records()
    df = pd.DataFrame(records)
    df["_archivo_origen"] = f"GoogleSheets:{worksheet_name}"
    df["_sucursal_inferida"] = worksheet_name
    return [(f"GoogleSheets:{worksheet_name}", df)]
