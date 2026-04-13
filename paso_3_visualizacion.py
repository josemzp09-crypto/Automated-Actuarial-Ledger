"""
AUTOMATED ACTUARIAL LEDGER
Visualización Estadística con Matplotlib y Seaborn

Objetivo: Graficar los fundamentos estadísticos de la cartera
usando la base consolidada generada en el Paso 3.

Gráficas generadas (guardadas en la misma carpeta del proyecto):
  01 — Distribución de prima neta (histograma + KDE)
  02 — Boxplot de prima neta por ramo
  03 — Siniestralidad por ramo (barras con IC)
  04 — Resultado técnico por zona (barras horizontales)
  05 — Heatmap de correlación entre variables numéricas
  06 — Scatter: prima neta vs suma asegurada (por ramo)
  07 — Distribución de siniestralidad (violin + strip)
  08 — Composición de cartera por estado (pie + dona)
  09 — Series de tiempo: primas por fecha de inicio (mensual)
  10 — Dashboard resumen (panel 2x3)
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches  # Para leyendas personalizadas
import seaborn as sns                  # Para estilos y gráficos estadísticos
import os

# ── Rutas del proyecto ─────────────────────────────────────
# INPUT_FILE apunta directamente al CSV de la base consolidada,
# que es el archivo que genera el Paso 3 en la misma carpeta.
BASE_DIR   = r"D:\Escritorio\PROYECTOS\1. Automated Actuarial Ledger"  # Ruta de carpeta local
INPUT_FILE = os.path.join(BASE_DIR, "base_consolidada.csv")            # Archivo generado en Paso 3
OUTPUT_DIR = BASE_DIR                                                  # Las gráficas se guardan en la misma carpeta
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Paleta de colores por ramo
PALETTE = {
    "VIDA-IND": "#2E75B6",
    "VIDA-GRP": "#1F3864",
    "GMM":      "#70AD47",
    "AUTOS":    "#ED7D31",
    "RC":       "#A5A5A5",
}

# Tema global de gráficas
sns.set_theme(style="whitegrid", font="DejaVu Sans")
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor":   "#F9F9F9",
    "axes.spines.top":  False,
    "axes.spines.right":False,
    "font.size": 10,
})


# Carga de datos

def cargar():
    # Lee la base consolidada generada por el Paso 2
    df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig", parse_dates=["fecha_inicio"])
    return df


def guardar(fig, nombre):
    # Guarda la figura en la carpeta del proyecto con el nombre indicado
    path = os.path.join(OUTPUT_DIR, nombre)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"    [OK] {nombre}")


# Gráfica 01: Histograma + KDE de prima neta

def g01_dist_prima(df):
    fig, ax = plt.subplots(figsize=(9, 5))
    # Recorte en p99 para evitar que los outliers distorsionen la escala
    data    = df["prima_neta"].clip(upper=df["prima_neta"].quantile(0.99))
    media   = data.mean()
    mediana = data.median()

    ax.hist(data, bins=40, color="#2E75B6", edgecolor="white",
            alpha=0.75, density=True, label="Frecuencia")
    data.plot.kde(ax=ax, color="#1F3864", linewidth=2, label="KDE")  # Densidad de Kernel
    ax.axvline(media,   color="#ED7D31", linestyle="--", lw=1.5, label=f"Media: ${media:,.0f}")
    ax.axvline(mediana, color="#70AD47", linestyle=":",  lw=1.5, label=f"Mediana: ${mediana:,.0f}")

    ax.set_title("Distribución de Prima Neta — Cartera Completa", fontweight="bold", pad=12)
    ax.set_xlabel("Prima Neta (MXN)")
    ax.set_ylabel("Densidad")
    ax.legend(framealpha=0.9)
    fig.tight_layout()
    guardar(fig, "01_dist_prima_neta.png")


# Gráfica 02: Boxplot prima neta por ramo

def g02_boxplot_ramo(df):
    fig, ax = plt.subplots(figsize=(10, 6))
    # Ordenar por mediana descendente para mejor lectura visual
    order = df.groupby("ramo")["prima_neta"].median().sort_values(ascending=False).index

    sns.boxplot(data=df, x="ramo", y="prima_neta", order=order,
                palette=list(PALETTE.values()),
                flierprops=dict(marker="o", markersize=3, alpha=0.4),
                ax=ax)

    ax.set_title("Distribución de Prima Neta por Ramo\n(se excluyen outliers > p99)",
                fontweight="bold", pad=12)
    ax.set_xlabel("Ramo")
    ax.set_ylabel("Prima Neta (MXN)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    fig.tight_layout()
    guardar(fig, "02_boxplot_prima_ramo.png")


# Gráfica 03: Siniestralidad por ramo (barras + IC 95%)

def g03_siniestralidad_ramo(df):
    g = df.groupby("ramo")["siniestralidad"].agg(["mean", "sem"]).reset_index()
    g = g.sort_values("mean", ascending=False)
    g["ci95"] = g["sem"] * 1.96  # Intervalo de confianza al 95%

    fig, ax = plt.subplots(figsize=(9, 5))
    colors  = [PALETTE.get(r, "#A5A5A5") for r in g["ramo"]]
    bars    = ax.bar(g["ramo"], g["mean"], color=colors, edgecolor="white",
                    yerr=g["ci95"], capsize=5,
                    error_kw={"elinewidth": 1.2, "ecolor": "#595959"})

    # Línea de referencia en 40% como umbral de alerta actuarial
    ax.axhline(0.40, color="#ED7D31", linestyle="--", lw=1.5,
            label="Umbral de alerta (40 %)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.set_title("Siniestralidad Promedio por Ramo (IC 95 %)", fontweight="bold", pad=12)
    ax.set_xlabel("Ramo")
    ax.set_ylabel("Siniestralidad")
    ax.legend()

    # Etiquetas de valor sobre cada barra
    for bar, (_, row) in zip(bars, g.iterrows()):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + row["ci95"] + 0.005,
                f"{row['mean']:.1%}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    guardar(fig, "03_siniestralidad_ramo.png")


# Gráfica 04: Resultado técnico por zona

def g04_resultado_zona(df):
    g      = df.groupby("zona")["resultado_tecnico"].sum().sort_values()
    colors = ["#FC4E51" if v < 0 else "#2E75B6" for v in g.values]  # Rojo negativo, azul positivo

    fig, ax = plt.subplots(figsize=(9, 5))
    bars    = ax.barh(g.index, g.values, color=colors, edgecolor="white")
    ax.axvline(0, color="black", linewidth=0.8)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M"))
    ax.set_title("Resultado Técnico Acumulado por Zona (MXN)", fontweight="bold", pad=12)
    ax.set_xlabel("Resultado Técnico (millones MXN)")

    for bar, val in zip(bars, g.values):
        ax.text(val + (max(g.values) * 0.01),
                bar.get_y() + bar.get_height() / 2,
                f"${val/1e6:.2f}M", va="center", fontsize=9)
    fig.tight_layout()
    guardar(fig, "04_resultado_tecnico_zona.png")


# Gráfica 05: Heatmap de correlaciones

def g05_heatmap_corr(df):
    cols   = ["prima_neta", "suma_asegurada", "num_siniestros",
              "monto_pagado_total", "comision_monto", "resultado_tecnico", "siniestralidad"]
    labels = ["Prima Neta", "Suma Aseg.", "# Siniestros",
              "Monto Pagado", "Comisión", "Res. Técnico", "Siniestralidad"]

    corr = df[cols].corr()
    mask = np.triu(np.ones_like(corr, dtype=bool))  # Ocultar triángulo superior (es espejo)

    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f",
                cmap="RdYlBu_r", center=0, vmin=-1, vmax=1,
                xticklabels=labels, yticklabels=labels,
                linewidths=0.5, ax=ax, annot_kws={"size": 9})
    ax.set_title("Matriz de Correlación — Variables Actuariales", fontweight="bold", pad=12)
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    guardar(fig, "05_heatmap_correlacion.png")


# Gráfica 06: Scatter prima neta vs suma asegurada

def g06_scatter_prima_sa(df):
    fig, ax = plt.subplots(figsize=(9, 6))
    for ramo, grp in df.groupby("ramo"):
        ax.scatter(grp["prima_neta"], grp["suma_asegurada"],
                c=PALETTE.get(ramo, "#999"), label=ramo,
                alpha=0.45, s=18, edgecolors="none")

    # Línea de tendencia lineal global
    x = df["prima_neta"].clip(upper=df["prima_neta"].quantile(0.99))
    y = df["suma_asegurada"].clip(upper=df["suma_asegurada"].quantile(0.99))
    z = np.polyfit(x, y, 1)
    p = np.poly1d(z)
    xs = np.linspace(x.min(), x.max(), 200)
    ax.plot(xs, p(xs), color="black", lw=1.5, linestyle="--", label="Tendencia")

    ax.set_title("Prima Neta vs Suma Asegurada por Ramo", fontweight="bold", pad=12)
    ax.set_xlabel("Prima Neta (MXN)")
    ax.set_ylabel("Suma Asegurada (MXN)")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend(markerscale=1.5, framealpha=0.9)
    fig.tight_layout()
    guardar(fig, "06_scatter_prima_suma_asegurada.png")


# Gráfica 07: Violin de siniestralidad por ramo

def g07_violin_siniestralidad(df):
    # Filtrar solo pólizas con al menos un siniestro
    data = df[df["siniestralidad"] > 0].copy()
    data["siniestralidad_clip"] = data["siniestralidad"].clip(upper=1.5)  # Recorte en 150%

    fig, ax = plt.subplots(figsize=(10, 6))
    order   = data.groupby("ramo")["siniestralidad_clip"].median().sort_values(ascending=False).index

    sns.violinplot(data=data, x="ramo", y="siniestralidad_clip",
                order=order, palette=list(PALETTE.values()),
                inner="quartile", cut=0.5, ax=ax)
    sns.stripplot(data=data, x="ramo", y="siniestralidad_clip",
                order=order, color="black", alpha=0.2, size=2, ax=ax)

    ax.axhline(0.40, color="#ED7D31", linestyle="--", lw=1.5, label="Umbral 40 %")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.set_title("Distribución de Siniestralidad por Ramo\n(pólizas con al menos 1 siniestro)",
                fontweight="bold", pad=12)
    ax.set_xlabel("Ramo")
    ax.set_ylabel("Siniestralidad (recortada en 150 %)")
    ax.legend()
    fig.tight_layout()
    guardar(fig, "07_violin_siniestralidad.png")


# Gráfica 08: Composición de cartera

def g08_composicion_cartera(df):
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))

    # Dona izquierda: participación en prima neta por ramo
    g_ramo = df.groupby("ramo")["prima_neta"].sum().sort_values(ascending=False)
    axes[0].pie(g_ramo.values, labels=g_ramo.index,
                colors=list(PALETTE.values()),
                autopct="%1.1f%%", startangle=90,
                wedgeprops=dict(width=0.55, edgecolor="white"))
    axes[0].set_title("Composición de Cartera\npor Ramo (Prima Neta)", fontweight="bold")

    # Dona derecha: distribución por estado de póliza
    g_est      = df["estado_poliza"].value_counts()
    colors_est = ["#2E75B6", "#70AD47", "#FFC000", "#A5A5A5", "#ED7D31"][:len(g_est)]
    axes[1].pie(g_est.values, labels=g_est.index,
                colors=colors_est,
                autopct="%1.1f%%", startangle=90,
                wedgeprops=dict(width=0.55, edgecolor="white"))
    axes[1].set_title("Composición de Cartera\npor Estado de Póliza", fontweight="bold")

    fig.tight_layout()
    guardar(fig, "08_composicion_cartera.png")


# Gráfica 09: Serie de tiempo — primas por mes

def g09_serie_tiempo(df):
    df["mes_inicio"] = df["fecha_inicio"].dt.to_period("M")
    g = df.groupby("mes_inicio").agg(
        prima_neta=("prima_neta", "sum"),
        polizas   =("id_poliza",  "count")
    ).reset_index()
    g["mes_inicio"] = g["mes_inicio"].dt.to_timestamp()

    fig, ax1 = plt.subplots(figsize=(12, 5))
    color_prima = "#2E75B6"
    color_pol   = "#ED7D31"

    ax1.fill_between(g["mes_inicio"], g["prima_neta"], alpha=0.25, color=color_prima)
    ax1.plot(g["mes_inicio"], g["prima_neta"], color=color_prima, lw=2, label="Prima Neta Total")
    ax1.set_ylabel("Prima Neta (MXN)", color=color_prima)
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M"))
    ax1.tick_params(axis="y", labelcolor=color_prima)

    # Eje Y secundario para número de pólizas emitidas
    ax2 = ax1.twinx()
    ax2.plot(g["mes_inicio"], g["polizas"], color=color_pol, lw=1.5,
            linestyle="--", marker="o", markersize=3, label="Pólizas emitidas")
    ax2.set_ylabel("# Pólizas", color=color_pol)
    ax2.tick_params(axis="y", labelcolor=color_pol)

    ax1.set_title("Emisión de Pólizas por Mes — Fecha de Inicio", fontweight="bold", pad=12)
    ax1.set_xlabel("Mes")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", framealpha=0.9)
    fig.tight_layout()
    guardar(fig, "09_serie_tiempo_primas.png")


# Gráfica 10: Dashboard resumen (panel 2x3)

def g10_dashboard(df):
    fig = plt.figure(figsize=(16, 10))
    fig.suptitle(
        "Dashboard Ejecutivo — Cartera Actuarial  |  Seguros Meridian S.A.  |  Corte Marzo 2024",
        fontsize=13, fontweight="bold", y=0.98
    )

    gs   = fig.add_gridspec(2, 3, hspace=0.40, wspace=0.35)
    axes = [fig.add_subplot(gs[i, j]) for i in range(2) for j in range(3)]

    # Panel A1 — Prima neta por ramo (barras horizontales)
    g_ramo_prima = df.groupby("ramo")["prima_neta"].sum().sort_values()
    colors = [PALETTE.get(r, "#999") for r in g_ramo_prima.index]
    axes[0].barh(g_ramo_prima.index, g_ramo_prima.values, color=colors, edgecolor="white")
    axes[0].xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M"))
    axes[0].set_title("Prima Neta por Ramo", fontweight="bold")
    axes[0].set_xlabel("MXN")

    # Panel A2 — Histograma de siniestralidad
    data_sin = df[df["siniestralidad"] > 0]["siniestralidad"].clip(upper=1.5)
    axes[1].hist(data_sin, bins=30, color="#2E75B6", edgecolor="white", alpha=0.8)
    axes[1].axvline(data_sin.mean(), color="#ED7D31", lw=1.5,
                    label=f"Media: {data_sin.mean():.1%}")
    axes[1].xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    axes[1].set_title("Distribución de Siniestralidad", fontweight="bold")
    axes[1].legend(fontsize=8)

    # Panel A3 — Resultado técnico por zona
    g_zona_rt = df.groupby("zona")["resultado_tecnico"].sum().sort_values()
    colors_z  = ["#FC4E51" if v < 0 else "#70AD47" for v in g_zona_rt.values]
    axes[2].barh(g_zona_rt.index, g_zona_rt.values, color=colors_z, edgecolor="white")
    axes[2].axvline(0, color="black", lw=0.8)
    axes[2].xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M"))
    axes[2].set_title("Resultado Técnico por Zona", fontweight="bold")

    # Panel B1 — Boxplot de siniestralidad por ramo
    order = df.groupby("ramo")["siniestralidad"].median().sort_values(ascending=False).index
    sns.boxplot(data=df[df["siniestralidad"] > 0],
                x="ramo", y="siniestralidad",
                order=order, palette=list(PALETTE.values()),
                flierprops=dict(marker=".", markersize=2, alpha=0.3),
                ax=axes[3])
    axes[3].yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    axes[3].set_title("Siniestralidad por Ramo", fontweight="bold")
    axes[3].set_xlabel("")
    axes[3].set_ylabel("Siniestralidad")
    axes[3].axhline(0.40, color="#ED7D31", lw=1, linestyle="--")

    # Panel B2 — Conteo de pólizas por estado
    g_est = df["estado_poliza"].value_counts()
    axes[4].bar(g_est.index, g_est.values,
                color=["#2E75B6", "#70AD47", "#FFC000", "#A5A5A5", "#ED7D31"][:len(g_est)],
                edgecolor="white")
    axes[4].set_title("Estado de Pólizas", fontweight="bold")
    axes[4].set_ylabel("# Pólizas")
    plt.setp(axes[4].xaxis.get_majorticklabels(), rotation=20, ha="right")

    # Panel B3 — KDE de prima neta por periodicidad de pago
    for periodo in df["periodicidad_pago"].unique():
        sub = df[df["periodicidad_pago"] == periodo]["prima_neta"].clip(
            upper=df["prima_neta"].quantile(0.98))
        sub.plot.kde(ax=axes[5], label=periodo, linewidth=1.5)
    axes[5].set_title("Prima Neta por Periodicidad (KDE)", fontweight="bold")
    axes[5].set_xlabel("Prima Neta (MXN)")
    axes[5].xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    axes[5].legend(fontsize=8)

    guardar(fig, "10_dashboard_ejecutivo.png")


# Main 

if __name__ == "__main__":

    print("=" * 55)
    print("  PASO 4 — Visualización Estadística")
    print("=" * 55)

    # Cargar base consolidada con manejo de error claro
    try:
        df = cargar()
        print(f"  [OK] Archivo cargado: {INPUT_FILE}")
        print(f"  Registros : {len(df)}  |  Ramos: {df['ramo'].nunique()}  |  Zonas: {df['zona'].nunique()}")
    except FileNotFoundError:
        print(f"\n  [!] No se encontró el archivo: {INPUT_FILE}")
        print("      Verifica que el Paso 3 se haya ejecutado primero.")
        raise SystemExit(1)

    print(f"\n  Generando gráficas en: {OUTPUT_DIR}\n")

    # Generar las 10 gráficas en orden
    g01_dist_prima(df)
    g02_boxplot_ramo(df)
    g03_siniestralidad_ramo(df)
    g04_resultado_zona(df)
    g05_heatmap_corr(df)
    g06_scatter_prima_sa(df)
    g07_violin_siniestralidad(df)
    g08_composicion_cartera(df)
    g09_serie_tiempo(df)
    g10_dashboard(df)

    print(f"\n  10 gráficas generadas en: {OUTPUT_DIR}")