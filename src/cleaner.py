"""Limpieza, normalización y consolidación de datos de ventas."""

import re
import unicodedata
import pandas as pd

from src.config import COLUMN_ALIASES, CANCELLED_STATUSES, STANDARD_COLUMNS


def _normalize_col_name(col: str) -> str:
    return re.sub(r"\s+", " ", str(col).strip().lower())


def _map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renombra columnas heterogéneas al esquema estándar."""
    rename_map = {}
    for col in df.columns:
        if col.startswith("_"):
            continue
        norm = _normalize_col_name(col)
        for standard_name, aliases in COLUMN_ALIASES.items():
            if norm in aliases or norm == standard_name:
                rename_map[col] = standard_name
                break
    return df.rename(columns=rename_map)


def _parse_currency(value) -> float:
    """Convierte textos como '$ 180.000', 'COP 250.000', '$250,000' o '180000.00' a float."""
    if pd.isna(value):
        return float("nan")
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    text = re.sub(r"(?i)(cop|usd|\$|\s)", "", text)
    if not text:
        return float("nan")

    # Caso con punto de miles (ej. 180.000 o 1.250.000)
    if re.match(r"^\d{1,3}(\.\d{3})+$", text):
        text = text.replace(".", "")
    # Caso con coma de miles (ej. 250,000)
    elif re.match(r"^\d{1,3}(,\d{3})+$", text):
        text = text.replace(",", "")
    # Caso europeo con coma decimal (ej. 180.000,50)
    elif "," in text and "." in text and text.rfind(",") > text.rfind("."):
        text = text.replace(".", "").replace(",", ".")
    else:
        text = text.replace(",", "")

    try:
        return float(text)
    except ValueError:
        return float("nan")


def _parse_date(value):
    """Parsea fechas en formatos DD/MM/YYYY, YYYY-MM-DD y YYYY/MM/DD."""
    if pd.isna(value):
        return pd.NaT
    if isinstance(value, pd.Timestamp):
        return value
    text = str(value).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            continue
    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )


def _canonicalize_names(series: pd.Series) -> pd.Series:
    """Unifica nombres con y sin tildes / mayúsculas (ej. 'carlos pérez' y 'Carlos Perez')."""
    cleaned = series.fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    cleaned = cleaned.apply(lambda s: s.title() if s else "Sin Asignar")

    # Preferir la versión con tilde cuando exista el mismo nombre sin tilde
    canonical_map = {}
    for val in cleaned.unique():
        key = _strip_accents(val).lower()
        existing = canonical_map.get(key)
        if existing is None:
            canonical_map[key] = val
        else:
            # Si la nueva versión tiene más caracteres acentuados, preferirla
            if sum(ord(c) > 127 for c in val) > sum(ord(c) > 127 for c in existing):
                canonical_map[key] = val

    return cleaned.apply(lambda v: canonical_map[_strip_accents(v).lower()])


def clean_and_consolidate(datasets: list[tuple[str, pd.DataFrame]]) -> tuple[pd.DataFrame, dict]:
    """Consolida, limpia y audita todos los DataFrames cargados."""
    frames = []
    raw_rows_total = 0

    for filename, raw_df in datasets:
        raw_rows_total += len(raw_df)
        df = _map_columns(raw_df.copy())
        df["archivo_origen"] = df["_archivo_origen"]

        if "sucursal" not in df.columns:
            df["sucursal"] = df["_sucursal_inferida"]
        else:
            df["sucursal"] = df["sucursal"].fillna(df["_sucursal_inferida"])
            df["sucursal"] = df["sucursal"].astype(str).str.strip()
            df.loc[df["sucursal"] == "", "sucursal"] = df["_sucursal_inferida"]
            # Estandarizar 'Centro' -> 'Sucursal Centro'
            df["sucursal"] = df["sucursal"].apply(
                lambda x: f"Sucursal {x.title()}" if x.lower() in {"norte", "sur", "centro", "este", "oeste"} else x.title()
            )

        for col in ["factura_id", "fecha", "vendedor", "producto", "categoria",
                    "cantidad", "precio_unitario", "metodo_pago", "estado"]:
            if col not in df.columns:
                df[col] = None

        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    # 1. Eliminar filas totalmente vacías o sin factura/producto
    before = len(combined)
    combined["factura_id"] = combined["factura_id"].astype(str).str.strip()
    is_empty = combined["factura_id"].isin({"", "nan", "None"}) | combined["producto"].isna()
    is_total_row = combined["factura_id"].str.upper().str.contains("TOTAL|SUBTOTAL|RESUMEN", na=False)
    empty_or_total_removed = int((is_empty | is_total_row).sum())
    combined = combined[~(is_empty | is_total_row)].copy()

    # 2. Normalizar tipos: fechas, precios, cantidades y textos
    combined["fecha"] = combined["fecha"].apply(_parse_date)
    combined["precio_unitario"] = combined["precio_unitario"].apply(_parse_currency)
    combined["cantidad"] = pd.to_numeric(combined["cantidad"], errors="coerce")

    combined["vendedor"] = _canonicalize_names(combined["vendedor"])
    combined["producto"] = combined["producto"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    combined["categoria"] = combined["categoria"].fillna("").astype(str).str.strip()
    combined["metodo_pago"] = _canonicalize_names(combined["metodo_pago"].fillna("No Especificado"))
    combined["estado"] = combined["estado"].fillna("Completado").astype(str).str.strip().str.title()

    # Normalizar categorías y rellenar faltantes buscando por producto
    combined.loc[combined["categoria"] != "", "categoria"] = _canonicalize_names(
        combined.loc[combined["categoria"] != "", "categoria"]
    )
    prod_cat_map = (
        combined[combined["categoria"] != ""]
        .groupby("producto")["categoria"]
        .agg(lambda s: s.mode().iloc[0])
        .to_dict()
    )
    missing_cat_mask = combined["categoria"] == ""
    missing_categories_filled = int(missing_cat_mask.sum())
    combined.loc[missing_cat_mask, "categoria"] = (
        combined.loc[missing_cat_mask, "producto"].map(prod_cat_map).fillna("Sin Categoría")
    )

    # 3. Eliminar registros duplicados por ID de factura + producto + fecha
    before_dedup = len(combined)
    combined = combined.drop_duplicates(subset=["factura_id", "producto", "fecha"], keep="first")
    duplicates_removed = before_dedup - len(combined)

    # 4. Filtrar filas con cantidades o precios inválidos (<= 0 o NaN)
    invalid_mask = (
        combined["cantidad"].isna()
        | (combined["cantidad"] <= 0)
        | combined["precio_unitario"].isna()
        | (combined["precio_unitario"] <= 0)
        | combined["fecha"].isna()
    )
    invalid_rows_removed = int(invalid_mask.sum())
    combined = combined[~invalid_mask].copy()

    # 5. Separar pedidos anulados/cancelados (se reportan en auditoría pero no suman a ingresos)
    cancelled_mask = combined["estado"].str.lower().isin(CANCELLED_STATUSES)
    cancelled_rows_excluded = int(cancelled_mask.sum())
    valid_df = combined[~cancelled_mask].copy()

    # 6. Calcular total de venta y ordenar por fecha
    valid_df["cantidad"] = valid_df["cantidad"].astype(int)
    valid_df["total_venta"] = valid_df["cantidad"] * valid_df["precio_unitario"]
    valid_df = valid_df.sort_values(["fecha", "factura_id"]).reset_index(drop=True)
    valid_df = valid_df[STANDARD_COLUMNS]

    audit = {
        "archivos_procesados": len(datasets),
        "filas_crudas_leidas": raw_rows_total,
        "filas_vacias_o_totales_eliminadas": empty_or_total_removed,
        "duplicados_eliminados": duplicates_removed,
        "registros_invalidos_eliminados": invalid_rows_removed,
        "pedidos_anulados_excluidos": cancelled_rows_excluded,
        "categorias_faltantes_completadas": missing_categories_filled,
        "registros_validos_finales": len(valid_df),
        "ingresos_totales": float(valid_df["total_venta"].sum()),
        "unidades_totales": int(valid_df["cantidad"].sum()),
        "ticket_promedio": float(valid_df["total_venta"].mean()) if len(valid_df) else 0.0,
        "fecha_inicio": valid_df["fecha"].min().strftime("%Y-%m-%d") if len(valid_df) else "N/A",
        "fecha_fin": valid_df["fecha"].max().strftime("%Y-%m-%d") if len(valid_df) else "N/A",
    }

    return valid_df, audit
