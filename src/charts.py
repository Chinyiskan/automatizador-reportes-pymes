"""Generación de gráficas corporativas de alta resolución con Matplotlib."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

from src.config import COLORS


def _cop_formatter(x, _pos):
    if x >= 1_000_000:
        return f"${x / 1_000_000:.1f}M"
    if x >= 1_000:
        return f"${x / 1_000:.0f}k"
    return f"${x:.0f}"


def generate_charts(df: pd.DataFrame, charts_dir: Path) -> dict[str, Path]:
    """Genera 3 gráficas clave en PNG y devuelve sus rutas."""
    charts_dir = Path(charts_dir)
    charts_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = COLORS["border"]

    paths = {}

    # 1. Ventas por Sucursal / Canal (Barras Horizontales)
    by_branch = df.groupby("sucursal")["total_venta"].sum().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=160)
    bars = ax.barh(by_branch.index, by_branch.values, color=COLORS["primary"], height=0.58)
    ax.set_title("Ingresos Totales por Sucursal / Canal", fontsize=12, fontweight="bold", color=COLORS["primary"], pad=12)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_cop_formatter))
    ax.grid(axis="x", linestyle="--", alpha=0.4, color=COLORS["muted"])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    max_val = by_branch.max() if len(by_branch) else 1
    ax.set_xlim(0, max_val * 1.22)
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max_val * 0.02, bar.get_y() + bar.get_height() / 2,
                f"${w:,.0f}", va="center", fontsize=8.5, fontweight="bold", color="#222222")
    fig.tight_layout()
    p1 = charts_dir / "ventas_por_sucursal.png"
    fig.savefig(p1)
    plt.close(fig)
    paths["sucursales"] = p1

    # 2. Participación por Categoría (Barras Verticales limpias)
    by_cat = df.groupby("categoria")["total_venta"].sum().sort_values(ascending=False)
    palette = [COLORS["primary"], COLORS["secondary"], COLORS["accent"], COLORS["warning"], COLORS["muted"]]
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=160)
    bars = ax.bar(by_cat.index, by_cat.values, color=palette[:len(by_cat)], width=0.55)
    ax.set_title("Ingresos por Categoría de Producto", fontsize=12, fontweight="bold", color=COLORS["primary"], pad=12)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_cop_formatter))
    ax.grid(axis="y", linestyle="--", alpha=0.4, color=COLORS["muted"])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    max_c = by_cat.max() if len(by_cat) else 1
    ax.set_ylim(0, max_c * 1.18)
    total_all = by_cat.sum() or 1
    for bar in bars:
        h = bar.get_height()
        pct = (h / total_all) * 100
        ax.text(bar.get_x() + bar.get_width() / 2, h + max_c * 0.025,
                f"${h:,.0f}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#222222")
    fig.tight_layout()
    p2 = charts_dir / "ventas_por_categoria.png"
    fig.savefig(p2)
    plt.close(fig)
    paths["categorias"] = p2

    # 3. Evolución de Ventas en el Periodo (Línea con área suave)
    by_day = df.groupby("fecha")["total_venta"].sum().sort_index()
    fig, ax = plt.subplots(figsize=(8.0, 3.6), dpi=160)
    ax.plot(by_day.index, by_day.values, color=COLORS["secondary"], marker="o", linewidth=2.2, markersize=5)
    ax.fill_between(by_day.index, by_day.values, color=COLORS["secondary"], alpha=0.12)
    ax.set_title("Tendencia Diaria de Ventas Consolidadas", fontsize=12, fontweight="bold", color=COLORS["primary"], pad=12)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_cop_formatter))
    ax.grid(True, linestyle="--", alpha=0.35, color=COLORS["muted"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.autofmt_xdate(rotation=30)
    fig.tight_layout()
    p3 = charts_dir / "tendencia_diaria.png"
    fig.savefig(p3)
    plt.close(fig)
    paths["tendencia"] = p3

    return paths
