"""
FASE 2 — Análisis Exploratorio de Datos (EDA).

¿Qué hace este script?
  Lee el dataset de tráfico generado en la Fase 1 y produce 5 gráficos PNG
  que revelan los patrones de tráfico en Huamanga. Estos gráficos se usan
  en la app Streamlit y en el informe académico del proyecto.

Gráficos generados (guardados en graficos/):
  1. grafico_trafico_por_hora.png   — flujo promedio hora a hora (0-23 h)
  2. grafico_top15_vias.png         — las 15 calles más congestionadas
  3. grafico_festivo_vs_normal.png  — comparación días festivos vs normales
  4. grafico_por_tipo_vehiculo.png  — distribución por tipo de vehículo
  5. grafico_heatmap_hora_dia.png   — mapa de calor hora × día de semana
"""
import sys, os, warnings
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
TRAFICO_CSV = os.path.join(BASE_DIR, "data", "trafico_vehicular_huamanga.csv")
GRAFICOS    = os.path.join(BASE_DIR, "graficos")
os.makedirs(GRAFICOS, exist_ok=True)

# ─── Estilo visual global para todos los gráficos (tema oscuro azul marino) ────
plt.rcParams.update({
    "figure.facecolor":  "#0D1B2A",
    "axes.facecolor":    "#0D1B2A",
    "axes.edgecolor":    "#4A6FA5",
    "axes.labelcolor":   "white",
    "xtick.color":       "white",
    "ytick.color":       "white",
    "text.color":        "white",
    "grid.color":        "#1E3A5F",
    "grid.linestyle":    "--",
    "grid.alpha":        0.5,
    "font.family":       "DejaVu Sans",
})

AZUL   = "#1E90FF"
NARANJA= "#FF8C00"
VERDE  = "#2ECC71"
ROJO   = "#E74C3C"


def load_data() -> pd.DataFrame:
    """Carga el CSV de tráfico y convierte tipos: fecha→datetime, hora e cantidad→número."""
    df = pd.read_csv(TRAFICO_CSV, encoding="utf-8-sig")
    df["fecha"]    = pd.to_datetime(df["fecha"])
    df["hora"]     = pd.to_numeric(df["hora"], errors="coerce")
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(0)
    return df


# ── 1. Tráfico promedio por hora ─────────────────────────────────────────────
def g1_por_hora(df: pd.DataFrame):
    """
    Gráfico de línea: promedio de vehículos para cada hora del día (0-23 h).
    Muestra los picos de la mañana (7-9 h) y la tarde (17-19 h).
    Permite identificar las horas de mayor congestión en Huamanga.
    """
    por_hora = df.groupby("hora")["cantidad"].mean().reset_index()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(por_hora["hora"], por_hora["cantidad"],
            color=AZUL, linewidth=2.5, marker="o", markersize=5, zorder=3)
    ax.fill_between(por_hora["hora"], por_hora["cantidad"],
                    alpha=0.18, color=AZUL)
    # Marcar picos
    pico_m = por_hora.loc[por_hora["cantidad"].idxmax()]
    ax.annotate(f"Pico: {pico_m['cantidad']:.1f} veh.",
                xy=(pico_m["hora"], pico_m["cantidad"]),
                xytext=(pico_m["hora"] + 1, pico_m["cantidad"] + 1),
                color=NARANJA, fontsize=9,
                arrowprops=dict(arrowstyle="->", color=NARANJA))
    ax.set_title("Promedio de Vehículos por Hora del Día — Huamanga 2024",
                 fontsize=14, fontweight="bold", pad=14)
    ax.set_xlabel("Hora del día (0 = medianoche)", fontsize=11)
    ax.set_ylabel("Cantidad promedio de vehículos", fontsize=11)
    ax.set_xticks(range(0, 24))
    ax.grid(True)
    ax.set_xlim(-0.5, 23.5)
    fig.tight_layout()
    path = os.path.join(GRAFICOS, "grafico_trafico_por_hora.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] {os.path.basename(path)}")


# ── 2. Top 15 vías más transitadas ──────────────────────────────────────────
def g2_top15(df: pd.DataFrame):
    """
    Gráfico de barras horizontales: las 15 calles con mayor flujo vehicular total.
    Agrupa el total acumulado de vehículos por nombre de vía en todo el período.
    Permite identificar los corredores más importantes de la ciudad.
    """
    top = (df.groupby("nombre_via")["cantidad"]
             .sum()
             .sort_values(ascending=False)
             .head(15)
             .reset_index())
    top["nombre_via"] = top["nombre_via"].apply(
        lambda x: x[:32] + "..." if len(x) > 35 else x
    )
    fig, ax = plt.subplots(figsize=(11, 7))
    bars = ax.barh(top["nombre_via"][::-1], top["cantidad"][::-1],
                   color=AZUL, edgecolor="#1565C0", height=0.65)
    for bar, val in zip(bars, top["cantidad"][::-1]):
        ax.text(bar.get_width() + top["cantidad"].max() * 0.01,
                bar.get_y() + bar.get_height() / 2,
                f"{int(val):,}", va="center", fontsize=8, color="white")
    ax.set_title("Top 15 Vías con Mayor Flujo Vehicular — Huamanga 2024",
                 fontsize=13, fontweight="bold", pad=14)
    ax.set_xlabel("Total de vehículos registrados", fontsize=11)
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(axis="x", alpha=0.4)
    fig.tight_layout()
    path = os.path.join(GRAFICOS, "grafico_top15_vias.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] {os.path.basename(path)}")


# ── 3. Festivo vs Normal ─────────────────────────────────────────────────────
def g3_festivo(df: pd.DataFrame):
    """
    Gráfico de barras: promedio de vehículos en días festivos vs días normales.
    Cuantifica el impacto de las festividades ayacuchanas en el tráfico.
    """
    df2 = df.copy()
    df2["es_festivo"] = df2["es_festivo"].fillna("No").astype(str)
    comp = (df2.groupby("es_festivo")["cantidad"]
               .mean()
               .reset_index()
               .rename(columns={"es_festivo": "Tipo de día"}))
    comp["Tipo de día"] = comp["Tipo de día"].map({"Sí": "Día festivo", "No": "Día normal"}).fillna("Otro")
    colores = [NARANJA, AZUL] if comp.iloc[0]["Tipo de día"] == "Día festivo" else [AZUL, NARANJA]
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(comp["Tipo de día"], comp["cantidad"],
                  color=colores, edgecolor="#333", width=0.45)
    for bar, val in zip(bars, comp["cantidad"]):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.3,
                f"{val:.2f}", ha="center", fontsize=11, fontweight="bold", color="white")
    ax.set_title("Promedio de Vehículos: Días Festivos vs Días Normales",
                 fontsize=13, fontweight="bold", pad=14)
    ax.set_ylabel("Cantidad promedio de vehículos", fontsize=11)
    ax.grid(axis="y", alpha=0.4)
    fig.tight_layout()
    path = os.path.join(GRAFICOS, "grafico_festivo_vs_normal.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] {os.path.basename(path)}")


# ── 4. Por tipo de vehículo ──────────────────────────────────────────────────
def g4_tipo_vehiculo(df: pd.DataFrame):
    """
    Gráfico de barras: total de vehículos registrados por tipo (auto, mototaxi, bus, etc.).
    Muestra la composición del parque automotor que circula en Huamanga.
    """
    por_tipo = (df.groupby("tipo_vehiculo")["cantidad"]
                  .sum()
                  .sort_values(ascending=False)
                  .reset_index())
    palette = [AZUL, NARANJA, VERDE, ROJO, "#9B59B6", "#F1C40F"]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(por_tipo["tipo_vehiculo"], por_tipo["cantidad"],
                  color=palette[:len(por_tipo)], edgecolor="#333", width=0.55)
    for bar, val in zip(bars, por_tipo["cantidad"]):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + por_tipo["cantidad"].max() * 0.01,
                f"{int(val):,}", ha="center", fontsize=9, color="white")
    ax.set_title("Total de Vehículos por Tipo — Huamanga 2024",
                 fontsize=13, fontweight="bold", pad=14)
    ax.set_xlabel("Tipo de vehículo", fontsize=11)
    ax.set_ylabel("Total de vehículos", fontsize=11)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(axis="y", alpha=0.4)
    fig.tight_layout()
    path = os.path.join(GRAFICOS, "grafico_por_tipo_vehiculo.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] {os.path.basename(path)}")


# ── 5. Heatmap hora × día de semana ─────────────────────────────────────────
def g5_heatmap(df: pd.DataFrame):
    """
    Mapa de calor (heatmap): intensidad del tráfico para cada combinación
    de hora del día (eje X) y día de la semana (eje Y).
    Permite ver de un vistazo cuándo hay más tráfico en Huamanga.
    Colores: amarillo = poco tráfico → rojo oscuro = tráfico crítico.
    """
    orden_dias = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"]
    pivot = (df.groupby(["dia", "hora"])["cantidad"]
               .mean()
               .unstack(fill_value=0))
    pivot = pivot.reindex([d for d in orden_dias if d in pivot.index])
    fig, ax = plt.subplots(figsize=(14, 5))
    sns.heatmap(
        pivot, ax=ax,
        cmap="YlOrRd",
        linewidths=0.3,
        linecolor="#0D1B2A",
        annot=False,
        cbar_kws={"label": "Promedio vehículos"},
    )
    ax.set_title("Mapa de Calor: Flujo Vehicular por Hora y Día de Semana",
                 fontsize=13, fontweight="bold", pad=14)
    ax.set_xlabel("Hora del día", fontsize=11)
    ax.set_ylabel("Día de semana", fontsize=11)
    ax.tick_params(axis="both", colors="white")
    ax.collections[0].colorbar.ax.yaxis.label.set_color("white")
    ax.collections[0].colorbar.ax.tick_params(colors="white")
    fig.tight_layout()
    path = os.path.join(GRAFICOS, "grafico_heatmap_hora_dia.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [OK] {os.path.basename(path)}")


def main():
    print("=" * 60)
    print(" FASE 3 — ANÁLISIS EXPLORATORIO (EDA)")
    print("=" * 60)
    print(f"Cargando datos de tráfico...")
    df = load_data()
    print(f"  → {len(df):,} registros  |  columnas: {list(df.columns)}")
    print()
    print("Generando gráficos...")
    g1_por_hora(df)
    g2_top15(df)
    g3_festivo(df)
    g4_tipo_vehiculo(df)
    g5_heatmap(df)
    print()
    print(f"Gráficos guardados en: {GRAFICOS}")
    print("[OK] Fase 3 completada")


if __name__ == "__main__":
    main()
