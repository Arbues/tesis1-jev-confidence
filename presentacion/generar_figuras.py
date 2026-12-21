#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Figuras de diapositiva (Beamer 16:9) para la charla de la Tesis 1.

Genera SEIS figuras propias para proyector en `presentacion/figuras/`, derivadas de los
artefactos ya medidos en el repo. Reutiliza los loaders y calculos de `src/figuras_paper.py`
(no toca `paper/figures/` ni ningun archivo existente).

Estilo de diapositiva v2 (legibilidad desde el fondo del aula):
  · figsize (8.6, 3.6) pulgadas -> ratio 2.39:1, dpi 256 (~2201 x 921 px).
  · fuente Lato en todos los textos (se registra desde /usr/share/fonts/truetype/lato).
  · escalas: F_LABEL=17, F_TICK=15, F_LEGEND=14, F_NOTE=13.5; colocada a 15.0 cm de
    ancho, un rotulo de 15 pt rinde 10.3 pt efectivos (factor 15/2.54/8.6 = 0.687).
  · paleta semantica: navy #15324B (dato neutral), teal #0F766E (con mapa / equivalencia
    buena), rojo #c62828 (porte directo / peor caso), naranja #d97706 (destacado /
    extension declarada / caso extremo), gris #5C6B78 (control); morado/dorado solo como
    categoricos de definiciones con leyenda.
  · sin titulo interno; margenes explicitos con `subplots_adjust`; SIN `bbox_inches='tight'`.
  · verificacion automatica con PIL y el renderer de matplotlib: tamano, borde blanco,
    margen blanco, textos dentro del lienzo, sin colisiones y `pt_efectivo` minimo.

Datos exactos que dibuja cada figura (todos calculados en esta corrida desde results/):

  fig_brecha.png
    Distribucion de la brecha max(conf_pmax, conf_jev, conf_ent, conf_margin) -
    min(...) por decision sobre los 65.185 registros de results/crudos/*.jsonl.
    En el resumen: mediana 0.288 (0.28809), p90 0.434 (0.43441), max 0.848 (0.84806),
    2.167 filas con brecha 0 (salidas saturadas), de 5.607 en el primer bin.

  fig_directo_mapa.png
    |Delta| medio directo vs con mapa (nivel raw, q=0.8, celdas con mapa) en los 4
    subconjuntos de RESUMEN_MATRIZ.md seccion 3:
      todas con mapa        348 celdas: 0.2528 vs 0.0123  (20.5x)
      sin empates dominantes 312 celdas: 0.2337 vs 0.0021  (109.2x)
      solo entrenados        276 celdas: 0.2289 vs 0.0020  (112.8x)
      solo n >= 3            168 celdas: 0.2015 vs 0.0021   (95.8x)

  fig_por_par.png
    |Delta| mediana (barras) por par A -> B en las 348 celdas raw con mapa
    (12 pares), ordenados por mediana. Destaca margin <-> jev con mediana 0.0023
    (identidad a n=2: C_jev = C_margin = 2*pmax - 1) y pmax -> ent con mediana 0.7667.

  fig_ece.png
    Panel izquierdo: ECE (binning exacto de Laya, ece_laya) de las 4 definiciones en los
    23 grupos (modelo x dataset) de results/crudos/*.jsonl: cajas con mediana e IQR +
    puntos por grupo; trayectoria naranja del caso extremo.
    Panel derecho: grupo `laya/typed-decisions x typed-decisions` con 4 barras:
    pmax 0.216, jev 0.426, margin 0.511, ent 0.577 (spread 0.361).

  fig_cardinalidad.png
    Panel izquierdo: |Delta| mediana e IQR por cardinalidad n (celdas raw con mapa):
      n=2: 180 celdas, mediana 0.2141; n=3: 30, 0.1775; n=4: 30, 0.4085;
      n=5: 60, 0.2000; n=77: 30, 0.0058; n=151: 18, 0.0127.
    Panel derecho: % de celdas con |Delta| < 0.01 por n:
      2: 14 %, 3: 0 %, 4: 0 %, 5: 0 %, 77: 63 %, 151: 44 %.

  fig_accuracy.png
    Accuracy en banking77 (n=77) de las 5 configuraciones (metas de results/crudos/):
      Qwen 3.5 (control) 0.0156, Laya multilingual 0.3560, Laya base 0.3765,
      Laya typed-decisions 0.3781, Kev-0.8B 0.8134. Linea de azar 1/77 = 0.0130.

Uso:
    python3 presentacion/generar_figuras.py
"""
from __future__ import annotations

import json
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SRC = os.path.join(RAIZ, "src")
sys.path.insert(0, SRC)

import figuras_paper as fp  # noqa: E402  (loaders y calculos del paper)

OUT = os.path.join(AQUI, "figuras")
CRUDOS = os.path.join(RAIZ, "results", "crudos")
MATRIZ = os.path.join(RAIZ, "results", "matrix", "matriz_transferencia.csv")

# --- Estilo de diapositiva v2 ----------------------------------------------
FIG_W, FIG_H = 8.6, 3.6           # ratio 2.39:1
DPI = 256                          # ~2201 x 921 px
ANCHO_COLOCADO_CM = 15.0           # ancho en la diapositiva (para pt efectivo)
F_LABEL = 17
F_TICK = 15
F_LEGEND = 14
F_NOTE = 13.5

# Paleta semantica
NAVY = "#15324B"      # dato neutral / principal
TEAL = "#0F766E"      # con mapa / equivalencia buena
ROJO = "#c62828"      # porte directo / peor caso
NARANJA = "#d97706"   # destacado / extension declarada / caso extremo
GRIS = "#5C6B78"      # control
MORADO = "#6a3d9a"    # categorico de definiciones (con leyenda)
DORADO = "#8a6d1a"    # categorico de definiciones (con leyenda)

# Registro de Lato (Regular/Bold/Italic/BoldItalic) desde el sistema
for _f in ("Lato-Regular.ttf", "Lato-Bold.ttf", "Lato-Italic.ttf", "Lato-BoldItalic.ttf"):
    _p = os.path.join("/usr/share/fonts/truetype/lato", _f)
    if os.path.exists(_p):
        font_manager.fontManager.addfont(_p)

plt.rcParams.update({
    "figure.dpi": DPI,
    "savefig.dpi": DPI,
    "font.family": "Lato",
    "font.size": F_TICK,
    "axes.labelsize": F_LABEL,
    "axes.labelpad": 6,
    "xtick.labelsize": F_TICK,
    "ytick.labelsize": F_TICK,
    "legend.fontsize": F_LEGEND,
    "legend.frameon": False,
    "axes.grid": True,
    "grid.alpha": 0.22,
    "grid.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 1.2,
    "xtick.major.width": 1.2,
    "ytick.major.width": 1.2,
    "xtick.major.size": 5,
    "ytick.major.size": 5,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
    "axes.unicode_minus": True,
})


def pt_efectivo(pt, ancho_cm=ANCHO_COLOCADO_CM):
    """Tamano efectivo en la diapositiva si la figura se coloca a `ancho_cm`."""
    return pt * (ancho_cm / 2.54) / FIG_W


# --- Verificacion: margen blanco, textos dentro / sin solape, pt efectivo ---

def _bbox_overlap(a, b):
    dx = min(a.x1, b.x1) - max(a.x0, b.x0)
    dy = min(a.y1, b.y1) - max(a.y0, b.y0)
    return dx * dy if (dx > 0 and dy > 0) else 0.0


def verificar(fig, ruta_png, nombre):
    """Verifica (1) tamano PNG, (2) borde blanco, (3) textos dentro y sin solape,
    (4) ningun texto esencial por debajo de 9 pt efectivos a 15.0 cm de ancho."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    W = int(fig.get_figwidth() * fig.dpi)
    H = int(fig.get_figheight() * fig.dpi)
    problemas = []

    # 1) tamano exacto
    with Image.open(ruta_png) as im:
        if im.size != (W, H):
            problemas.append(f"tamano {im.size} != {(W, H)}")
        rgb = im.convert("RGB")
        px = rgb.load()

    # 2) borde blanco (2 px en los cuatro lados)
    min_borde = 255
    for x in range(W):
        for y in (0, 1, H - 2, H - 1):
            min_borde = min(min_borde, min(px[x, y]))
    for y in range(H):
        for x in (0, 1, W - 2, W - 1):
            min_borde = min(min_borde, min(px[x, y]))
    if min_borde < 250:
        problemas.append(f"borde no blanco (min={min_borde})")

    # caja de contenido no blanco -> margen en px
    inner = rgb.crop((2, 2, W - 2, H - 2))
    gris = inner.convert("L")
    mascara = gris.point(lambda v: 255 if v < 245 else 0)
    bb = mascara.getbbox()
    if bb is None:
        problemas.append("imagen en blanco")
        margenes = (0, 0, 0, 0)
    else:
        x0, y0, x1, y1 = bb
        margenes = (x0 + 2, y0 + 2, W - (x1 + 2), H - (y1 + 2))
        if min(margenes) < 2:
            problemas.append(f"margen insuficiente {margenes}")

    # 3) textos visibles dentro del lienzo y sin solapes
    ignorar = set()
    for ax in fig.axes:
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            for tick in list(axis.get_major_ticks()) + list(axis.get_minor_ticks()):
                try:
                    loc = tick.get_loc()
                except Exception:
                    continue
                if not (min(lim) <= loc <= max(lim)):
                    for lab in (tick.label1, tick.label2):
                        ignorar.add(id(lab))
    textos = []
    min_ef = None
    min_txt = ""
    for t in fig.findobj(Text):
        if not t.get_visible() or id(t) in ignorar:
            continue
        s = (t.get_text() or "").strip()
        if not s:
            continue
        try:
            if isinstance(t, Annotation):
                bb_t = Text.get_window_extent(t, renderer)
            else:
                bb_t = t.get_window_extent(renderer)
        except Exception:
            continue
        if bb_t.width <= 0 or bb_t.height <= 0:
            continue
        textos.append((s, bb_t))
        ef = pt_efectivo(t.get_fontsize())
        if min_ef is None or ef < min_ef:
            min_ef, min_txt = ef, s
        if ef < 9.0:
            problemas.append(f"texto < 9 pt efectivos: {s!r} ({ef:.1f} pt)")
        if (bb_t.x0 < -1 or bb_t.y0 < -1 or bb_t.x1 > W + 1 or bb_t.y1 > H + 1):
            problemas.append(f"texto fuera del lienzo: {s!r} "
                             f"({bb_t.x0:.0f},{bb_t.y0:.0f},{bb_t.x1:.0f},{bb_t.y1:.0f})")
    for i in range(len(textos)):
        for j in range(i + 1, len(textos)):
            solape = _bbox_overlap(textos[i][1], textos[j][1])
            if solape > 6.0:
                bi, bj = textos[i][1], textos[j][1]
                problemas.append(
                    f"solape: {textos[i][0]!r} ({bi.x0:.0f},{bi.y0:.0f},{bi.x1:.0f},{bi.y1:.0f}) "
                    f"<-> {textos[j][0]!r} ({bj.x0:.0f},{bj.y0:.0f},{bj.x1:.0f},{bj.y1:.0f}) "
                    f"({solape:.0f} px^2)")

    if problemas:
        print(f"[VERIFICAR] {nombre}: {len(problemas)} problema(s)")
        for p in problemas:
            print("   -", p)
    else:
        print(f"[VERIFICAR] {nombre}: OK  {W}x{H}px (~2202x922), "
              f"margenes L/T/R/B = {margenes} px, "
              f"pt_efectivo_min = {min_ef:.1f} ({min_txt!r})")
    return problemas


def guardar(fig, nombre):
    ruta = os.path.join(OUT, nombre)
    fig.savefig(ruta)  # sin bbox_inches='tight'
    problemas = verificar(fig, ruta, nombre)
    plt.close(fig)
    return ruta, problemas


# --- Fig 1: brecha ---------------------------------------------------------

def fig_brecha(brechas):
    med = statistics.median(brechas)
    p90 = sorted(brechas)[int(0.9 * len(brechas))]
    mx = max(brechas)
    ceros = sum(1 for v in brechas if v == 0)
    primer_bin = sum(1 for v in brechas if 0.0 <= v < 1.0 / 60.0)

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    ax.hist(brechas, bins=60, range=(0, 1), color=NAVY, alpha=0.92,
            edgecolor="white", linewidth=0.45, zorder=2)
    tope = ax.get_ylim()[1]
    ax.axvline(med, color=ROJO, lw=2.0, ls="--", zorder=3)
    ax.axvline(p90, color=NARANJA, lw=2.0, ls="--", zorder=3)
    ax.axvline(mx, color=GRIS, lw=1.6, ls=":", zorder=3)
    ax.plot([mx], [0], marker="v", color=GRIS, ms=9, clip_on=False, zorder=4)

    ceros_txt = f"{ceros:,}".replace(",", ".")
    bin_txt = f"{primer_bin:,}".replace(",", ".")
    ax.annotate(
        f"{ceros_txt} filas con brecha = 0\n"
        "(saturadas, 4 definiciones = 1)\n"
        f"de {bin_txt} en el primer bin",
        xy=(0.008, primer_bin * 1.01), xytext=(0.60, tope * 0.96),
        ha="left", va="top", fontsize=F_NOTE, color="0.15",
        bbox=dict(facecolor="white", edgecolor="none", pad=2.5, alpha=0.95),
        arrowprops=dict(arrowstyle="->", lw=1.4, color=GRIS, shrinkA=2, shrinkB=3),
        zorder=5)
    ax.text(med + 0.012, tope * 0.985, f"mediana {med:.3f}", color=ROJO,
            fontsize=F_NOTE, ha="left", va="top", zorder=5)
    ax.text(p90 + 0.012, tope * 0.74, f"p90 {p90:.3f}", color=NARANJA,
            fontsize=F_NOTE, ha="left", va="top", zorder=5)
    ax.text(mx - 0.012, tope * 0.58, f"máx {mx:.3f}\n(1 decisión)", color=GRIS,
            fontsize=F_NOTE, ha="right", va="top", zorder=5)

    ax.set_xlim(-0.02, 0.90)
    ax.set_ylim(0, tope * 1.06)
    ax.set_yticks(np.arange(0, 6001, 1000))
    ax.set_xlabel("Brecha máx − mín por decisión")
    ax.set_ylabel("N.º de decisiones")
    ax.set_xticks(np.linspace(0, 0.8, 5))
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(left=0.115, right=0.985, top=0.965, bottom=0.205)
    ruta, probs = guardar(fig, "fig_brecha.png")
    return ruta, probs, {"n": len(brechas), "mediana": round(med, 4),
                         "p90": round(p90, 4), "max": round(mx, 4),
                         "filas_saturadas": ceros, "primer_bin": primer_bin}


# --- Fig 2: directo vs mapa ------------------------------------------------

def fig_directo_mapa(filas):
    con = [r for r in filas
           if r["nivel"] == "raw" and r["delta_mapa"] not in ("", None)]
    subs = [
        ("Todas", con),
        ("Sin empates", fp._sin_empates(con)),
        ("Entrenados", [r for r in con
                        if not str(r["modelo"]).startswith("Qwen")]),
        ("n ≥ 3", [r for r in con if str(r["n"]) != "2"]),
    ]
    etq, d_dir, d_map, fac, ns = [], [], [], [], []
    for nombre, sub in subs:
        d = sum(abs(fp._num(r["delta"])) for r in sub) / len(sub)
        m = sum(abs(fp._num(r["delta_mapa"])) for r in sub) / len(sub)
        etq.append(f"{nombre} ({len(sub)})")
        d_dir.append(d)
        d_map.append(m)
        fac.append(d / max(1e-9, m))
        ns.append(len(sub))

    x = np.arange(len(etq))
    w = 0.34
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    ax.bar(x - w / 2, d_dir, w, label="porte directo",
           color=ROJO, alpha=0.92, zorder=3)
    ax.bar(x + w / 2, d_map, w, label="porte con mapa",
           color=TEAL, alpha=0.95, zorder=3)
    for i in range(len(etq)):
        ax.text(x[i] - w / 2, d_dir[i] + 0.006, f"{d_dir[i]:.4f}",
                ha="center", va="bottom", fontsize=F_LEGEND, color=ROJO, zorder=4)
        ax.text(x[i] + w / 2, d_map[i] + 0.006, f"{d_map[i]:.4f}",
                ha="center", va="bottom", fontsize=F_LEGEND, color=TEAL, zorder=4)
        ax.text(x[i], 0.305, f"{fac[i]:.1f}×", ha="center", va="bottom",
                fontsize=F_LABEL, fontweight="bold", color=NAVY, zorder=4)
    ax.set_xticks(x, etq)
    ax.set_ylabel("Error medio |Δ|")
    ax.set_xlabel("celdas con mapa, nivel raw, q = 0.80, 0.50 y 0.95\n"
                  "× = |Δ| directo / |Δ| con mapa", fontsize=F_NOTE, labelpad=4)
    ax.set_ylim(0, 0.37)
    ax.set_yticks(np.arange(0, 0.31, 0.1))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
              handlelength=1.4, columnspacing=1.8, borderaxespad=0.15)
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(left=0.115, right=0.985, top=0.855, bottom=0.275)
    ruta, probs = guardar(fig, "fig_directo_mapa.png")
    return ruta, probs, {"celdas": [len(con), ns[1], ns[2], ns[3]],
                         "directo": [round(v, 4) for v in d_dir],
                         "mapa": [round(v, 4) for v in d_map],
                         "factor": [round(f, 1) for f in fac]}


# --- Fig 3: por par --------------------------------------------------------

def fig_por_par(filas):
    con = [r for r in filas
           if r["nivel"] == "raw" and r["delta_mapa"] not in ("", None)]
    pares = {}
    for r in con:
        pares.setdefault((r["A"], r["B"]), []).append(abs(fp._num(r["delta"])))
    orden = sorted(pares.items(), key=lambda kv: statistics.median(kv[1]))
    etq = [f"{a} → {b}  ({len(v)})" for (a, b), v in orden]
    med = [statistics.median(v) for _, v in orden]
    colores = []
    for (a, b), m in zip([k for k, _ in orden], med):
        if (a, b) in (("margin", "jev"), ("jev", "margin")):
            colores.append(TEAL)
        elif (a, b) == ("pmax", "ent"):
            colores.append(ROJO)
        else:
            colores.append(NAVY)
    yy = np.arange(len(etq))
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    ax.barh(yy, med, color=colores, alpha=0.95, height=0.68, zorder=3)
    for y, m, c in zip(yy, med, colores):
        resaltado = c in (TEAL, ROJO)
        ax.text(m + 0.012, y, f"{m:.4f}", va="center", ha="left",
                fontsize=F_NOTE, color=c if resaltado else "0.12",
                fontweight="bold" if resaltado else "normal", zorder=4)
    ax.set_yticks(yy, etq)
    ax.tick_params(axis="y", labelsize=F_TICK)
    ax.invert_yaxis()
    ax.set_xlabel("Error del porte directo (mediana por par)")
    ax.set_xlim(0, 0.90)
    ax.set_xticks(np.arange(0, 0.81, 0.2))
    ax.set_ylim(len(etq) - 0.45, -0.55)
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.255, right=0.985, top=0.970, bottom=0.200)
    ruta, probs = guardar(fig, "fig_por_par.png")
    return ruta, probs, {f"{a}->{b}": round(statistics.median(v), 4)
                         for (a, b), v in orden}


# --- Fig 4: ECE ------------------------------------------------------------

def fig_ece(ece):
    defs = fp.DEFS
    nombres = {"pmax": "Prob. máxima", "jev": "Jev", "ent": "Entropía",
               "margin": "Margen"}
    xs = np.arange(len(defs))
    datos = [[ece[k][d] for k in ece] for d in defs]
    resaltado = ("convaiinnovations/laya/typed-decisions", "typed-decisions")
    vals_hl = [ece[resaltado][d] for d in defs]

    fig = plt.figure(figsize=(FIG_W, FIG_H))
    ax1 = fig.add_axes([0.105, 0.205, 0.385, 0.745])
    ax2 = fig.add_axes([0.665, 0.205, 0.315, 0.590])

    # Panel izquierdo: cajas (mediana e IQR) + puntos por grupo
    ax1.boxplot(datos, positions=xs, widths=0.50, patch_artist=True,
                showfliers=False,
                medianprops=dict(color=NAVY, lw=2.4),
                boxprops=dict(facecolor="#dce6ef", edgecolor=NAVY, lw=1.3),
                whiskerprops=dict(color=GRIS, lw=1.3),
                capprops=dict(color=GRIS, lw=1.3))
    rng = np.random.default_rng(20261008)
    for i, vals in enumerate(datos):
        jit = rng.uniform(-0.12, 0.12, size=len(vals))
        ax1.scatter(np.full(len(vals), xs[i]) + jit, vals, s=24, color=NAVY,
                    alpha=0.45, linewidths=0, zorder=4)
    ax1.plot(xs, vals_hl, "-o", color=NARANJA, lw=2.0, ms=8, zorder=6,
             markeredgecolor="white", markeredgewidth=1.0)
    ax1.text(3.10, 0.565, "caso extremo", color=NARANJA, fontsize=F_NOTE,
             ha="left", va="center", zorder=7)

    ax1.set_xticks(xs, [nombres[d] for d in defs])
    ax1.set_xlim(-0.5, 3.5)
    ax1.set_ylim(0, 0.65)
    ax1.set_yticks(np.arange(0, 0.61, 0.1))
    ax1.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6"])
    ax1.set_ylabel("ECE (menor es mejor)")
    ax1.set_xlabel("Definición")
    ax1.tick_params(axis="x", pad=8)
    ax1.grid(axis="x", visible=False)

    # Panel derecho: grupo destacado, 4 barras
    orden = sorted([(nombres[d], ece[resaltado][d], d) for d in defs],
                   key=lambda t: t[1])
    yy = np.arange(len(orden))
    colores = [NARANJA if d == "ent" else NAVY for _, _, d in orden]
    ax2.barh(yy, [v for _, v, _ in orden], height=0.60, color=colores,
             alpha=0.95, zorder=3)
    for i, (_, v, _) in enumerate(orden):
        ax2.text(v + 0.012, i, f"{v:.3f}", va="center", ha="left",
                 fontsize=F_TICK, color=colores[i], zorder=4)
    ax2.set_yticks(yy, [n for n, _, _ in orden])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 0.78)
    ax2.set_xticks(np.arange(0, 0.61, 0.2))
    ax2.set_xlabel("ECE", fontsize=F_LABEL)
    ax2.grid(axis="y", visible=False)

    spread = max(vals_hl) - min(vals_hl)
    fig.text(0.665, 0.975, "laya/typed-decisions ×\ntyped-decisions",
             fontsize=F_NOTE, color="0.15", ha="left", va="top",
             linespacing=1.15)
    fig.text(0.665, 0.855, f"caso extremo · spread {spread:.3f}",
             fontsize=F_NOTE, color=NARANJA, ha="left", va="top")

    ruta, probs = guardar(fig, "fig_ece.png")
    return ruta, probs, {
        "grupos": len(ece),
        "resaltado": {"grupo": "laya/typed-decisions x typed-decisions",
                      **{d: round(ece[resaltado][d], 3) for d in defs}},
        "spread": round(spread, 3),
        "max": round(max(ece[g][d] for g in ece for d in defs), 4),
    }


# --- Fig 5: cardinalidad ---------------------------------------------------

def fig_cardinalidad(filas):
    con = [r for r in filas
           if r["nivel"] == "raw" and r["delta_mapa"] not in ("", None)]
    ns = sorted({int(r["n"]) for r in con})
    med, iqr_lo, iqr_hi, cel, pct = [], [], [], [], []
    for n in ns:
        v = sorted(abs(fp._num(r["delta"])) for r in con if int(r["n"]) == n)
        m = statistics.median(v)
        cel.append(len(v))
        med.append(m)
        iqr_lo.append(max(0.0, m - v[int(0.25 * len(v))]))
        iqr_hi.append(max(0.0, v[int(0.75 * len(v))] - m))
        pct.append(100.0 * sum(1 for x in v if x < 0.01) / len(v))

    fig = plt.figure(figsize=(FIG_W, FIG_H))
    ax1 = fig.add_axes([0.125, 0.205, 0.380, 0.745])
    ax2 = fig.add_axes([0.575, 0.205, 0.385, 0.745])

    # Panel A: mediana e IQR por cardinalidad (x categorico uniforme, y log)
    xx = np.arange(len(ns))
    ax1.errorbar(xx, med, yerr=[iqr_lo, iqr_hi], fmt="o-", ms=9, lw=2.0,
                 capsize=5, color=NAVY, ecolor=GRIS, elinewidth=1.8,
                 label="mediana e IQR", zorder=3)
    offsets = {0: (0, 15), 1: (0, -25), 2: (0, 15),
               3: (0, -25), 4: (0, -22), 5: (0, 15)}
    for i, m in enumerate(med):
        dx, dy = offsets[i]
        ax1.annotate(f"{m:.4f}", (xx[i], m), textcoords="offset points",
                     xytext=(dx, dy), ha="center", fontsize=F_NOTE, color="0.15",
                     bbox=dict(facecolor="white", edgecolor="none", pad=2.0),
                     zorder=5)
    ax1.set_yscale("log")
    ax1.set_xticks(xx, [str(n) for n in ns])
    ax1.set_yticks([1e-3, 1e-2, 1e-1, 1.0])
    ax1.set_yticklabels(["0.001", "0.01", "0.1", "1"])
    ax1.set_xlim(-0.5, len(ns) - 0.5)
    ax1.set_ylim(1e-3, 1.6)
    ax1.set_xlabel("Cardinalidad n")
    ax1.set_ylabel("|Δ| (escala log)")
    ax1.legend(loc="lower left", handlelength=1.4, borderaxespad=0.3)
    ax1.grid(axis="x", visible=False)

    # Panel B: % de celdas con |Delta| < 0.01 (barras horizontales)
    colores = [NARANJA if n == 2 else TEAL for n in ns]
    ax2.barh(xx, pct, color=colores, alpha=0.95, height=0.62, zorder=3)
    for i, p in enumerate(pct):
        ax2.text(p + 2.0, i, f"{p:.0f} %", va="center", ha="left",
                 fontsize=F_LEGEND, color=colores[i],
                 fontweight="bold" if ns[i] == 2 else "normal", zorder=4)
    ax2.set_yticks(xx, [str(n) for n in ns])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 100)
    ax2.set_xticks(np.arange(0, 101, 20))
    ax2.set_xlabel("% celdas con |Δ| < 0.01")
    ax2.grid(axis="y", visible=False)
    manejos = [Patch(facecolor=NARANJA, label="n = 2"),
               Patch(facecolor=TEAL, label="n ≥ 3")]
    ax2.legend(handles=manejos, loc="upper right", handlelength=1.2,
               borderaxespad=0.3)

    ruta, probs = guardar(fig, "fig_cardinalidad.png")
    return ruta, probs, {
        str(n): {"celdas": c, "mediana": round(m, 4), "pct_lt_001": round(p, 1)}
        for n, m, c, p in zip(ns, med, cel, pct)
    }


# --- Fig 6: accuracy -------------------------------------------------------

def fig_accuracy(metas):
    clave = [("Qwen/Qwen3.5-0.8B-Base", "Qwen 3.5 (control)"),
             ("convaiinnovations/laya/multilingual", "Laya multilingual"),
             ("convaiinnovations/laya", "Laya base"),
             ("convaiinnovations/laya/typed-decisions", "Laya typed-decisions"),
             ("jaredpalmer/kev-0.8b", "Kev-0.8B")]
    datos = [(etq, metas[(m, "banking77")]["accuracy"]) for m, etq in clave
             if (m, "banking77") in metas]
    yy = np.arange(len(datos))
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    colores = [GRIS if e.startswith("Qwen") else
               (TEAL if e.startswith("Kev") else NAVY) for e, _ in datos]
    ax.barh(yy, [v for _, v in datos], color=colores, alpha=0.95, height=0.62,
            zorder=3)
    for i, (_, v) in enumerate(datos):
        ax.text(v + 0.012, i, f"{v:.4f}", va="center", ha="left",
                fontsize=F_TICK, color="0.12", zorder=4)
    azar = 1.0 / 77
    ax.axvline(azar, color=ROJO, lw=1.8, ls=":", zorder=5)
    ax.text(0.030, -0.82, f"azar 1/77 = {azar:.3f}", color=ROJO,
            fontsize=F_NOTE, va="center", ha="left", zorder=4)
    ax.set_yticks(yy, [e for e, _ in datos])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.0)
    ax.set_ylim(len(datos) - 0.40, -1.10)
    ax.set_xticks(np.arange(0, 1.01, 0.2))
    ax.set_xlabel("Accuracy en banking77 (n = 77)")
    ax.grid(axis="y", visible=False)
    manejos = [Patch(facecolor=GRIS, label="Qwen 3.5 (control)"),
               Patch(facecolor=NAVY, label="Laya"),
               Patch(facecolor=TEAL, label="Kev-0.8B")]
    ax.legend(handles=manejos, loc="upper right", handlelength=1.3,
              borderaxespad=0.25)
    fig.subplots_adjust(left=0.255, right=0.970, top=0.965, bottom=0.205)
    ruta, probs = guardar(fig, "fig_accuracy.png")
    return ruta, probs, {
        "accuracy": {e.replace("\n", " "): round(v, 4) for e, v in datos},
        "azar_1_77": round(azar, 4),
        "factor_kev_vs_laya_base": round(datos[-1][1] /
                                         dict(datos)["Laya base"], 2),
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    print("[figuras] leyendo crudos (una pasada) y matriz...")
    brechas, ece, metas = fp.recorrer_crudos(CRUDOS)
    filas = fp.leer_csv(MATRIZ)

    print("[figuras] pt efectivo a 15.0 cm de ancho "
          f"(factor {pt_efectivo(1):.3f}): "
          f"label {F_LABEL}->{pt_efectivo(F_LABEL):.1f}, "
          f"tick {F_TICK}->{pt_efectivo(F_TICK):.1f}, "
          f"legend {F_LEGEND}->{pt_efectivo(F_LEGEND):.1f}, "
          f"nota {F_NOTE}->{pt_efectivo(F_NOTE):.1f}")

    resultados = {}
    problemas_todos = []
    for nombre, fn in [
        ("fig_brecha", lambda: fig_brecha(brechas)),
        ("fig_directo_mapa", lambda: fig_directo_mapa(filas)),
        ("fig_por_par", lambda: fig_por_par(filas)),
        ("fig_ece", lambda: fig_ece(ece)),
        ("fig_cardinalidad", lambda: fig_cardinalidad(filas)),
        ("fig_accuracy", lambda: fig_accuracy(metas)),
    ]:
        ruta, probs, res = fn()
        resultados[nombre] = {"archivo": os.path.basename(ruta), **res}
        problemas_todos.extend(probs)

    print("\n[figuras] resumen de cifras calculadas:")
    print(json.dumps(resultados, ensure_ascii=False, indent=2))

    print("\n[figuras] tamanos PNG:")
    for nombre in ["fig_brecha.png", "fig_directo_mapa.png", "fig_por_par.png",
                   "fig_ece.png", "fig_cardinalidad.png", "fig_accuracy.png"]:
        ruta = os.path.join(OUT, nombre)
        with Image.open(ruta) as im:
            print(f"  {nombre}: {im.size[0]}x{im.size[1]} px "
                  f"(~2202x922; {os.path.getsize(ruta)} bytes)")
    print(f"\n[figuras] problemas de verificacion: {len(problemas_todos)}")
    return 1 if problemas_todos else 0


if __name__ == "__main__":
    sys.exit(main())
