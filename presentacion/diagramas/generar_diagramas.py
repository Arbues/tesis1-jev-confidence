#!/usr/bin/env python3
"""Genera los 4 diagramas conceptuales de la Tesis 1 (SVG + PNG, 200 dpi).

Salida: presentacion/diagramas/
  - arquitectura_laya.{png,svg}
  - rlcd_entrenamiento.{png,svg}
  - flujo_medicion.{png,svg}
  - misma_p_distintas_confianzas.{png,svg}

Paleta sobria y semantica:
  azul   = datos / modelo (encoder, configuraciones, datasets)
  teal   = proceso de lectura / medicion
  naranja= intervencion / ajuste (ruido, temperatura, umbral)
  rojo   = campo confidence / resultado metrologico
"""
from __future__ import annotations

import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

for _f in ("Lato-Regular.ttf", "Lato-Bold.ttf", "Lato-Italic.ttf", "Lato-BoldItalic.ttf"):
    _p = os.path.join("/usr/share/fonts/truetype/lato", _f)
    if os.path.exists(_p):
        font_manager.fontManager.addfont(_p)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/arbues/Github/personales/tesis1-jev-confidence/presentacion/diagramas"
os.makedirs(OUT, exist_ok=True)
DPI = 200

# ---------------------------------------------------------------- estilo
plt.rcParams.update({
    "font.family": "Lato",
    "font.size": 15,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Lato",
    "mathtext.it": "Lato:italic",
    "mathtext.bf": "Lato:bold",
    "mathtext.default": "regular",
    "mathtext.fallback": "stixsans",
    "svg.fonttype": "path",
    "axes.unicode_minus": False,
})

INK = "#1F2937"
MUTED = "#4B5563"
BLUE = "#1F4E79"; BLUE_F = "#DCE9F5"
TEAL = "#0F5F58"; TEAL_F = "#D6EFEA"
ORANGE = "#A8540A"; ORANGE_F = "#FCE7CE"
RED = "#A61B1B"; RED_F = "#F9DADA"
GRAY = "#4B5563"; GRAY_F = "#F3F4F6"
WHITE = "#FFFFFF"

TEXT_KEYS = ("text", "size", "weight", "color")


def line(text, size=15, weight="normal", color=INK):
    return {"text": text, "size": size, "weight": weight, "color": color}


def new_fig(W, H):
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    return fig, ax


def add_box(ax, x, y, w, h, lines, fc, ec, lw=1.8, rounding=0.10,
            align="center", pad_x=0.14, pad_y=0.08, registry=None, lspace=1.22):
    """Caja redondeada con lineas de texto apiladas y centradas."""
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={rounding}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2,
    )
    ax.add_patch(patch)
    heights = [ln["size"] / 72.0 * lspace for ln in lines]
    total = sum(heights)
    cursor = y + h / 2.0 + total / 2.0
    tx = x + w / 2.0 if align == "center" else x + pad_x
    ha = "center" if align == "center" else "left"
    for ln, lh in zip(lines, heights):
        cy = cursor - lh / 2.0
        t = ax.text(tx, cy, ln["text"], ha=ha, va="center",
                    fontsize=ln["size"], fontweight=ln["weight"],
                    color=ln["color"], zorder=3)
        if registry is not None:
            registry.append({"text": t, "patch": patch,
                             "rect": (x, y, w, h), "kind": "box"})
        cursor -= lh
    return patch


def add_text(ax, x, y, s, size=15, weight="normal", color=INK, ha="center", va="center",
             registry=None, zorder=3, style="normal"):
    t = ax.text(x, y, s, ha=ha, va=va, fontsize=size, fontweight=weight,
                color=color, zorder=zorder, style=style)
    if registry is not None:
        registry.append({"text": t, "patch": None, "rect": None, "kind": "free"})
    return t


def arrow(ax, x1, y1, x2, y2, color=GRAY, lw=2.3, dashed=False, ms=15, zorder=1):
    ls = (0, (4, 3)) if dashed else "solid"
    p = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                        mutation_scale=ms, color=color, lw=lw, linestyle=ls,
                        shrinkA=0, shrinkB=0, zorder=zorder,
                        joinstyle="miter", capstyle="butt")
    ax.add_patch(p)
    return p


# ---------------------------------------------------------------- verificacion
def verify(fig, registry, name):
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    Wpx, Hpx = fig.canvas.get_width_height()
    fig_bb = fig.bbox
    problems = []
    text_boxes = []
    for item in registry:
        t = item["text"]
        bb = t.get_window_extent(rend)
        # dentro del lienzo (margen 2 px)
        if bb.x0 < 2 or bb.y0 < 2 or bb.x1 > Wpx - 2 or bb.y1 > Hpx - 2:
            problems.append(
                f"[{name}] texto fuera del lienzo: {t.get_text()!r} "
                f"bb=({bb.x0:.0f},{bb.y0:.0f},{bb.x1:.0f},{bb.y1:.0f}) canvas={Wpx}x{Hpx}")
        # dentro de su caja
        if item["rect"] is not None:
            x, y, w, h = item["rect"]
            p0 = fig.transFigure.inverted().transform((bb.x0, bb.y0))
            p1 = fig.transFigure.inverted().transform((bb.x1, bb.y1))
            # convertir a unidades de datos (pulgadas) via ax transData es directo:
            # usamos la escala: data units = fig fraction * (W,H); recuperar W,H del axes
            ax = t.axes
            Wd = ax.get_xlim()[1] - ax.get_xlim()[0]
            Hd = ax.get_ylim()[1] - ax.get_ylim()[0]
            bx0, bx1 = p0[0] * Wd, p1[0] * Wd
            by0, by1 = p0[1] * Hd, p1[1] * Hd
            tol = 0.015
            if bx0 < x - tol or bx1 > x + w + tol or by0 < y - tol or by1 > y + h + tol:
                problems.append(
                    f"[{name}] texto excede su caja: {t.get_text()!r} "
                    f"text=({bx0:.2f},{by0:.2f},{bx1:.2f},{by1:.2f}) box=({x:.2f},{y:.2f},{x+w:.2f},{y+h:.2f})")
        text_boxes.append((t.get_text(), bb, item["kind"]))
    # solapamientos entre textos
    n = len(text_boxes)
    for i in range(n):
        si, bi, ki = text_boxes[i]
        for j in range(i + 1, n):
            sj, bj, kj = text_boxes[j]
            ox = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            oy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ox > 1.0 and oy > 1.0:
                area = ox * oy
                problems.append(
                    f"[{name}] solapamiento de texto: {si!r} vs {sj!r} "
                    f"({ox:.0f}x{oy:.0f}px)")
    return problems


def save(fig, name):
    png = os.path.join(OUT, name + ".png")
    svg = os.path.join(OUT, name + ".svg")
    fig.savefig(png, dpi=DPI, facecolor="white", edgecolor="none")
    fig.savefig(svg, dpi=DPI, facecolor="white", edgecolor="none")
    return png, svg


# ================================================================ 1. Laya
def diagrama_arquitectura():
    W, H = 12.0, 7.2
    fig, ax = new_fig(W, H)
    reg = []

    # fila superior
    y_top, h_top = 5.30, 1.55
    add_box(ax, 0.35, y_top, 2.25, h_top, [
        line("Pregunta y opciones", 16, "bold"),
        line("texto de la pregunta", 13.5, color=MUTED),
        line("n opciones etiquetadas", 13.5, color=MUTED),
    ], BLUE_F, BLUE, registry=reg)

    arrow(ax, 2.60, y_top + h_top / 2, 2.98, y_top + h_top / 2, BLUE)

    # caja de secuencia por opcion con chips
    bx, bw = 2.98, 4.27
    add_box(ax, bx, y_top, bw, h_top, [], WHITE, BLUE, registry=reg)
    add_text(ax, bx + bw / 2, y_top + h_top - 0.28,
             "Una secuencia por opción i", 15.5, "bold", BLUE, registry=reg)
    chips = [("[CLS]", 0.58, GRAY_F, GRAY), ("Pregunta", 0.92, WHITE, GRAY),
             ("[SEP]", 0.58, GRAY_F, GRAY), ("Opción i", 0.88, WHITE, GRAY),
             ("[MASK]", 0.78, ORANGE_F, ORANGE)]
    gap = 0.065
    total_w = sum(c[1] for c in chips) + gap * (len(chips) - 1)
    cx = bx + (bw - total_w) / 2
    cy = y_top + 0.18
    ch = 0.62
    for txt, cw, fc, ec in chips:
        add_box(ax, cx, cy, cw, ch, [line(txt, 12.5, "bold", ec)], fc, ec,
                lw=1.4, rounding=0.08, pad_x=0.03, registry=reg)
        cx += cw + gap

    arrow(ax, 7.25, y_top + h_top / 2, 7.62, y_top + h_top / 2, BLUE)

    # encoder
    ex, ew = 7.62, 4.03
    add_box(ax, ex, y_top, ew, h_top, [
        line("Encoder Transformer bidireccional", 15.5, "bold", BLUE),
        line("ModernBERT-large (familia BERT)", 14.5, color=INK),
        line("421 M base · 322 M multilingual", 14, color=INK),
        line("congelable · pesos abiertos", 13.5, color=MUTED),
    ], BLUE_F, BLUE, lw=2.2, registry=reg)

    # columna derecha: cabeza -> z -> softmax -> p/confidence
    xr, wr = 7.62, 4.03
    arrow(ax, xr + wr / 2, 5.30, xr + wr / 2, 4.94, BLUE)
    add_box(ax, xr, 4.02, wr, 0.92, [
        line("Cabeza de puntuación por opción", 15.5, "bold", TEAL),
        line("lee el estado oculto de [MASK] → logit $z_i$", 13.5, color=INK),
    ], TEAL_F, TEAL, registry=reg)

    arrow(ax, xr + wr / 2, 4.02, xr + wr / 2, 3.70, TEAL)
    add_box(ax, xr, 2.97, wr, 0.73, [
        line("$z=(z_1,\\ldots,z_n)$ : un logit por opción", 15, color=INK),
    ], WHITE, TEAL, registry=reg)

    arrow(ax, xr + wr / 2, 2.97, xr + wr / 2, 2.65, TEAL)
    add_box(ax, xr, 1.92, wr, 0.73, [
        line("Softmax solo sobre las opciones permitidas", 14.5, color=INK),
    ], WHITE, TEAL, registry=reg)

    arrow(ax, xr + wr / 2, 1.92, xr + wr / 2, 1.58, TEAL)
    add_box(ax, xr, 0.52, wr, 1.06, [
        line("$p=(p_1,\\ldots,p_n)$  →  campo confidence", 15.5, "bold", RED),
        line("$C=f(p,n)$; varía según la implementación", 13.2, color=INK),
    ], RED_F, RED, lw=2.0, registry=reg)

    # tarjetas explicativas a la izquierda
    add_box(ax, 0.35, 2.78, 6.90, 1.72, [
        line("Cómo se obtiene un logit por opción", 15, "bold", TEAL),
        line("• La cabeza lee solo el estado oculto del token [MASK].", 14, color=INK),
        line("• Un logit $z_i$ por opción; los n logits forman $z$.", 14, color=INK),
        line("• El softmax renormaliza únicamente sobre las n opciones.", 14, color=INK),
    ], "#F8FAFC", GRAY, lw=1.4, align="left", pad_x=0.28, registry=reg)

    add_box(ax, 0.35, 0.52, 6.90, 1.98, [
        line("Bidireccional, no generativo", 15, "bold", BLUE),
        line("• Encoder tipo BERT: cada token atiende a izquierda y derecha.", 14, color=INK),
        line("• Una pasada de forward y readout; no decodifica ni genera texto.", 14, color=INK),
        line("• Pesos abiertos (Apache-2.0); la 'confidence' de choice es $1-H(p)/\\ln n$.", 14, color=INK),
    ], "#F8FAFC", GRAY, lw=1.4, align="left", pad_x=0.28, registry=reg)

    return fig, reg, "arquitectura_laya"


# ================================================================ 2. RLCD
def diagrama_rlcd():
    W, H = 12.0, 7.2
    fig, ax = new_fig(W, H)
    reg = []

    # columnas
    c = [(0.35, 2.05), (2.95, 2.60), (5.90, 2.95), (9.20, 2.45)]
    yt, ht = 4.75, 2.10
    yb, hb = 2.30, 1.85

    # fila superior
    add_box(ax, c[0][0], yt, c[0][1], ht, [
        line("Datos etiquetados", 15.5, "bold", BLUE),
        line("pregunta +", 13.5, color=INK),
        line("opción correcta $y$", 13.5, color=INK),
    ], BLUE_F, BLUE, registry=reg)

    add_box(ax, c[1][0], yt, c[1][1], ht, [
        line("Forward del modelo", 15.5, "bold", BLUE),
        line("encoder + cabeza → logits $z$", 13.5, color=INK),
    ], BLUE_F, BLUE, registry=reg)

    add_box(ax, c[2][0], yt, c[2][1], ht, [
        line("Ruido gaussiano", 15, "bold", ORANGE),
        line("en los logits", 15, "bold", ORANGE),
        line("$\\varepsilon \\sim N(0,\\sigma^2)$, media cero", 13.5, color=INK),
        line("$\\sigma$: 1.0 → 0.3 (annealing)", 13.5, color=INK),
    ], ORANGE_F, ORANGE, lw=2.0, registry=reg)

    add_box(ax, c[3][0], yt, c[3][1], ht, [
        line("Muestreo", 15.5, "bold", TEAL),
        line("$\\tilde{p}=\\mathrm{softmax}(z+\\varepsilon)$", 13.5, color=INK),
        line("una opción por candidato", 13.5, color=INK),
        line("varias pasadas = grupo $G$", 13.5, color=INK),
    ], TEAL_F, TEAL, registry=reg)

    for i in range(3):
        x1 = c[i][0] + c[i][1]
        x2 = c[i + 1][0]
        arrow(ax, x1 + 0.03, yt + ht / 2, x2 - 0.03, yt + ht / 2, GRAY)

    # fila inferior (derecha -> izquierda)
    add_box(ax, c[3][0], yb, c[3][1], hb, [
        line("Regla de puntuación", 14.5, "bold", TEAL),
        line("estrictamente propia", 14, "bold", TEAL),
        line("$R=\\log \\tilde{p}(y)$ con suelo −9.21", 13.2, color=INK),
        line("+ 0.75 · spherical$(\\tilde{p}, y)$", 13.2, color=INK),
        line("RPS si es ordinal (score)", 13.2, color=INK),
    ], TEAL_F, TEAL, registry=reg)

    add_box(ax, c[2][0], yb, c[2][1], hb, [
        line("Ventaja dentro del grupo", 15, "bold", TEAL),
        line("$A=(R-\\mathrm{media}_G)/(\\mathrm{desv}_G+\\delta)$", 13.5, color=INK),
        line("estilo GRPO", 13.5, color=INK),
    ], TEAL_F, TEAL, registry=reg)

    add_box(ax, c[1][0], yb, c[1][1], hb, [
        line("REINFORCE con baseline", 14.5, "bold", BLUE),
        line("sube $P(\\mathrm{opción})$ según $A$", 13.2, color=INK),
        line("actualiza la cabeza y el encoder", 13.2, color=INK),
        line("sin cross-entropy supervisada", 13.2, color=INK),
    ], BLUE_F, BLUE, registry=reg)

    # nota columna izquierda inferior
    add_box(ax, c[0][0], yb, c[0][1], hb, [
        line("Al terminar el bucle", 14.5, "bold", GRAY),
        line("pesos congelados", 13.5, color=INK),
        line("→ ajuste de temperatura", 13.5, color=INK),
        line("(paso siguiente)", 13, color=MUTED),
    ], GRAY_F, GRAY, lw=1.5, registry=reg)

    # flechas del bucle
    arrow(ax, c[3][0] + c[3][1] / 2, yt, c[3][0] + c[3][1] / 2, yb + hb, GRAY)
    arrow(ax, c[3][0], yb + hb / 2, c[2][0] + c[2][1], yb + hb / 2, GRAY)
    arrow(ax, c[2][0], yb + hb / 2, c[1][0] + c[1][1], yb + hb / 2, GRAY)
    arrow(ax, c[1][0] + c[1][1] / 2, yb + hb, c[1][0] + c[1][1] / 2, yt, BLUE)
    add_text(ax, c[1][0] + c[1][1] / 2 + 0.12, (yt + yb + hb) / 2, "itera", 12.5,
             color=MUTED, ha="left", registry=reg, style="italic")
    # salida del bucle hacia la caja de cierre
    arrow(ax, c[1][0], yb + hb / 2, c[0][0] + c[0][1], yb + hb / 2, GRAY,
          dashed=True, lw=1.8, ms=13)
    add_text(ax, (c[0][0] + c[0][1] + c[1][0]) / 2, yb + hb / 2 + 0.17, "fin", 12.5,
             color=INK, registry=reg, style="italic")

    # paso post-hoc
    arrow(ax, c[0][0] + c[0][1] / 2, yb, c[0][0] + c[0][1] / 2, 1.95, ORANGE,
          dashed=True, lw=2.0)
    add_box(ax, 0.35, 0.35, 11.30, 1.60, [
        line("Ajuste de temperatura post-hoc (red congelada)", 15.5, "bold", ORANGE),
        line("$\\hat{p}=\\mathrm{softmax}(z/T)$; $T$ se ajusta por cross-entropy sobre datos etiquetados", 14, color=INK),
        line("$T=0.469$ en Laya (arXiv:2609.33843): ECE 0.214 → 0.037", 14, color=INK),
        line("La calibración observada vino de este ajuste post-hoc, no del objetivo RLCD.", 14, "bold", RED),
    ], ORANGE_F, ORANGE, lw=2.2, registry=reg)

    return fig, reg, "rlcd_entrenamiento"


# ================================================================ 3. Flujo
def diagrama_flujo():
    W, H = 12.0, 7.95
    fig, ax = new_fig(W, H)
    reg = []

    def chips_row(y, h, items, fc, ec, tsize=14.5, ssize=13.2):
        """Fila de tarjetas; devuelve los centros x."""
        gap = 0.12
        total = sum(it[0] for it in items)
        x = (W - (total + gap * (len(items) - 1))) / 2
        centers = []
        for w, title, sub in items:
            add_box(ax, x, y, w, h, [
                line(title, tsize, "bold", ec),
                line(sub, ssize, color=INK),
            ], fc, ec, lw=1.6, registry=reg)
            centers.append(x + w / 2)
            x += w + gap
        return centers

    def bus_down(centers, y_source, y_bus, y_target, x_arrow):
        """Colector horizontal: cada tarjeta baja al bus y el bus baja al siguiente paso."""
        for cx in centers:
            ax.plot([cx, cx], [y_source, y_bus], color=GRAY, lw=1.8, zorder=1,
                    solid_capstyle="butt")
        ax.plot([min(centers), max(centers)], [y_bus, y_bus], color=GRAY, lw=1.8,
                zorder=1, solid_capstyle="butt")
        arrow(ax, x_arrow, y_bus, x_arrow, y_target, GRAY, ms=13)

    # R1 datasets
    y1, h1 = 7.05, 0.62
    c1 = chips_row(y1, h1, [
        (2.10, "banking77", "n = 77"),
        (2.10, "clinc150", "n = 151"),
        (1.90, "sst5", "n = 5 (ordinal)"),
        (2.72, "typed-decisions", "n = 2, 4, 5"),
        (2.00, "WANLI", "n = 3"),
    ], BLUE_F, BLUE, tsize=14.5, ssize=13)

    # R2 adaptadores
    y2, h2 = 5.94, 0.62
    bus_down(c1, y1, 6.86, y2 + h2, x_arrow=6.0)
    add_box(ax, 0.35, y2, 11.30, h2, [
        line("Adaptadores por dataset · se guarda la distribución completa $p$, no solo la opción ganadora", 14.5, color=INK),
    ], TEAL_F, TEAL, lw=1.6, registry=reg)

    # R3 modelos
    y3, h3 = 5.02, 0.62
    arrow(ax, W / 2, y2, W / 2, y3 + h3, GRAY, ms=13)
    c3 = chips_row(y3, h3, [
        (2.05, "laya (none)", "421 M · referencia"),
        (2.60, "laya/typed-decisions", "421 M · afinada"),
        (2.20, "laya/multilingual", "322 M · multilingüe"),
        (1.80, "kev-0.8b", "0.8 B"),
        (2.17, "Qwen3.5-0.8B-Base", "0.8 B · control crudo"),
    ], BLUE_F, BLUE, tsize=14, ssize=12.8)

    # R4 p y definiciones
    y4, h4 = 3.78, 0.75
    bus_down(c3, y3, 4.83, y4 + h4, x_arrow=2.95)
    add_box(ax, 0.35, y4, 5.20, h4, [
        line("65.185 distribuciones $p$ · 23 grupos", 14.5, "bold", BLUE),
        line("5 modelos × 5 datasets = 25 combinaciones; 23 medidas", 12.8, color=MUTED),
    ], WHITE, BLUE, lw=1.6, registry=reg)
    add_box(ax, 5.95, y4, 5.70, h4, [
        line("4 definiciones sobre la misma $p$", 14.5, "bold", TEAL),
        line("Jev · entropía · $p_{\\max}$ · margen  (+ conf_score solo en sst5)", 13.2, color=INK),
    ], TEAL_F, TEAL, lw=1.6, registry=reg)
    arrow(ax, 5.55, y4 + h4 / 2, 5.95, y4 + h4 / 2, GRAY, ms=13)

    # R5 cross-fitting
    y5, h5 = 2.73, 0.75
    arrow(ax, 8.80, y4, 8.80, y5 + h5, GRAY, ms=13)
    add_box(ax, 0.35, y5, 11.30, h5, [
        line("Cross-fitting $K=5$ · semilla 20261008 · fold = sha256(\"20261008:id\") mod 5", 14.5, "bold", TEAL),
        line("umbral ajustado en 4 folds y evaluado en el restante; cada ítem se prueba una sola vez", 12.8, color=MUTED),
    ], TEAL_F, TEAL, lw=1.6, registry=reg)

    # R6 umbral y portes
    y6, h6 = 1.68, 0.75
    arrow(ax, 3.20, y5, 3.20, y6 + h6, GRAY, ms=13)
    add_box(ax, 0.35, y6, 5.70, h6, [
        line("Ajuste del umbral $\\tau_A$", 14.5, "bold", ORANGE),
        line("$q \\in \\{0.80, 0.50, 0.95\\}$ (0.80 principal) · $\\tau=\\min\\{\\tau: \\mathrm{cob}(\\tau)\\leq q\\}$", 12.6, color=INK),
    ], ORANGE_F, ORANGE, lw=1.6, registry=reg)
    add_box(ax, 6.45, y6, 5.20, h6, [
        line("Dos portes por celda", 14.5, "bold", ORANGE),
        line("directo: $\\tau_B=\\tau_A$  ·  con mapa: $\\tau_B=\\psi(\\tau_A)$", 12.8, color=INK),
    ], ORANGE_F, ORANGE, lw=1.6, registry=reg)
    arrow(ax, 6.05, y6 + h6 / 2, 6.45, y6 + h6 / 2, GRAY, ms=13)

    # R7 resultado
    y7, h7 = 0.30, 1.08
    arrow(ax, 9.05, y6, 9.05, y7 + h7, GRAY, ms=13)
    add_box(ax, 0.35, y7, 11.30, h7, [
        line("Matriz de transferencia", 15.5, "bold", RED),
        line("$\\Delta(A\\to B)=q-\\mathrm{cobertura}_B(\\tau_A)$ · bootstrap $B=2000$ · BH-FDR $\\alpha=0.05$ · niveles raw / L0 / L1", 13.8, color=INK),
        line("3.564 celdas (results/matrix/) + crudos con row_hash (results/crudos/)", 13.2, color=MUTED),
    ], RED_F, RED, lw=2.0, registry=reg)

    return fig, reg, "flujo_medicion"


# ================================================================ 4. Misma p
def diagrama_misma_p():
    W, H = 12.0, 6.3
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    fig.patch.set_facecolor("white")
    reg = []

    p = (0.0118, 0.4629, 0.5253)
    n = 3
    ps = sorted(p)
    Hp = -sum(x * math.log(x) for x in p)
    vals = {
        "jev": (n * max(p) - 1) / (n - 1),
        "ent": 1 - Hp / math.log(n),
        "max": max(p),
        "mar": ps[-1] - ps[-2],
    }
    expected = {"jev": 0.288, "ent": 0.320, "max": 0.525, "mar": 0.062}
    for k, v in vals.items():
        assert abs(round(v, 3) - expected[k]) < 1e-9, (k, v, expected[k])

    # encabezado con la distribucion
    t = fig.text(0.045, 0.915, "Misma distribución p  ·  n = 3", fontsize=19,
                 fontweight="bold", color=INK, ha="left", va="center")
    reg.append({"text": t, "patch": None, "rect": None, "kind": "free"})
    t = fig.text(0.045, 0.835, "p = (0.0118, 0.4629, 0.5253)", fontsize=20,
                 color=INK, ha="left", va="center")
    reg.append({"text": t, "patch": None, "rect": None, "kind": "free"})

    ax = fig.add_axes([0.345, 0.17, 0.615, 0.60])
    ax.set_facecolor("white")

    labels = [
        "Jev\n$C_{\\mathrm{Jev}}=(n\\,p_{\\max}-1)/(n-1)$",
        "Entropía\n$C_{\\mathrm{ent}}=1-H(p)/\\ln n$",
        "Prob. ganadora\n$C_{\\max}=p_{\\max}$",
        "Margen\n$C_{\\mathrm{mar}}=p_{(1)}-p_{(2)}$",
    ]
    keys = ["mar", "max", "ent", "jev"][::-1]  # de abajo a arriba: jev, ent, max, mar
    keys = ["jev", "ent", "max", "mar"]  # y=3 -> 0
    colors = [BLUE, TEAL, ORANGE, RED]
    fills = [BLUE, TEAL, ORANGE, RED]
    ypos = [3, 2, 1, 0]

    bar_texts = []
    for y, k, lab, col in zip(ypos, keys, labels, colors):
        v = vals[k]
        ax.barh(y, v, height=0.52, color=col, edgecolor="none", zorder=3)
        bar_texts.append(ax.text(v + 0.018, y, f"{v:.3f}", va="center", ha="left",
                fontsize=21, fontweight="bold", color=col, zorder=4))

    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=17.5, color=INK, linespacing=1.35)
    ax.tick_params(axis="y", length=0, pad=14)
    ax.set_xlim(0, 1.14)
    ax.set_ylim(-0.62, 3.62)
    ax.set_xticks([0, 0.25, 0.50, 0.75, 1.00])
    ax.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=15, color=MUTED)
    ax.tick_params(axis="x", length=4, color=MUTED, pad=6)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#9CA3AF")
    ax.spines["bottom"].set_linewidth(1.2)
    ax.grid(axis="x", color="#E5E7EB", linewidth=1.0, zorder=0)
    ax.set_axisbelow(True)
    fig.canvas.draw()
    for t in list(ax.get_yticklabels()) + list(ax.get_xticklabels()) + bar_texts:
        reg.append({"text": t, "patch": None, "rect": None, "kind": "free"})

    t = fig.text(0.045, 0.055,
                 "La misma distribución p produce cuatro números distintos según la definición.",
                 fontsize=15, color=MUTED, ha="left", va="center")
    reg.append({"text": t, "patch": None, "rect": None, "kind": "free"})

    return fig, reg, "misma_p_distintas_confianzas"


# ================================================================ main
def main():
    all_problems = []
    for fn in (diagrama_arquitectura, diagrama_rlcd, diagrama_flujo, diagrama_misma_p):
        fig, reg, name = fn()
        probs = verify(fig, reg, name)
        all_problems.extend(probs)
        png, svg = save(fig, name)
        plt.close(fig)
        print(f"OK {name}: {png} ({os.path.getsize(png)} B), {svg} ({os.path.getsize(svg)} B)")
        if probs:
            for p in probs:
                print("  WARN", p)
    if all_problems:
        print(f"\n{len(all_problems)} problema(s) de maquetacion")
        sys.exit(1)
    print("\nSin problemas de maquetacion detectados.")


if __name__ == "__main__":
    main()