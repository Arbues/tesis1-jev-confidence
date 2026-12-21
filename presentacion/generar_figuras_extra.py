#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dos figuras nuevas de diapositiva para la Tesis 1 (extensiones declaradas).

Genera exactamente dos PNG en `presentacion/figuras/` leyendo los CSV del repo
(rutas relativas a este archivo; funciona desde la raiz o desde `presentacion/`):

  fig_conf_score.png  (~2201 x 921 px)  -- extension declarada `conf_score` (5.ª definicion)
    Panel izquierdo: brecha mediana con 4 definiciones vs con 5, por grupo
      (5 modelos + global). Datos de results/matrix/extension_conf_score.csv
      (columnas mediana_brecha4, mediana_brecha5; global de
      results/matrix/EXTENSION_CONF_SCORE.md tabla 3):
        Qwen 3.5 (control)    0.258 -> 0.280
        Laya multilingual     0.137 -> 0.153
        Laya base             0.288 -> 0.303
        Laya typed-decisions  0.298 -> 0.307
        Kev-0.8B              0.296 -> 0.308
        Global                0.272 -> 0.290
    Panel derecho: % de filas de sst5 donde `score` es el maximo vs el minimo de
      las cinco definiciones (pct_score_max, pct_score_min del CSV; global de la
      tabla 2 del informe):
        Qwen 3.5 (control)      max  0.0 % / min 70.3 %
        Laya multilingual       max 92.6 % / min  0.6 %
        Laya base               max 66.2 % / min  1.5 %
        Laya typed-decisions    max 35.1 % / min  5.3 %
        Kev-0.8B                max 71.9 % / min  0.0 %
        Global                  max 53.2 % / min 15.5 %
      Nombres cortos en el eje Y: `Qwen ctrl`, `Laya multi`, `Laya base`, `Laya td`,
      `Kev-0.8B`, `Global` (la abreviatura se define en el texto de la diapositiva).

  fig_pagado.png      (~2201 x 921 px)  -- brazo pagado (API TypeSafe jev-1.13.0)
    |Delta| medio directo vs con mapa, nivel `raw`, celdas con mapa cerrado y
    las tres q (filtro nivel == "raw" y delta_mapa no vacio: 420 celdas),
    calculado directamente de results/matrix_pagado/matriz_transferencia.csv:
      Jev (TypeSafe)        0.1735 vs 0.0130  (13.4x)
      Laya multilingual     0.1315 vs 0.0018  (75.1x)
      Laya base             0.2581 vs 0.0028  (91.7x)
      Laya typed-decisions  0.2515 vs 0.0014  (174.4x)
      Kev-0.8B              0.2813 vs 0.0022  (128.5x)
      Qwen 3.5 (control)    0.3441 vs 0.0517  (6.7x)
      Global                0.2392 vs 0.0124  (19.3x)

Estilo de diapositiva v2 (identico a `presentacion/generar_figuras.py`):
  figsize (8.6, 3.6) in, dpi 256 (~2201 x 921 px), fuente Lato, sin titulo interno,
  sin bbox_inches='tight', margenes explicitos, paleta semantica (navy #15324B,
  teal #0F766E, rojo #c62828, naranja #d97706, gris #5C6B78) y verificacion de
  tamano, borde blanco, margenes, textos dentro del lienzo, sin solapes y
  `pt_efectivo` minimo a 15.0 cm de ancho. No toca ninguna otra figura ni archivo.

Uso:
    python3 presentacion/generar_figuras_extra.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
OUT = AQUI / "figuras"
CSV_CONF = RAIZ / "results" / "matrix" / "extension_conf_score.csv"
MD_CONF = RAIZ / "results" / "matrix" / "EXTENSION_CONF_SCORE.md"
CSV_PAGADO = RAIZ / "results" / "matrix_pagado" / "matriz_transferencia.csv"

# --- Estilo de diapositiva v2 (mismo de presentacion/generar_figuras.py) ----
FIG_W, FIG_H = 8.6, 3.6           # ratio 2.39:1
DPI = 256                          # ~2201 x 921 px
ANCHO_COLOCADO_CM = 15.0
F_LABEL = 17
F_TICK = 15
F_LEGEND = 14
F_NOTE = 13.5

NAVY = "#15324B"
TEAL = "#0F766E"
ROJO = "#c62828"
NARANJA = "#d97706"
GRIS = "#5C6B78"
MORADO = "#6a3d9a"
DORADO = "#8a6d1a"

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

# Nombres legibles y orden comun de los grupos (modelo -> etiqueta)
MODELOS_CONF = [
    ("Qwen/Qwen3.5-0.8B-Base", "Qwen 3.5 (control)", "Qwen ctrl"),
    ("convaiinnovations/laya/multilingual", "Laya multilingual", "Laya multi"),
    ("convaiinnovations/laya", "Laya base", "Laya base"),
    ("convaiinnovations/laya/typed-decisions", "Laya typed-decisions", "Laya td"),
    ("jaredpalmer/kev-0.8b", "Kev-0.8B", "Kev-0.8B"),
]

MODELOS_PAGADO = [
    ("typesafe-ai/jev", "Jev (TypeSafe)"),
    ("convaiinnovations/laya/multilingual", "Laya multilingual"),
    ("convaiinnovations/laya", "Laya base"),
    ("convaiinnovations/laya/typed-decisions", "Laya typed-decisions"),
    ("jaredpalmer/kev-0.8b", "Kev-0.8B"),
    ("Qwen/Qwen3.5-0.8B-Base", "Qwen 3.5 (control)"),
]


def pt_efectivo(pt, ancho_cm=ANCHO_COLOCADO_CM):
    return pt * (ancho_cm / 2.54) / FIG_W


# --- Verificacion: tamano, margen blanco, textos dentro / sin solape --------

def _bbox_overlap(a, b):
    dx = min(a.x1, b.x1) - max(a.x0, b.x0)
    dy = min(a.y1, b.y1) - max(a.y0, b.y0)
    return dx * dy if (dx > 0 and dy > 0) else 0.0


def verificar(fig, ruta_png, nombre):
    """Verifica tamano PNG, borde blanco, margenes, textos dentro/sin solape y pt efectivo."""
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


def guardar(fig, nombre):
    ruta = OUT / nombre
    fig.savefig(ruta)  # sin bbox_inches='tight'
    problemas = verificar(fig, ruta, nombre)
    plt.close(fig)
    return ruta, problemas


# --- Lectura de datos -------------------------------------------------------

def _leer_csv(ruta):
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _globales_conf(md_text):
    """Extrae los valores globales de las tablas 2 (max/min) y 3 (brecha 4/5)."""
    sec2 = md_text.split("## 2.", 1)[1].split("## 3.", 1)[0]
    sec3 = md_text.split("## 3.", 1)[1].split("### Cómo leerlo", 1)[0]
    m2 = re.search(r"^\|\s*\**global\**\s*\|(.+)\|\s*$", sec2, re.M)
    m3 = re.search(r"^\|\s*\**global\**\s*\|\s*([0-9.]+)\s*\|\s*([0-9.]+)", sec3, re.M)
    if not m2 or not m3:
        raise RuntimeError("No se encontro la fila global en EXTENSION_CONF_SCORE.md")
    celdas2 = [c.strip() for c in m2.group(1).split("|") if c.strip()]
    pct_max, pct_min = float(celdas2[-2]), float(celdas2[-1])
    br4, br5 = float(m3.group(1)), float(m3.group(2))
    return {
        "mediana_brecha4": br4,
        "mediana_brecha5": br5,
        "pct_score_max": pct_max,
        "pct_score_min": pct_min,
    }


def cargar_conf_score():
    filas = {r["modelo"]: r for r in _leer_csv(CSV_CONF)}
    md = MD_CONF.read_text(encoding="utf-8")
    datos = []
    for clave, etq, corta in MODELOS_CONF:
        if clave not in filas:
            raise KeyError(f"Falta {clave} en {CSV_CONF}")
        r = filas[clave]
        datos.append({
            "clave": clave,
            "etiqueta": etq,
            "corta": corta,
            "es_global": False,
            "n": int(r["n"]),
            "brecha4": float(r["mediana_brecha4"]),
            "brecha5": float(r["mediana_brecha5"]),
            "pct_max": float(r["pct_score_max"]),
            "pct_min": float(r["pct_score_min"]),
            "ece_score": float(r["ece_score"]),
        })
    g = _globales_conf(md)
    n_glob = sum(d["n"] for d in datos)
    datos.append({
        "clave": "global",
        "etiqueta": "Global",
        "corta": "Global",
        "es_global": True,
        "n": n_glob,
        "brecha4": g["mediana_brecha4"],
        "brecha5": g["mediana_brecha5"],
        "pct_max": g["pct_score_max"],
        "pct_min": g["pct_score_min"],
        "ece_score": None,
    })
    return datos


def cargar_pagado():
    filas = _leer_csv(CSV_PAGADO)
    con = [r for r in filas
           if r.get("nivel") == "raw" and (r.get("delta_mapa") or "").strip() != ""]
    qs = sorted({r["q"] for r in con})
    if len(con) != 420:
        raise AssertionError(f"Se esperaban 420 celdas raw con mapa; hay {len(con)}")
    if qs != ["0.5", "0.8", "0.95"]:
        raise AssertionError(f"q inesperadas: {qs}")
    por_modelo = {}
    for r in con:
        por_modelo.setdefault(r["modelo"], []).append(r)

    def _agg(rs):
        d = sum(abs(float(r["delta"])) for r in rs) / len(rs)
        m = sum(abs(float(r["delta_mapa"])) for r in rs) / len(rs)
        return d, m, d / m

    datos = []
    for clave, etq in MODELOS_PAGADO:
        if clave not in por_modelo:
            raise KeyError(f"Falta {clave} en {CSV_PAGADO}")
        rs = por_modelo[clave]
        d, m, fac = _agg(rs)
        datos.append({
            "clave": clave,
            "etiqueta": etq,
            "es_global": False,
            "es_jev": clave == "typesafe-ai/jev",
            "es_control": clave.startswith("Qwen"),
            "celdas": len(rs),
            "directo": d,
            "mapa": m,
            "factor": fac,
        })
    d, m, fac = _agg(con)
    datos.append({
        "clave": "global",
        "etiqueta": "Global",
        "es_global": True,
        "es_jev": False,
        "es_control": False,
        "celdas": len(con),
        "directo": d,
        "mapa": m,
        "factor": fac,
    })
    return datos, len(con), qs


# --- Figura 1: extension conf_score ----------------------------------------

def fig_conf_score(datos):
    yy = np.arange(len(datos))
    alto = 0.28
    off = 0.17
    ylim = (len(datos) - 1 + 0.56, -0.60)

    fig = plt.figure(figsize=(FIG_W, FIG_H))
    ax1 = fig.add_axes([0.145, 0.205, 0.360, 0.575])
    ax2 = fig.add_axes([0.550, 0.205, 0.430, 0.575])

    # Panel izquierdo: brecha mediana 4 defs vs 5 defs
    ax1.axhspan(len(datos) - 1 - 0.5, len(datos) - 1 + 0.5,
                color="#eef2f8", zorder=0)
    b4 = [d["brecha4"] for d in datos]
    b5 = [d["brecha5"] for d in datos]
    ax1.barh(yy - off, b4, alto, color=NAVY, alpha=0.95,
             label="4 definiciones (selladas)", zorder=3)
    ax1.barh(yy + off, b5, alto, color=NARANJA, alpha=0.95,
             label="5 definiciones (+ conf_score)", zorder=3)
    for i, d in enumerate(datos):
        x_txt = max(d["brecha4"], d["brecha5"]) + 0.012
        ax1.text(x_txt, yy[i], f"{d['brecha4']:.3f} → {d['brecha5']:.3f}",
                 va="center", ha="left", fontsize=F_NOTE, color=NAVY, zorder=4)
    ax1.set_xlim(0, 0.50)
    ax1.set_ylim(*ylim)
    ax1.set_yticks(yy, [d["corta"] for d in datos])
    for lab, d in zip(ax1.get_yticklabels(), datos):
        if d["es_global"]:
            lab.set_fontweight("bold")
            lab.set_color(NAVY)
        elif "Qwen" in d["etiqueta"]:
            lab.set_color(GRIS)
    ax1.set_xticks(np.arange(0, 0.401, 0.1))
    ax1.set_xlabel("Brecha mediana")
    ax1.grid(axis="y", visible=False)
    ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=1,
               handlelength=1.3, borderaxespad=0.0, labelspacing=0.25)

    # Panel derecho: % de filas donde score es max vs min
    ax2.axhspan(len(datos) - 1 - 0.5, len(datos) - 1 + 0.5,
                color="#eef2f8", zorder=0)
    pmax = [d["pct_max"] for d in datos]
    pmin = [d["pct_min"] for d in datos]
    ax2.barh(yy - off, pmax, alto, color=TEAL, alpha=0.95,
             label="score es el máximo", zorder=3)
    ax2.barh(yy + off, pmin, alto, color=MORADO, alpha=0.95,
             label="score es el mínimo", zorder=3)
    for i, d in enumerate(datos):
        ax2.text(pmax[i] + 3.0, yy[i] - off, f"{pmax[i]:.1f} %",
                 va="center", ha="left", fontsize=F_NOTE, color=TEAL, zorder=4)
        ax2.text(pmin[i] + 3.0, yy[i] + off, f"{pmin[i]:.1f} %",
                 va="center", ha="left", fontsize=F_NOTE, color=MORADO, zorder=4)
    ax2.set_xlim(0, 125)
    ax2.set_ylim(*ylim)
    ax2.set_xticks(np.arange(0, 101, 20))
    ax2.set_xlabel("% de filas de sst5")
    ax2.tick_params(axis="y", left=False, labelleft=False)
    ax2.grid(axis="y", visible=False)
    ax2.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=1,
               handlelength=1.3, borderaxespad=0.0, labelspacing=0.25)

    ruta, probs = guardar(fig, "fig_conf_score.png")
    resumen = [
        {
            "grupo": d["etiqueta"],
            "brecha4": round(d["brecha4"], 3),
            "brecha5": round(d["brecha5"], 3),
            "pct_score_max": round(d["pct_max"], 1),
            "pct_score_min": round(d["pct_min"], 1),
            "n": d["n"],
        }
        for d in datos
    ]
    return ruta, probs, {"valores": resumen}


# --- Figura 2: brazo pagado ------------------------------------------------

def fig_pagado(datos):
    yy = np.arange(len(datos))
    alto = 0.28
    off = 0.17

    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))

    # bandas de fondo: Jev resaltado (naranja muy claro), control en gris
    for i, d in enumerate(datos):
        if d["es_jev"]:
            ax.axhspan(yy[i] - 0.5, yy[i] + 0.5, color="#fbeee0", zorder=0)
        elif d["es_control"]:
            ax.axhspan(yy[i] - 0.5, yy[i] + 0.5, color="#f0f0f0", zorder=0)

    for i, d in enumerate(datos):
        if d["es_control"]:
            col_dir, col_map, col_txt = "#8a8a8a", "#b5b5b5", GRIS
        else:
            col_dir, col_map, col_txt = ROJO, TEAL, "0.12"
        alpha = 0.80 if d["es_global"] else 0.95
        ax.barh(yy[i] - off, d["directo"], alto, color=col_dir, alpha=alpha,
                zorder=2)
        ax.barh(yy[i] + off, d["mapa"], alto, color=col_map, alpha=alpha,
                zorder=2)
        ax.text(d["directo"] + 0.006, yy[i] - off, f"{d['directo']:.4f}",
                va="center", ha="left", fontsize=F_LEGEND, color=col_txt, zorder=4)
        ax.text(d["mapa"] + 0.006, yy[i] + off, f"{d['mapa']:.4f}",
                va="center", ha="left", fontsize=F_LEGEND, color=col_txt, zorder=4)
        factor_col = NARANJA if d["es_jev"] else "0.18"
        ax.text(0.500, yy[i], f"{d['factor']:.1f}×", va="center", ha="right",
                fontsize=F_LEGEND, fontweight="bold" if d["es_jev"] else "normal",
                color=factor_col, zorder=4)

    # separador antes de la fila global
    ax.axhline(len(datos) - 1.5, color="0.72", lw=1.0, zorder=1)

    ax.set_xlim(0, 0.52)
    ax.set_ylim(len(datos) - 1 + 0.56, -0.60)
    ax.set_yticks(yy, [d["etiqueta"] for d in datos])
    for lab, d in zip(ax.get_yticklabels(), datos):
        if d["es_jev"]:
            lab.set_fontweight("bold")
            lab.set_color(NARANJA)
        elif d["es_control"]:
            lab.set_color(GRIS)
        elif d["es_global"]:
            lab.set_fontweight("bold")
            lab.set_color(NAVY)
    ax.set_xticks(np.arange(0, 0.51, 0.1))
    ax.set_xlabel("Error medio |Δ|  ·  × = directo / con mapa")
    ax.grid(axis="y", visible=False)

    manejos = [
        Patch(facecolor=ROJO, alpha=0.95, label="porte directo"),
        Patch(facecolor=TEAL, alpha=0.95, label="porte con mapa"),
        Patch(facecolor="#8a8a8a", alpha=0.95, label="control (gris)"),
    ]
    ax.legend(handles=manejos, loc="lower left", bbox_to_anchor=(0.0, 1.01),
              ncol=3, handlelength=1.4, columnspacing=1.6,
              borderaxespad=0.0)

    fig.subplots_adjust(left=0.245, right=0.985, top=0.855, bottom=0.210)
    ruta, probs = guardar(fig, "fig_pagado.png")
    resumen = [
        {
            "grupo": d["etiqueta"],
            "celdas": d["celdas"],
            "directo": round(d["directo"], 4),
            "mapa": round(d["mapa"], 4),
            "factor": round(d["factor"], 1),
        }
        for d in datos
    ]
    return ruta, probs, {"valores": resumen}


# --- main -------------------------------------------------------------------

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    problemas_todos = []

    print("[figuras-extra] pt efectivo a 15.0 cm de ancho "
          f"(factor {pt_efectivo(1):.3f}): "
          f"label {F_LABEL}->{pt_efectivo(F_LABEL):.1f}, "
          f"tick {F_TICK}->{pt_efectivo(F_TICK):.1f}, "
          f"legend {F_LEGEND}->{pt_efectivo(F_LEGEND):.1f}, "
          f"nota {F_NOTE}->{pt_efectivo(F_NOTE):.1f}")

    print("[figuras-extra] fig_conf_score.png — leyendo extension_conf_score.csv ...")
    conf = cargar_conf_score()
    print("[figuras-extra] tabla 1x2 (brecha 4 vs 5 defs; % score max/min):")
    for d in conf:
        print(f"  {d['etiqueta']:22s} n={d['n']:4d}  "
              f"brecha4={d['brecha4']:.3f}  brecha5={d['brecha5']:.3f}  "
              f"score_max={d['pct_max']:.1f}%  score_min={d['pct_min']:.1f}%")
    ruta1, p1, res1 = fig_conf_score(conf)
    problemas_todos.extend(p1)

    print("\n[figuras-extra] fig_pagado.png — leyendo matriz_transferencia.csv ...")
    pag, n_celdas, qs = cargar_pagado()
    print(f"[figuras-extra] celdas raw con mapa y tres q: {n_celdas}  (q = {qs})")
    print("[figuras-extra] |Delta| medio directo vs con mapa (factor = directo/mapa):")
    for d in pag:
        print(f"  {d['etiqueta']:22s} celdas={d['celdas']:3d}  "
              f"directo={d['directo']:.4f}  mapa={d['mapa']:.4f}  "
              f"factor={d['factor']:.1f}x")
    ruta2, p2, res2 = fig_pagado(pag)
    problemas_todos.extend(p2)

    print("\n[figuras-extra] resumen JSON:")
    print(json.dumps({
        "fig_conf_score.png": res1,
        "fig_pagado.png": res2,
    }, ensure_ascii=False, indent=2))

    print("\n[figuras-extra] tamanos PNG:")
    for nombre in ("fig_conf_score.png", "fig_pagado.png"):
        ruta = OUT / nombre
        with Image.open(ruta) as im:
            print(f"  {nombre}: {im.size[0]}x{im.size[1]} px "
                  f"(~2202x922; {os.path.getsize(ruta)} bytes)")
    print(f"\n[figuras-extra] problemas de verificacion: {len(problemas_todos)}")
    return 1 if problemas_todos else 0


if __name__ == "__main__":
    sys.exit(main())
