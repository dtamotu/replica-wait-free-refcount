"""Figuras del paper y la presentación v1/v2, generadas desde los CSV.

Uso (desde mejoras/paper/):  python generar_figuras_v1v2.py
Escribe figuras_v1v2/{linea_base_n1M,i5_v1v2_6paneles}.{pdf,png}.
"""
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
MEJ = AQUI.parent
REPLICA_U9 = next((r for r in (
    MEJ.parent / "replica/resultados/david-ultra9-285/nativo_oficial",  # en el repositorio
    MEJ.parents[1] / "replica-wait-free-refcount/replica/resultados/david-ultra9-285/nativo_oficial",  # copia local
) if r.exists()), MEJ.parent / "replica/resultados/david-ultra9-285/nativo_oficial")
SALIDA = AQUI / "figuras_v1v2"
SALIDA.mkdir(exist_ok=True)

# Paleta categórica validada (orden fijo): azul, naranja, aguamarina, amarillo, magenta.
AZUL, NARANJA, AGUA, AMARILLO, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
TINTA, GRIS, REJILLA = "#1f2329", "#5b6573", "#e3e6ea"

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 10.5, "axes.titleweight": "bold",
    "axes.edgecolor": GRIS, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": GRIS,
    "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": REJILLA, "grid.linewidth": 0.8,
    "axes.axisbelow": True,
})


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r.get("codigo", "0") in ("0", "")]


def agrupar(filas, claves):
    g = defaultdict(list)
    for r in filas:
        g[tuple(r[k] for k in claves)].append(float(r["mops"]))
    return g


def coma(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def barras(ax, xs, series, ancho, colores, etiquetas_valor=True, d=1):
    """Barras con bigotes [mín–máx], separación de 2 px y valor encima."""
    for k, (vals, color) in enumerate(zip(series, colores)):
        meds = [st.median(v) for v in vals]
        lo = [m - min(v) for m, v in zip(meds, vals)]
        hi = [max(v) - m for m, v in zip(meds, vals)]
        pos = [x + (k - (len(series) - 1) / 2) * ancho for x in xs]
        ax.bar(pos, meds, width=ancho * 0.92, color=color, edgecolor="white", linewidth=1.0, zorder=2)
        ax.errorbar(pos, meds, yerr=[lo, hi], fmt="none", ecolor=TINTA, elinewidth=0.9, capsize=2.5, zorder=3)
        if etiquetas_valor:
            for p, m, h in zip(pos, meds, hi):
                ax.text(p, m + h, coma(m, d), ha="center", va="bottom", fontsize=7.5, color=TINTA)


# ------------------------------------------------------------------ 1. Línea base en n=10^6: réplica frente a campaña
camp = agrupar([r for r in leer(MEJ / "resultados_v1_v2/rendimiento_v1_v2.csv") if r["hilos"] == "24"], ("impl", "n", "u"))
rep = agrupar([r for r in leer(REPLICA_U9 / "rendimiento.csv") if r["experimento"] == "fig5" and r["hilos"] == "24"],
              ("impl", "n", "u"))
algs = ["Autores", "Anderson", "Folly", "Libstdc++"]
k = ("1000000", "50")
fig, ax = plt.subplots(figsize=(6.4, 3.3))
barras(ax, range(len(algs)), [[rep[(a, *k)] for a in algs], [camp[(a, *k)] for a in algs]], 0.36, [AZUL, NARANJA])
v2 = st.median(camp[("Autores-v2", *k)])
ax.axhline(v2, color=AGUA, linewidth=2, zorder=1)
ax.text(len(algs) - 0.55, v2 + 0.8, f"v2 (campaña v1/v2): {coma(v2, 2)}", ha="right", va="bottom", fontsize=8.5, color=TINTA)
ax.set_xticks(range(len(algs)), algs)
ax.set_ylabel("Mop/s (24 hilos)")
ax.set_ylim(0, 75)
ax.set_title(r"$n=10^6,\ u=50\,\%$ en el Core Ultra 9 285: la misma prueba en dos campañas", loc="left")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=AZUL, label="Réplica nativa oficial (5 rondas)"),
                   Patch(color=NARANJA, label="Campaña v1/v2 (3 rondas)")],
          loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(SALIDA / f"linea_base_n1M.{ext}", dpi=200, bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------ 2. i5-10400: seis paneles, solo v1/v2
off = agrupar([r for r in leer(MEJ / "resultados_i5_10400_mitigations_off/portatil_12h/rendimiento_portatil.csv")
               if r["hilos"] == "12"], ("impl", "n", "u"))
impls = ["Autores", "Autores-v1", "Autores-v2", "Anderson", "Folly"]
nombres = ["Autores", "v1", "v2", "Anderson", "Folly"]
colores = [AZUL, NARANJA, AGUA, AMARILLO, MAGENTA]
paneles = [("1", "1"), ("1", "10"), ("1", "50"), ("10", "1"), ("10", "10"), ("1000000", "50")]
titulos = [r"$n=1,\ u=1\,\%$", r"$n=1,\ u=10\,\%$", r"$n=1,\ u=50\,\%$",
           r"$n=10,\ u=1\,\%$", r"$n=10,\ u=10\,\%$", r"$n=10^6,\ u=50\,\%$"]
fig, ejes = plt.subplots(2, 3, figsize=(9.6, 5.0))
for ax, p, t in zip(ejes.flat, paneles, titulos):
    vals = [off[(i, *p)] for i in impls]
    meds = [st.median(v) for v in vals]
    d = 2 if max(meds) < 10 else 1
    for x, (v, c) in enumerate(zip(vals, colores)):
        m = st.median(v)
        ax.bar(x, m, width=0.78, color=c, edgecolor="white", linewidth=1.0, zorder=2)
        ax.errorbar(x, m, yerr=[[m - min(v)], [max(v) - m]], fmt="none", ecolor=TINTA, elinewidth=0.9, capsize=2.5, zorder=3)
        ax.text(x, max(v), coma(m, d), ha="center", va="bottom", fontsize=7.5, color=TINTA)
    ax.set_xticks(range(len(nombres)), nombres, fontsize=8)
    ax.set_title(t)
    ax.set_ylim(0, max(max(v) for v in vals) * 1.18)
for ax in ejes[:, 0]:
    ax.set_ylabel("Mop/s (12 hilos)")
fig.suptitle("Core i5-10400, mitigations=off: mediana y [mín–máx] de 3 rondas", x=0.01, ha="left",
             fontsize=10.5, fontweight="bold")
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(SALIDA / f"i5_v1v2_6paneles.{ext}", dpi=200, bbox_inches="tight")
plt.close(fig)
print("figuras en", SALIDA)
