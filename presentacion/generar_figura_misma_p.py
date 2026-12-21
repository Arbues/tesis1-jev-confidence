#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Figura de diapositiva `fig_misma_p.png`: una misma distribucion, cinco numeros.

Dibuja las cinco definiciones del campo `confidence` sobre la misma distribucion
p = (0.0118, 0.4629, 0.5253), n = 3, que aparece en `paper/secciones/03_marco_teorico.md`
(tabla 3.1) y en el ejemplo de la diapositiva 6. Los valores NO se hardcodean: se
recalculan con las funciones de la libreria (`src/jev_conf_metrics/definiciones.py`)
y se verifican contra los valores esperados antes de dibujar:

    Prob. maxima  0.525   (conf_pmax)
    Entropia      0.320   (conf_ent)
    Jev           0.288   (conf_jev)
    conf_score    0.270   (conf_score, extension declarada solo ordinal)
    Margen        0.062   (conf_margin)

Estilo de diapositiva v2 (identico a `presentacion/generar_figuras.py`):
  figsize (8.6, 3.6) in, dpi 256 (~2201 x 921 px), fuente Lato, sin titulo interno,
  sin bbox_inches='tight', margenes explicitos, paleta semantica (navy #15324B para
  las cuatro definiciones selladas; naranja #d97706 para la extension declarada
  `conf_score`), eje 0-1, valores a 3 decimales y verificacion de tamano, borde
  blanco, margenes, textos dentro del lienzo, sin solapes y `pt_efectivo` minimo a
  15.0 cm de ancho.

Uso:
    python3 presentacion/generar_figura_misma_p.py
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SRC = os.path.join(RAIZ, "src")
sys.path.insert(0, SRC)

from jev_conf_metrics.definiciones import (  # noqa: E402
    conf_ent, conf_jev, conf_margin, conf_pmax, conf_score,
)

OUT = os.path.join(AQUI, "figuras")

FIG_W, FIG_H = 8.6, 3.6
DPI = 256
ANCHO_COLOCADO_CM = 15.0
F_LABEL = 17
F_TICK = 15
F_LEGEND = 14
F_NOTE = 13.5

NAVY = "#15324B"
NARANJA = "#d97706"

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

P = (0.0118, 0.4629, 0.5253)
N = 3
ESPERADOS = {
    "Prob. máxima": 0.525,
    "Entropía": 0.320,
    "Jev": 0.288,
    "conf_score": 0.270,
    "Margen": 0.062,
}


def pt_efectivo(pt, ancho_cm=ANCHO_COLOCADO_CM):
    return pt * (ancho_cm / 2.54) / FIG_W


def _bbox_overlap(a, b):
    dx = min(a.x1, b.x1) - max(a.x0, b.x0)
    dy = min(a.y1, b.y1) - max(a.y0, b.y0)
    return dx * dy if (dx > 0 and dy > 0) else 0.0


def verificar(fig, ruta_png, nombre):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    W = int(fig.get_figwidth() * fig.dpi)
    H = int(fig.get_figheight() * fig.dpi)
    problemas = []

    with Image.open(ruta_png) as im:
        if im.size != (W, H):
            problemas.append(f"tamano {im.size} != {(W, H)}")
        rgb = im.convert("RGB")
        px = rgb.load()

    min_borde = 255
    for x in range(W):
        for y in (0, 1, H - 2, H - 1):
            min_borde = min(min_borde, min(px[x, y]))
    for y in range(H):
        for x in (0, 1, W - 2, W - 1):
            min_borde = min(min_borde, min(px[x, y]))
    if min_borde < 250:
        problemas.append(f"borde no blanco (min={min_borde})")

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


def calcular_valores():
    vals = {
        "Prob. máxima": conf_pmax(P),
        "Entropía": conf_ent(P),
        "Jev": conf_jev(P),
        "conf_score": conf_score(P),
        "Margen": conf_margin(P),
    }
    for k, esperado in ESPERADOS.items():
        if abs(round(vals[k], 3) - esperado) > 1e-9:
            raise AssertionError(f"{k}: {vals[k]:.6f} != {esperado}")
    return vals


def fig_misma_p(vals):
    orden = sorted(vals.items(), key=lambda kv: kv[1], reverse=True)
    etiquetas = [k for k, _ in orden]
    valores = [v for _, v in orden]
    colores = [NARANJA if k == "conf_score" else NAVY for k in etiquetas]
    yy = np.arange(len(orden))

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
    ax.barh(yy, valores, height=0.58, color=colores, alpha=0.95, zorder=3)
    for i, v in enumerate(valores):
        ax.text(v + 0.015, i, f"{v:.3f}", va="center", ha="left",
                fontsize=F_LABEL, fontweight="bold", color=colores[i], zorder=4)
    ax.set_yticks(yy, etiquetas)
    ax.tick_params(axis="y", labelsize=F_LABEL)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.0)
    ax.set_ylim(len(orden) - 0.45, -0.55)
    ax.set_xticks(np.arange(0, 1.01, 0.2))
    ax.set_xlabel("Valor de confidence  ·  n = 3, p = (0.0118, 0.4629, 0.5253)",
                  fontsize=F_TICK)
    ax.grid(axis="y", visible=False)

    manejos = [
        Patch(facecolor=NAVY, label="definiciones selladas"),
        Patch(facecolor=NARANJA, label="extensión declarada"),
    ]
    ax.legend(handles=manejos, loc="center right", handlelength=1.3,
              borderaxespad=0.3)

    fig.subplots_adjust(left=0.205, right=0.970, top=0.965, bottom=0.215)
    ruta = os.path.join(OUT, "fig_misma_p.png")
    fig.savefig(ruta)  # sin bbox_inches='tight'
    problemas = verificar(fig, ruta, "fig_misma_p.png")
    plt.close(fig)
    return ruta, problemas, {k: round(v, 4) for k, v in vals.items()}


def main():
    os.makedirs(OUT, exist_ok=True)
    print("[figura-misma-p] pt efectivo a 15.0 cm de ancho "
          f"(factor {pt_efectivo(1):.3f}): "
          f"label {F_LABEL}->{pt_efectivo(F_LABEL):.1f}, "
          f"tick {F_TICK}->{pt_efectivo(F_TICK):.1f}, "
          f"legend {F_LEGEND}->{pt_efectivo(F_LEGEND):.1f}, "
          f"nota {F_NOTE}->{pt_efectivo(F_NOTE):.1f}")
    vals = calcular_valores()
    print("[figura-misma-p] p = (0.0118, 0.4629, 0.5253), n = 3")
    for k, v in sorted(vals.items(), key=lambda kv: kv[1], reverse=True):
        print(f"  {k:14s} {v:.6f}  ->  {v:.3f}")
    ruta, probs, res = fig_misma_p(vals)
    print("[figura-misma-p] resumen JSON:")
    print(json.dumps({"fig_misma_p.png": res}, ensure_ascii=False, indent=2))
    with Image.open(ruta) as im:
        print(f"[figura-misma-p] tamano PNG: {im.size[0]}x{im.size[1]} px "
              f"(~2202x922; {os.path.getsize(ruta)} bytes)")
    print(f"[figura-misma-p] problemas de verificacion: {len(probs)}")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
