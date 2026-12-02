# Automatizador de reportes de ventas

[![Pruebas](https://github.com/Chinyiskan/automatizador-reportes-pymes/actions/workflows/tests.yml/badge.svg)](https://github.com/Chinyiskan/automatizador-reportes-pymes/actions/workflows/tests.yml)

Programa en Python que junta archivos de ventas de varias sucursales, los limpia y genera un reporte en Excel y otro en PDF. Está pensado para pequeñas y medianas empresas que hoy consolidan esos archivos a mano cada semana o cada mes.

> Proyecto de demostración. Los datos de `data/raw` son de ejemplo y no pertenecen a ninguna empresa real.

![Antes y después de la limpieza](docs/img/antes-despues.png)

## Problema

Cada sucursal o canal de venta (tienda, e-commerce, mayorista) exporta sus ventas a su manera:

- Encabezados distintos: `ID_Factura`, `Nro_Doc`, `order_id`, `Factura`.
- Filas de título arriba de la tabla, filas vacías y filas de "TOTAL" mezcladas con los datos.
- Fechas en varios formatos: `02/10/2026`, `2026-10-01`, `2026/10/02`.
- Precios guardados como texto: `$ 180.000`, `COP 250.000`, `$250,000`.
- Facturas duplicadas, nombres con distinta escritura (`carlos pérez`, `Carlos Perez`), cantidades negativas y pedidos anulados.

## Qué hace

1. **Carga** archivos `.xlsx` y `.csv` (incluidos los separados por punto y coma), o una hoja de Google Sheets.
2. **Unifica** nombres de columnas, fechas, precios, vendedores, sucursales y categorías.
3. **Limpia** duplicados, filas vacías o de totales, registros inválidos y pedidos anulados. Todo queda contado en un resumen de auditoría.
4. **Genera** un Excel de 5 hojas con fórmulas y una gráfica, y un PDF ejecutivo de 2 páginas.
5. **Envía** los archivos por correo (SMTP) o por Telegram, si se configura.

## Resultado con los datos de ejemplo

| Dato | Valor |
|---|---|
| Archivos de entrada | 5 (3 Excel y 2 CSV) |
| Filas leídas | 48 |
| Filas vacías o de totales | 2 |
| Duplicados eliminados | 3 |
| Registros inválidos | 1 |
| Pedidos anulados excluidos | 3 |
| Facturas válidas | 39 |
| Ingresos consolidados | $26.865.000 |
| Tiempo de proceso | menos de 1 segundo |

![Reporte ejecutivo en PDF](docs/img/reporte-pdf.png)

![Gráficas del reporte](docs/img/graficas.png)

Los archivos generados con estos datos están en [`output_ejemplo/`](output_ejemplo/).

## Cómo usarlo

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py --input data/raw --output output
```

Opciones:

| Opción | Para qué sirve |
|---|---|
| `--input` | Carpeta con los `.xlsx` y `.csv` (por defecto `data/raw`) |
| `--output` | Carpeta donde se guardan los reportes (por defecto `output`) |
| `--company` | Nombre de la empresa que aparece en los reportes |
| `--google-sheet-id`, `--worksheet`, `--credentials` | Leer desde Google Sheets con una cuenta de servicio |
| `--send-email`, `--send-telegram` | Enviar los reportes al terminar |

### Envío por correo o Telegram

Copia `.env.example` a `.env`, completa tus credenciales y ejecuta:

```bash
python main.py --input data/raw --output output --send-email --send-telegram
```

### Archivos con otros encabezados

Los nombres de columna que reconoce el programa están en `src/config.py` (`COLUMN_ALIASES`). Si una sucursal usa un encabezado nuevo, se agrega ahí.

## Pruebas

```bash
python -m unittest discover -s tests
```

Las 3 pruebas cubren la lectura de formatos de precio, la limpieza de los datos de ejemplo (con los conteos exactos de la tabla) y el proceso completo hasta generar el Excel y el PDF. También se ejecutan en cada cambio con GitHub Actions.

## Estructura

```text
├── data/raw/            Archivos de ejemplo (Excel y CSV desordenados)
├── output_ejemplo/      Reportes generados con esos datos
├── src/
│   ├── config.py        Alias de columnas y configuración
│   ├── loader.py        Lectura de Excel, CSV y Google Sheets
│   ├── cleaner.py       Limpieza, deduplicación y auditoría
│   ├── charts.py        Gráficas con matplotlib
│   ├── excel_reporter.py  Excel con fórmulas y gráfica
│   ├── pdf_reporter.py  PDF ejecutivo
│   └── notifier.py      Envío por correo y Telegram
├── tests/test_pipeline.py
└── main.py              Línea de comandos
```

## ¿Para quién es?

- **Dueños de negocio y administrativos:** si cada semana o cada mes juntas archivos de ventas de varias sucursales y los arreglas a mano en Excel, este programa lo hace con un solo comando y te deja un reporte listo para presentar.
- **Quien revisa mi trabajo técnico:** un flujo de datos completo con carga, limpieza con auditoría, generación de Excel y PDF, pruebas automáticas y envío opcional por correo o Telegram.

## Límites actuales

- Los formatos de columnas que reconoce están definidos en el código. Si tu empresa usa otros nombres, se agregan en minutos.
- El envío por correo, Telegram y la lectura desde Google Sheets dependen de tus propias credenciales, por eso no los probé con cuentas reales.

## ¿Lo quieres para tu negocio?

Puedo adaptarlo a tus archivos reales: tus columnas, tus sucursales, el diseño de tu reporte y el envío automático (programado cada semana o cada mes). Escríbeme por mi perfil de Workana o por [LinkedIn](https://www.linkedin.com/in/camilocharry).

## Autor

David Camilo Pardo Charry · [GitHub](https://github.com/Chinyiskan)
