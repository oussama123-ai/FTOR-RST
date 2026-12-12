#!/usr/bin/env python3
"""Read the plotted numbers back out of the vector figures and compare them with the manuscript.

It answers: is what the figure shows what the caption, the tables and the text say?
  Fig. 4(b): n, bias, SD and limits recomputed from the plotted points vs the printed ones
  Fig. 4(c): plotted markers vs their printed labels
  Fig. 4(d): plotted stability and MAE at 30% missing vs Table II
  Fig. 3   : signature of a hand-drawn curve (exact plateau, constant noise-free line)

Layout-specific: written for the figures produced by the authors' plotting script (matplotlib PDF, four panels).
Usage (repo root):  python code/audit_figures.py [paper/main.tex] [paper/figures]
"""
import os
import re
import sys

import numpy as np

try:
    import pymupdf as fitz
except ImportError:  # older name
    import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from audit_manuscript import num, rows  # noqa: E402

bad = 0


def report(ok, msg, level="ERROR"):
    global bad
    if not ok:
        bad += 1
    print(f"[{'ok   ' if ok else level}] {msg}")


def fit(words, wanted, key):
    """Linear pixel->value map from tick labels `wanted` = {text: value}."""
    px, vv = [], []
    for w in words:
        if w[4] in wanted:
            px.append(key(w)); vv.append(wanted[w[4]])
    return np.polyfit(px, vv, 1)


def fig7(tex, path):
    pg = fitz.open(path)[0]
    W, H = pg.rect.width, pg.rect.height
    words, dr = pg.get_text("words"), pg.get_drawings()
    cy = lambda w: (w[1] + w[3]) / 2
    cx = lambda w: (w[0] + w[2]) / 2

    # ---- (b) Bland-Altman ------------------------------------------------------------------
    right_top = [w for w in words if w[0] > W * 0.52 and w[1] < H * 0.5]
    ylab = sorted([w for w in right_top if w[0] < 510 and w[4] in ("0.6", "0.4", "0.2", "0.0")], key=lambda w: w[1])
    Ay = np.polyfit([cy(w) for w in ylab], [0.6, 0.4, 0.2, 0.0, -0.2, -0.4, -0.6][:len(ylab)], 1)
    dots = {}
    for x in dr:
        r = x["rect"]
        if r.x0 > W * 0.52 and r.y0 < H * 0.5 and x["type"] == "f" and 4.5 < r.width < 6.5 and x.get("fill") and x["fill"][0] > 0.5 and x["fill"][1] < 0.4:
            dots.setdefault(tuple(round(c, 2) for c in x["fill"]), []).append(r)
    rects = max(dots.values(), key=len)
    ys = np.array([np.polyval(Ay, (r.y0 + r.y1) / 2) for r in rects])
    n, bias, sd = len(ys), ys.mean(), ys.std(ddof=1)
    cap = re.search(r"Bland--Altman plot at segment level \(\$n=(\d+)\$ test segments; bias ([\d.]+), SD ([\d.]+)\)", tex)
    print(f"Fig. 4(b): plotted points n={n}, bias={bias:.3f}, SD={sd:.3f}, limits {bias+1.96*sd:+.2f}/{bias-1.96*sd:+.2f}")
    if cap:
        cn, cb, cs = int(cap.group(1)), float(cap.group(2)), float(cap.group(3))
        report(n == cn, f"Fig. 4(b) number of points {n} vs caption n={cn}")
        report(abs(bias - cb) <= 0.004 and abs(sd - cs) <= 0.006,
               f"Fig. 4(b) plotted bias/SD {bias:.3f}/{sd:.3f} vs caption and legend {cb}/{cs} (the printed statistics are not those of the plotted points)")

    # ---- (d) stability and MAE ----------------------------------------------------------------
    bot = [w for w in words if w[0] > W * 0.52 and w[1] > H * 0.55]
    left = sorted([w for w in bot if w[0] < 515 and w[4] in ("0", "20", "40", "60", "80", "100", "120")], key=lambda w: -w[1])
    Al = np.polyfit([cy(w) for w in left], [0, 20, 40, 60, 80, 100, 120], 1)
    rgt = sorted([w for w in bot if 895 < w[0] < 915 and w[4] in ("0.0", "0.2", "0.4", "0.6", "0.8", "1.0")], key=lambda w: -w[1])
    Ar = np.polyfit([cy(w) for w in rgt], [0, .2, .4, .6, .8, 1.0], 1)
    bars = [x for x in dr if x["rect"].x0 > W * 0.52 and x["rect"].y0 > H * 0.55 and x["type"] in ("f", "fs") and x["rect"].width > 25
            and x["rect"].height > 3 and x.get("fill") and x["fill"] != (1.0, 1.0, 1.0) and x["rect"].x1 < 900]
    byc = {}
    for b in bars:
        byc.setdefault(tuple(round(c, 2) for c in b["fill"]), []).append(b["rect"])
    series = {}
    for col, rs in byc.items():
        rs = sorted(rs, key=lambda r: r.x0)
        series["blue" if col[2] > col[0] else "red"] = [float(np.polyval(Al, r.y0)) for r in rs]
    mk = {}
    for x in dr:
        r = x["rect"]
        if r.x0 > W * 0.52 and r.y0 > H * 0.55 and 5 < r.width < 9 and r.height < 9 and x.get("fill") and r.x1 < 900 and r.y0 < H * 0.9:
            mk.setdefault(tuple(round(c, 2) for c in x["fill"]), []).append(r)
    mae = {("orange" if c[0] > c[1] else "green"): [round(float(np.polyval(Ar, (r.y0 + r.y1) / 2)), 3) for r in sorted(rs, key=lambda r: r.x0)][:5] for c, rs in mk.items()}
    T2 = rows(tex, "tab:miss")
    amft = next(r for r in T2 if r[0].startswith("RST-AMFT")); ftor = next(r for r in T2 if r[0].startswith("FTOR")); cls = next(r for r in T2 if r[0].startswith("Classical"))
    print(f"Fig. 4(d): stability RST-AMFT series {[round(v,1) for v in series['blue']]}  FTOR-RST series {[round(v,1) for v in series['red']]}")
    print(f"           MAE RST-AMFT {mae.get('orange')}  MAE FTOR-RST {mae.get('green')}   (conditions: clean, 10%, 30%, noisy physio, noisy facial)")
    report(abs(series["red"][2] - num(ftor[4])) <= 0.6, f"Fig. 4(d) FTOR-RST stability at 30% = {series['red'][2]:.1f} vs Table II {ftor[4]}")
    report(abs(series["blue"][2] - num(amft[4])) <= 0.6,
           f"Fig. 4(d) 'RST-AMFT' stability at 30% = {series['blue'][2]:.1f} vs Table II RST-AMFT {amft[4]} (classical RST: {cls[4]}): the bars look like the classical-RST series")
    if "orange" in mae and "green" in mae:
        report(abs(mae["orange"][2] - num(amft[3])) <= 0.025, f"Fig. 4(d) RST-AMFT MAE at 30% = {mae['orange'][2]} vs Table II {amft[3]}")
        report(abs(mae["green"][2] - num(ftor[3])) <= 0.025, f"Fig. 4(d) FTOR-RST MAE at 30% = {mae['green'][2]} vs Table II {ftor[3]}")

    # ---- (c) markers vs printed labels ---------------------------------------------------------------
    ylab = sorted([w for w in words if w[0] < 75 and w[1] > H * 0.55 and w[4] in ("84", "86", "88", "90", "92", "94", "96", "98", "100")], key=lambda w: -w[1])
    Ac = np.polyfit([cy(w) for w in ylab], [84, 86, 88, 90, 92, 94, 96, 98, 100], 1)
    cm = {}
    for x in dr:
        r = x["rect"]
        if r.x1 < W * 0.5 and r.y0 > H * 0.55 and 6.5 < r.width < 7.5 and x.get("fill"):
            cm.setdefault(tuple(round(c, 2) for c in x["fill"]), []).append(r)
    for c, rs in cm.items():
        vals = [round(float(np.polyval(Ac, (r.y0 + r.y1) / 2)), 1) for r in sorted(rs, key=lambda r: r.x0)][-6:] if len(rs) > 6 else [round(float(np.polyval(Ac, (r.y0 + r.y1) / 2)), 1) for r in sorted(rs, key=lambda r: r.x0)]
        vals = [v for v in vals if v > 86.5]
        print(f"Fig. 4(c): {'FTOR-RST' if c[0] > c[2] else 'RST-AMFT'} markers {vals}")
        if c[0] <= c[2]:
            report(any(abs(v - num(amft[1])) <= 0.15 for v in vals), f"Fig. 4(c) RST-AMFT at 30% ({num(amft[1])}) is among the plotted markers")
        else:
            report(any(abs(v - num(ftor[1])) <= 0.15 for v in vals), f"Fig. 4(c) FTOR-RST at 30% ({num(ftor[1])}) is among the plotted markers")


def fig3(path):
    pg = fitz.open(path)[0]
    W, H = pg.rect.width, pg.rect.height
    words, dr = pg.get_text("words"), pg.get_drawings()
    xl = [w for w in words if w[1] > H * 0.9 and w[4] in ("0", "10", "20", "30", "40", "50")]
    Ax = np.polyfit([(w[0] + w[2]) / 2 for w in xl], [float(w[4]) for w in xl], 1)
    yl = sorted([w for w in words if w[0] < 80 and w[4] in ("0.6", "0.5", "0.4", "0.3", "0.2", "0.1", "0.0")], key=lambda w: w[1])
    Ay = np.polyfit([(w[1] + w[3]) / 2 for w in yl], [0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0, -0.1][:len(yl)], 1)
    flags = []
    for x in dr:
        segs = [i for i in x["items"] if i[0] == "l"]
        if x["type"] == "s" and len(segs) >= 40:
            P = np.array([p for it in segs for p in (it[1], it[2])])
            xs, ys = np.polyval(Ax, P[:, 0]), np.polyval(Ay, P[:, 1])
            o = np.argsort(xs); xs, ys = xs[o], ys[o]
            plateau = ys[(xs >= 24) & (xs <= 28)]
            calm = ys[(xs >= 0) & (xs <= 18)]
            if np.ptp(plateau) < 0.002 or calm.std() < 0.0005:
                flags.append("exactly constant segment (plateau %.3f)" % plateau.mean() if np.ptp(plateau) < 0.002 else "noise-free line at %.3f" % calm.mean())
    report(not flags, "Fig. 3 curves look like measured model output (no exact plateaus or noise-free lines)" if not flags else
           f"Fig. 3 has {len(flags)} curve(s) with the signature of hand-drawn data: {'; '.join(flags)}. If the curves are not exported attention weights of the model, the caption must say 'schematic'")


if __name__ == "__main__":
    tex_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "paper", "main.tex")
    figdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "paper", "figures")
    tex = open(tex_path, encoding="utf-8").read()
    fig7(tex, os.path.join(figdir, "fig7_clinical_robustness.pdf"))
    fig3(os.path.join(figdir, "fig3_adaptive_weights.pdf"))
    print(f"\n{bad} problem(s) found." if bad else "\nFigures agree with the manuscript.")
    sys.exit(1 if bad else 0)
