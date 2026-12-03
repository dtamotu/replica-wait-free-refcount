"""Genera las tablas LaTeX del paper v1/v2 directamente desde los CSV.

Uso (desde mejoras/paper/):  python generar_tablas_v1v2.py
Escribe tablas_v1v2.tex e imprime las cifras clave que cita el texto.
"""
import csv
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MEJ = AQUI.parent
def primera_que_exista(*rutas):
    """Sirve tanto en el repositorio (mejoras/ junto a replica/) como en la copia local."""
    for r in rutas:
        if r.exists():
            return r
    return rutas[0]


REPLICA_U9 = primera_que_exista(
    MEJ.parent / "replica/resultados/david-ultra9-285/nativo_oficial",
    MEJ.parents[1] / "replica-wait-free-refcount/replica/resultados/david-ultra9-285/nativo_oficial")
REPLICA_I5 = Path(sys.argv[1]) if len(sys.argv) > 1 else primera_que_exista(
    MEJ.parent / "replica/resultados/david-i5-10400/nativo_oficial",
    Path("L:/home/david/replica-wait-free-refcount/replica/resultados/david-i5-10400/nativo_oficial"))

PANELES = [("1", "1"), ("1", "10"), ("1", "50"), ("10", "1"), ("10", "10"), ("1000000", "50")]
NOMBRE_PANEL = {("1", "1"): r"$n=1, u=1\,\%$", ("1", "10"): r"$n=1, u=10\,\%$", ("1", "50"): r"$n=1, u=50\,\%$",
                ("10", "1"): r"$n=10, u=1\,\%$", ("10", "10"): r"$n=10, u=10\,\%$", ("1000000", "50"): r"$n=10^6, u=50\,\%$"}
CORTO = {"Autores": "Autores", "Autores-v1": "v1", "Autores-v2": "v2", "Autores-v1p": "v1p", "Autores-v2p": "v2p",
         "Anderson": "Anderson", "Folly": "Folly", "Libstdc++": "Libstdc++", "Williams": "Williams"}


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r.get("codigo", "0") in ("0", "")]


def num(x, d=2):
    """Número con coma decimal y espacio fino de miles, para babel en español."""
    s = f"{x:,.{d}f}".replace(",", "X").replace(".", "{,}").replace("X", r"\,")
    return s


def resumen(valores):
    return st.median(valores), min(valores), max(valores)


def celda(vals, d=2, negrita=False, rango=True):
    m, lo, hi = resumen(vals)
    txt = num(m, d)
    if negrita:
        txt = r"\textbf{" + txt + "}"
    if rango:
        txt += r"\,{\tiny[" + num(lo, d) + "--" + num(hi, d) + "]}"
    return txt


def agrupar(filas, claves, valor):
    g = defaultdict(list)
    for r in filas:
        g[tuple(r[k] for k in claves)].append(float(r[valor]))
    return g


salida = []
cifras = {}

# ---------------------------------------------------------------- Ultra 9, campaña v1/v2: caudal a 24 hilos
rend = leer(MEJ / "resultados_v1_v2/rendimiento_v1_v2.csv")
g = agrupar(rend, ("impl", "n", "u", "hilos"), "mops")
impls = ["Autores", "Autores-v1", "Autores-v2", "Autores-v1p", "Autores-v2p", "Anderson", "Folly", "Libstdc++"]
lineas = []
for p in PANELES:
    meds = {i: st.median(g[(i, *p, "24")]) for i in impls if g.get((i, *p, "24"))}
    mejor = max(meds, key=meds.get)
    fila = [NOMBRE_PANEL[p]] + [celda(g[(i, *p, "24")], negrita=(i == mejor)) if i in meds else "---" for i in impls]
    lineas.append(" & ".join(fila) + r" \\")
    for i in meds:
        cifras[f"u9 24h {CORTO[i]} {p}"] = meds[i]
salida.append(r"""\newcommand{\TablaRendimientoUltra}{%
\begin{table*}[t]
\centering
\caption{Caudal en el Core Ultra 9 285 a 24 hilos, campaña v1/v2 (Mop/s; mediana y [mín--máx] de 3 rondas de 2\,s). En negrita, la mayor mediana de cada fila. \texttt{v1p} y \texttt{v2p} son \texttt{v1} y \texttt{v2} con \texttt{\_mm\_pause()} en el reintento del \texttt{CAS}.}
\label{tab:u9_rend}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l r r r r r r r r@{}}
\toprule
\textbf{Panel} & \textbf{Autores} & \textbf{v1} & \textbf{v2} & \textbf{v1p} & \textbf{v2p} & \textbf{Anderson} & \textbf{Folly} & \textbf{Libstdc++} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}%
}
\end{table*}}
""")

# ---------------------------------------------------------------- Ultra 9: n=10^6 a 1 y 24 hilos + RSS
gr = agrupar(rend, ("impl", "n", "u", "hilos"), "rss_kb")
impls2 = ["Autores", "Autores-v1", "Autores-v2", "Anderson", "Folly", "Libstdc++"]
f1 = [r"Caudal, 1 hilo (Mop/s)"] + [celda(g[(i, "1000000", "50", "1")]) for i in impls2]
f24 = [r"Caudal, 24 hilos (Mop/s)"] + [celda(g[(i, "1000000", "50", "24")]) for i in impls2]
frss = [r"Pico RSS, 24 hilos (MiB)"] + [num(st.median([v / 1024 for v in gr[(i, "1000000", "50", "24")]]), 0) for i in impls2]
for i in impls2:
    cifras[f"u9 1h n1M {CORTO[i]}"] = st.median(g[(i, "1000000", "50", "1")])
    cifras[f"u9 RSS MiB {CORTO[i]}"] = st.median([v / 1024 for v in gr[(i, "1000000", "50", "24")]])
salida.append(r"""\newcommand{\TablaMillon}{%
\begin{table}[t]
\centering
\caption{Panel $n=10^6, u=50\,\%$ en el Core Ultra 9 285 (campaña v1/v2; mediana y [mín--máx] de 3 rondas).}
\label{tab:u9_n1M}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l r r r r r r@{}}
\toprule
\textbf{Métrica} & \textbf{Autores} & \textbf{v1} & \textbf{v2} & \textbf{Anderson} & \textbf{Folly} & \textbf{Libstdc++} \\
\midrule
""" + " & ".join(f1) + r" \\" + "\n" + " & ".join(f24) + r" \\" + "\n" + " & ".join(frss) + r""" \\
\bottomrule
\end{tabular}%
}
\end{table}}
""")

# ---------------------------------------------------------------- Línea base: réplica frente a campaña v1/v2
rep = [r for r in leer(REPLICA_U9 / "rendimiento.csv") if r["experimento"] == "fig5" and r["hilos"] == "24"]
grep_ = agrupar(rep, ("impl", "n", "u"), "mops")
lineas = []
for i in ["Autores", "Anderson", "Folly", "Libstdc++"]:
    a = grep_[(i, "1000000", "50")]
    b = g[(i, "1000000", "50", "24")]
    dif = 100 * (st.median(b) / st.median(a) - 1)
    lineas.append(" & ".join([i, celda(a) + f" ({len(a)})", celda(b) + f" ({len(b)})", num(dif, 0) + r"\,\%"]) + r" \\")
    cifras[f"rep n1M {i}"] = st.median(a)
for p in PANELES:
    cifras[f"rep Autores {p}"] = st.median(grep_[("Autores", *p)])
v2 = st.median(g[("Autores-v2", "1000000", "50", "24")])
salida.append(r"""\newcommand{\TablaLineaBase}{%
\begin{table}[t]
\centering
\caption{Línea base en $n=10^6, u=50\,\%$ a 24 hilos (Mop/s): réplica nativa oficial frente a la campaña v1/v2, en la misma máquina. Entre paréntesis, el número de rondas.}
\label{tab:linea_base}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l r r r@{}}
\toprule
\textbf{Algoritmo} & \textbf{Réplica} & \textbf{Campaña v1/v2} & \textbf{Dif.} \\
\midrule
""" + "\n".join(lineas) + r"""
\midrule
\texttt{v2} & --- & """ + celda(g[("Autores-v2", "1000000", "50", "24")]) + r""" & --- \\
\bottomrule
\end{tabular}%
}
\end{table}}
""")
cifras["v2/Autores campaña"] = v2 / st.median(g[("Autores", "1000000", "50", "24")])
cifras["v2/Autores réplica"] = v2 / cifras["rep n1M Autores"]
cifras["v2/Anderson réplica"] = v2 / cifras["rep n1M Anderson"]
cifras["v2/Anderson campaña"] = v2 / st.median(g[("Anderson", "1000000", "50", "24")])

# ---------------------------------------------------------------- Ultra 9: latencia (Fig. 6)
lat = leer(MEJ / "resultados_v1_v2/latencia_v1_v2.csv")
gl50 = agrupar(lat, ("impl", "op", "p", "colocacion"), "p50")
gl99 = agrupar(lat, ("impl", "op", "p", "colocacion"), "p9995")
impls3 = ["Autores", "Autores-v1", "Autores-v2", "Anderson", "Folly"]
cortes = [("1", "P-fijo", r"$p=1$ (P)"), ("24", "todos24-P", r"$p=24$ (P)"), ("24", "todos24-E", r"$p=24$ (E)")]
lineas = []
for op in ["load", "store", "store-del"]:
    for p, col, nom in cortes:
        celdas = []
        for i in impls3:
            m50 = st.median(gl50[(i, op, p, col)])
            v99 = gl99[(i, op, p, col)]
            m99 = st.median(v99)
            contaminado = sum(v > 2e6 for v in v99)
            t = num(m50, 0) + " / " + num(m99, 0)
            if contaminado:
                t += r"$^{\dagger" + str(contaminado) + "}$"
            celdas.append(t)
            cifras[f"lat {CORTO[i]} {op} {p} {col}"] = (m50, m99, len(v99), contaminado)
        lineas.append(" & ".join([r"\texttt{" + op + "}", nom] + celdas) + r" \\")
    lineas.append(r"\addlinespace[2pt]")
lineas.pop()
salida.append(r"""\newcommand{\TablaLatencia}{%
\begin{table*}[t]
\centering
\caption{Latencia con afinidad fija en el Core Ultra 9 285, campaña v1/v2 (\texttt{p50 / p99,95} en ns; mediana de 3--5 rondas). $^{\dagger k}$: $k$ rondas con \texttt{p99,95} $> 2$\,ms, del orden de la porción de tiempo del planificador; ese percentil refleja expropiaciones y no el algoritmo.}
\label{tab:lat_u9}
\footnotesize
\begin{tabular}{@{}l l r r r r r@{}}
\toprule
\textbf{Op.} & \textbf{Corte} & \textbf{Autores} & \textbf{v1} & \textbf{v2} & \textbf{Anderson} & \textbf{Folly} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}
\end{table*}}
""")

# ---------------------------------------------------------------- Memoria diferida (bench_basura)
bas = leer(MEJ / "resultados_v1_v2/basura_v1_v2.csv")
gb = agrupar(bas, ("impl", "hilos"), "pico_bloques")
glim = agrupar(bas, ("impl", "hilos"), "limite_bloques")
lineas = []
for h in sorted({r["hilos"] for r in bas}, key=int):
    fila = [h, num(st.median(glim[("Autores", h)]), 0)]
    for i in ["Autores", "Autores-v1", "Autores-v2", "Anderson", "Folly"]:
        v = gb[(i, h)]
        fila.append(num(st.median(v), 0) if max(v) == min(v) or i != "Anderson" else num(min(v), 0) + "--" + num(max(v), 0))
        cifras[f"basura {CORTO[i]} {h}"] = (min(v), max(v))
    lineas.append(" & ".join(fila) + r" \\")
salida.append(r"""\newcommand{\TablaBasura}{%
\begin{table}[t]
\centering
\caption{Memoria retenida en \texttt{bench\_basura} en el Core Ultra 9 285: pico de bloques vivos (mediana de 3 rondas; rango en Anderson). Lím.\ = cota sin reclamación diferida.}
\label{tab:basura}
\footnotesize
\begin{tabular}{@{}c c c c c c c@{}}
\toprule
\textbf{Hilos} & \textbf{Lím.} & \textbf{Autores} & \textbf{v1} & \textbf{v2} & \textbf{Anderson} & \textbf{Folly} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}
\end{table}}
""")

# ---------------------------------------------------------------- i5-10400: caudal a 12 hilos, off y on
def i5(modo, archivo):
    return leer(MEJ / f"resultados_i5_10400_mitigations_{modo}/portatil_12h/{archivo}")


goff = agrupar(i5("off", "rendimiento_portatil.csv"), ("impl", "n", "u", "hilos"), "mops")
gon = agrupar(i5("on", "rendimiento_portatil.csv"), ("impl", "n", "u", "hilos"), "mops")
impls4 = ["Autores", "Autores-v1", "Autores-v2", "Anderson", "Folly", "Libstdc++"]
lineas = []
for p in PANELES:
    fila = [NOMBRE_PANEL[p]]
    for i in impls4:
        a, b = goff.get((i, *p, "12")), gon.get((i, *p, "12"))
        if not a or not b:
            fila.append("---")
            continue
        fila.append(celda(a) + r" / " + num(st.median(b)))
        cifras[f"i5 {CORTO[i]} {p}"] = (resumen(a), resumen(b))
    lineas.append(" & ".join(fila) + r" \\")
salida.append(r"""\newcommand{\TablaIcinco}{%
\begin{table*}[t]
\centering
\caption{Caudal en el Core i5-10400 a 12 hilos (Mop/s). Cada celda: mediana [mín--máx] de 3 rondas con \texttt{mitigations=off} / mediana con \texttt{mitigations=on}, en dos arranques distintos.}
\label{tab:i5_rend}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l r r r r r r@{}}
\toprule
\textbf{Panel} & \textbf{Autores} & \textbf{v1} & \textbf{v2} & \textbf{Anderson} & \textbf{Folly} & \textbf{Libstdc++} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}%
}
\end{table*}}
""")

# ---------------------------------------------------------------- Ataque del §5.1 (1 escritor contra lectores)
adv_u9 = leer(MEJ / "resultados_v4/adversarial_v4.csv")
adv_i5 = i5("off", "adversarial_portatil.csv")
lineas = []
for nombre, filas, corte in [("Ultra 9, escritor en P (23 lect.)", adv_u9, "escritor-P"),
                             ("Ultra 9, escritor en E (23 lect.)", adv_u9, "escritor-E"),
                             ("i5, \\texttt{off} (11 lect.)", adv_i5, None)]:
    primera = True
    for i in ["Autores", "Autores-v2", "Anderson", "Folly"]:
        sel = [r for r in filas if r["impl"] == i and (corte is None or r["corte"] == corte)]
        if not sel:
            continue
        w = st.median(float(r["writer_kops"]) for r in sel)
        p99 = st.median(float(r["p9995_ns"]) for r in sel) / 1000
        rd = st.median(float(r["reader_mops"]) for r in sel)
        ops = st.median(float(r["cas_completados"]) for r in sel)
        cifras[f"adv {nombre} {CORTO[i]}"] = (w, p99, rd, ops, len(sel))
        marca = r"$^{\ddagger}$" if ops < 5000 else ""
        lineas.append(" & ".join([(r"\multirow{4}{*}{\parbox{2.4cm}{" + nombre + "}}") if primera else "",
                                  CORTO[i], num(w, 1), num(p99, 1) + marca, num(rd, 1)]) + r" \\")
        primera = False
    lineas.append(r"\midrule")
lineas.pop()
salida.append(r"""\newcommand{\TablaAtaque}{%
\begin{table}[t]
\centering
\caption{Inanición del escritor del \S 5.1: un hilo hace \texttt{compare\_and\_set} mientras los demás solo hacen \texttt{load} (mediana de 3--5 rondas de 2\,s). Datos del Ultra 9 tomados de la campaña de ataque, que midió \texttt{Autores}, \texttt{v2} y los rivales en el mismo arranque. $^{\ddagger}$: menos de 5\,000 \texttt{CAS} completados; el percentil no tiene resolución.}
\label{tab:ataque}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l l r r r@{}}
\toprule
\textbf{Escenario} & \textbf{Alg.} & \textbf{Escritor (Kops/s)} & \textbf{\texttt{p99,95} ($\mu$s)} & \textbf{Lectores (Mop/s)} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}%
}
\end{table}}
""")

# ---------------------------------------------------------------- i5, réplica nativa: sobresuscripción p=56
if (REPLICA_I5 / "latencia.csv").exists():
    li5 = [r for r in leer(REPLICA_I5 / "latencia.csv") if r["experimento"] == "fig6" and r["p"] == "56"]
    g50 = agrupar(li5, ("impl", "op"), "p50")
    g99 = agrupar(li5, ("impl", "op"), "p9995")
    impls5 = [i for i in ["Autores", "Anderson", "Folly", "Williams", "Libstdc++"] if any(k[0] == i for k in g50)]
    lineas = []
    for op in ["load", "store", "store-del"]:
        fila = [r"\texttt{" + op + "}"]
        for i in impls5:
            if (i, op) in g50:
                m50, m99 = st.median(g50[(i, op)]), st.median(g99[(i, op)])
                fila.append(num(m50, 0) + " / " + num(m99, 0))
                cifras[f"p56 {i} {op}"] = (m50, m99, len(g99[(i, op)]))
            else:
                fila.append("---")
        lineas.append(" & ".join(fila) + r" \\")
    salida.append(r"""\newcommand{\TablaSobresuscripcion}{%
\begin{table}[t]
\centering
\caption{Sobresuscripción en el Core i5-10400 (réplica nativa oficial): 56 hilos sobre 12 hilos de hardware, $\times 4{,}7$ (\texttt{p50 / p99,95} en ns; mediana de las rondas).}
\label{tab:p56}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l """ + "r " * len(impls5) + r"""@{}}
\toprule
\textbf{Op.} & """ + " & ".join(r"\textbf{" + i + "}" for i in impls5) + r""" \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}%
}
\end{table}}
""")
else:
    print("AVISO: no se encontró la réplica nativa del i5; falta \\TablaSobresuscripcion", file=sys.stderr)

# ---------------------------------------------------------------- Prototipo v4 (campaña v4 del Ultra 9, versión con errores)
lineas = []
for corte, nombre in [("escritor-P", "Escritor en P"), ("escritor-E", "Escritor en E")]:
    primera = True
    for i in ["Autores", "Autores-v2", "Autores-v4"]:
        sel = [r for r in adv_u9 if r["impl"] == i and r["corte"] == corte]
        w = st.median(float(r["writer_kops"]) for r in sel)
        p99 = st.median(float(r["p9995_ns"]) for r in sel) / 1000
        rd = st.median(float(r["reader_mops"]) for r in sel)
        cifras[f"proto {corte} {i}"] = (w, p99, rd)
        nom = {"Autores": "Autores", "Autores-v2": "v2", "Autores-v4": "prototipo"}[i]
        lineas.append(" & ".join([(r"\multirow{3}{*}{" + nombre + "}") if primera else "", nom,
                                  num(w, 1), num(p99, 1), num(rd, 1)]) + r" \\")
        primera = False
    lineas.append(r"\midrule")
rend4 = leer(MEJ / "resultados_v4/rendimiento_v4.csv")
g4 = agrupar(rend4, ("impl", "n", "u", "hilos"), "mops")
difs = []
for p in PANELES:
    v2_, v4_ = st.median(g4[("Autores-v2", *p, "24")]), st.median(g4[("Autores-v4", *p, "24")])
    difs.append(100 * (v4_ / v2_ - 1))
    cifras[f"proto stack {p} v4/v2 %"] = difs[-1]
lineas.append(r"\multicolumn{5}{@{}l}{\texttt{bench\_stack}, 24 hilos: prototipo frente a \texttt{v2} entre "
              + num(min(difs), 0) + r"\,\% y " + num(max(difs), 0) + r"\,\% en los 6 paneles} \\")
salida.append(r"""\newcommand{\TablaPrototipo}{%
\begin{table}[t]
\centering
\caption{Datos \textbf{preliminares} del prototipo del camino lento en el Core Ultra 9 285 (campaña de ataque: 1 escritor contra 23 lectores, mediana de 5 rondas). El prototipo tenía errores que el diseño propuesto corrige; estas cifras no evalúan ese diseño.}
\label{tab:prototipo}
\footnotesize
\resizebox{\linewidth}{!}{%
\begin{tabular}{@{}l l r r r@{}}
\toprule
\textbf{Corte} & \textbf{Alg.} & \textbf{Escritor (Kops/s)} & \textbf{\texttt{p99,95} ($\mu$s)} & \textbf{Lectores (Mop/s)} \\
\midrule
""" + "\n".join(lineas) + r"""
\bottomrule
\end{tabular}%
}
\end{table}}
""")

# ---------------------------------------------------------------- Dispersión entre rondas (campaña v1/v2)
rel = []
for k, v in g.items():
    if len(v) >= 2:
        rel.append(100 * (max(v) - min(v)) / st.median(v))
rel.sort()
cifras["dispersión mediana %"] = st.median(rel)
cifras["dispersión p90 %"] = rel[int(0.9 * (len(rel) - 1))]
cifras["dispersión máx %"] = rel[-1]

(AQUI / "tablas_v1v2.tex").write_text("% Generado por generar_tablas_v1v2.py; no editar a mano.\n" + "\n".join(salida), encoding="utf-8")
for k, v in cifras.items():
    print(k, "=", v)
