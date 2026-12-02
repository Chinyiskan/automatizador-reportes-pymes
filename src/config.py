"""Configuración centralizada, mapeo de columnas y constantes."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Mapeo de posibles nombres de columna (en español e inglés) a esquema estándar
COLUMN_ALIASES = {
    "factura_id": [
        "id_factura", "factura", "nro_doc", "order_id", "numero_factura",
        "num_factura", "doc", "codigo", "folio", "comprobante"
    ],
    "fecha": [
        "fecha venta", "fecha", "fec.", "fec", "order_date", "date", "fecha_venta"
    ],
    "vendedor": [
        "vendedor", "asesor", "ejecutivo", "sales_rep", "comercial", "agente"
    ],
    "producto": [
        "producto", "item", "art.", "art", "product_name", "articulo", "descripcion"
    ],
    "categoria": [
        "categoría", "categoria", "linea", "línea", "rubro", "category", "tipo"
    ],
    "cantidad": [
        "cantidad", "cant.", "cant", "qty", "unidades", "uds", "quantity"
    ],
    "precio_unitario": [
        "valor unit.", "valor unit", "precio", "precio_unitario", "unit_price",
        "precio unit", "precio unitario", "valor_unitario"
    ],
    "sucursal": [
        "sucursal", "sede", "tienda", "branch", "canal", "punto_venta"
    ],
    "metodo_pago": [
        "metodo pago", "método pago", "pago", "forma_pago", "payment_method",
        "metodo_pago", "medio_pago"
    ],
    "estado": [
        "estado", "status", "order_status", "situacion"
    ],
}

STANDARD_COLUMNS = [
    "factura_id", "fecha", "sucursal", "vendedor", "producto",
    "categoria", "cantidad", "precio_unitario", "total_venta",
    "metodo_pago", "estado", "archivo_origen"
]

CANCELLED_STATUSES = {"anulado", "cancelado", "cancelled", "canceled", "rechazado", "devuelto"}

# Paleta corporativa sobria para gráficas y reportes
COLORS = {
    "primary": "#1B365D",      # Azul marino oscuro
    "secondary": "#3B6998",    # Azul acero
    "accent": "#2E8B57",       # Verde esmeralda sobrio
    "warning": "#C87D28",      # Ámbar corporativo
    "muted": "#6C7A89",        # Gris pizarra
    "light_bg": "#F4F6F9",     # Fondo claro
    "border": "#D5DCE4",       # Borde gris suave
}

DEFAULT_COMPANY = os.getenv("COMPANY_NAME", "Comercializadora PyME S.A.S.")
