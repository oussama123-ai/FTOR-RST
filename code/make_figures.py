#!/usr/bin/env python3
"""Regenerate Fig. 3 and Fig. 4 of paper/main.tex from real data. Nothing is typed in: every number printed in a
title, legend or label is computed from the files below, so figure, caption and tables cannot drift apart again.

Inputs (repo root)
  figure_data/segments_test.csv    segment_id,nfcs,comfort,nips,model_rstamft,model_ftor      scores on the 0-10 scale, TEST segments only
  figure_data/rule_stability.csv   condition,method,stability_pct     conditions: clean miss10 miss30 noisy_physio noisy_facial; methods: RSTAMFT FTOR
  figure_data/weights_segment.csv  frame,facial,eye,physio,audio,rel_physio      exported from the model for ONE test segment
  preds/<cond>/<Method>.csv        infant_id,y_true,y_pred   (clean = preds/ itself; miss10..miss50, noisy_physio, noisy_facial = sub-folders)

Definitions used (state them in the caption): agreement = quadratic-weighted kappa on scores rounded to integers 0-10, and
ICC(2,1) (two-way random, absolute agreement); "Manual average" = mean of the three clinical scales; Bland-Altman of the model
(FTOR-RST) against that mean, limits = bias +/- 1.96 SD.

Usage:  python code/make_figures.py fig4 [--expect-segments 54]      writes paper/figures/fig7_clinical_robustness.pdf
        python code/make_figures.py fig3 [--rel-scale 0.28]          writes paper/figures/fig3_adaptive_weights.pdf
Add --preview to draw what is available (output name gets _PREVIEW and panels without data say so).
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "paper", "figures")
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
BLUE, RED, ORANGE, GREEN = "#3a7bbf", "#c13a3a", "#c98a1a", "#2e9a52"
COND = [("clean", "Clean"), ("miss10", "10%\nmiss"), ("miss30", "30%\nmiss"), ("noisy_physio", "Noisy\nphysio"), ("noisy_facial", "Noisy\nfacial")]
RATES = [0, 10, 20, 30, 40, 50]
missing = []


def need(path):
    p = os.path.join(ROOT, path)
    if os.path.exists(p):
        return p
    missing.append(path)
    return None


def icc21(a, b):
    X = np.c_[a, b].astype(float); n, k = X.shape
    gm = X.mean(); msr = k * ((X.mean(1) - gm) ** 2).sum() / (n - 1); msc = n * ((X.mean(0) - gm) ** 2).sum() / (k - 1)
    sse = ((X - X.mean(1, keepdims=True) - X.mean(0) + gm) ** 2).sum(); mse = sse / ((n - 1) * (k - 1))
    return (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)


def pred_dir(cond):
    return os.path.join(ROOT, "preds") if cond in ("clean", "miss0") else os.path.join(ROOT, "preds", cond)


def read_pred(cond, method):
    p = os.path.join(pred_dir(cond), f"{method}.csv")
    if not os.path.exists(p):
        missing.append(os.path.relpath(p, ROOT)); return None
    return pd.read_csv(p)


def placeholder(ax, title, what):
    ax.axis("off"); ax.set_title(title, fontsize=9, fontweight="bold")
    ax.text(0.5, 0.5, f"PREVIEW: data missing\n({what})", ha="center", va="center", color="#b00", transform=ax.transAxes)


def fig4(args):
    seg_p, st_p = need("figure_data/segments_test.csv"), need("figure_data/rule_stability.csv")
    fig, axs = plt.subplots(2, 2, figsize=(14, 9.5))
    summary = {}
    # ---- (a) and (b): clinical agreement on the TEST segments --------------------------------------
    if seg_p:
        s = pd.read_csv(seg_p)
        if len(s) != args.expect_segments:
            sys.exit(f"{seg_p}: {len(s)} segments, expected {args.expect_segments} (the test set). Use test segments only.")
        s["clin"] = s[["nfcs", "comfort", "nips"]].mean(axis=1)
        groups = [("NFCS", s.nfcs), ("COMFORT", s.comfort), ("NIPS", s.nips), ("Manual\nAverage", s.clin)]
        ax, w = axs[0, 0], 0.2
        for j, (m, lab, col) in enumerate([("model_rstamft", "RST-AMFT", BLUE), ("model_ftor", "FTOR-RST", RED)]):
            kap = [cohen_kappa_score(np.rint(g).astype(int), np.rint(s[m]).astype(int), weights="quadratic", labels=list(range(11))) for _, g in groups]
            icc = [icc21(g, s[m]) for _, g in groups]
            ax.bar(np.arange(4) + (j - 1.5) * w, kap, w, color=col, label=f"$\\kappa_w$ {lab}")
            ax.bar(np.arange(4) + (j + 0.5) * w, icc, w, color=col, alpha=0.5, label=f"ICC {lab}")
            summary[f"kappa_w {lab}"] = dict(zip([g.replace(chr(10), ' ') for g, _ in groups], np.round(kap, 3)))
            summary[f"ICC {lab}"] = dict(zip([g.replace(chr(10), ' ') for g, _ in groups], np.round(icc, 3)))
        ax.set_xticks(range(4)); ax.set_xticklabels([g for g, _ in groups]); ax.set_ylabel("Agreement with clinical scale")
        ax.axhline(0.81, color="green", ls="--", lw=1, label="'almost perfect' threshold 0.81"); ax.legend(fontsize=7, loc="lower right")
        ax.set_title("(a) Agreement with clinical assessments (test segments)", fontweight="bold")
        d = s.model_ftor - s.clin; x = (s.model_ftor + s.clin) / 2
        bias, sd = d.mean(), d.std(ddof=1)
        ax = axs[0, 1]; ax.scatter(x, d, s=14, color="#a04040", alpha=0.7)
        ax.axhline(bias, color="darkred", label=f"Bias = {bias:.3f}")
        for sg, ls in ((1, "--"), (-1, "--")):
            ax.axhline(bias + sg * 1.96 * sd, color="#3a6ea5", ls=ls, lw=1, label=f"{'+' if sg > 0 else '-'}1.96 SD = {bias + sg * 1.96 * sd:+.2f}")
        ax.set_xlabel("Mean of clinical and model scores"); ax.set_ylabel("Difference (model - clinical)"); ax.legend(fontsize=7, loc="upper right")
        ax.set_title(f"(b) Bland-Altman (n={len(s)} test segments; bias={bias:.3f}, SD={sd:.3f})", fontweight="bold")
        summary["Bland-Altman"] = dict(n=len(s), bias=round(bias, 3), sd=round(sd, 3), lo=round(bias - 1.96 * sd, 2), hi=round(bias + 1.96 * sd, 2))
    else:
        placeholder(axs[0, 0], "(a) Agreement", "figure_data/segments_test.csv"); placeholder(axs[0, 1], "(b) Bland-Altman", "figure_data/segments_test.csv")
    # ---- (c) accuracy vs missing rate ---------------------------------------------------------------
    ax = axs[1, 0]; acc = {}
    for m, lab, col, mk in (("FTOR", "FTOR-RST (ours)", RED, "s-"), ("RSTAMFT", "RST-AMFT (prior work)", BLUE, "o--")):
        v = []
        for r in RATES:
            df = read_pred("clean" if r == 0 else f"miss{r}", m)
            v.append(np.nan if df is None else 100 * (df.y_true == df.y_pred).mean())
        acc[m] = v; ax.plot(RATES, v, mk, color=col, label=lab, lw=2)
        for r, a in zip(RATES, v):
            if not np.isnan(a):
                ax.annotate(f"{a:.1f}", (r, a), textcoords="offset points", xytext=(0, 6 if m == "FTOR" else -12), ha="center", fontsize=7, color=col)
    ax.set_xlabel("Missing modality rate (%)"); ax.set_ylabel("Frame-level accuracy (%)"); ax.legend(fontsize=8)
    ax.set_title("(c) Robustness to missing modalities", fontweight="bold"); summary["accuracy"] = {k: np.round(v, 1).tolist() for k, v in acc.items()}
    # ---- (d) stability (rule bootstrap) and ordinal MAE ----------------------------------------------
    ax = axs[1, 1]
    if st_p:
        st = pd.read_csv(st_p).set_index(["condition", "method"]).stability_pct
        ax2 = ax.twinx(); ax2.spines["right"].set_visible(True); ax2.set_ylim(0, 1); ax2.set_ylabel("Ordinal MAE")
        for j, (m, lab, col, mcol, mk) in enumerate([("RSTAMFT", "RST-AMFT", BLUE, ORANGE, "o--"), ("FTOR", "FTOR-RST", RED, GREEN, "s-")]):
            xs = np.arange(len(COND)) + (j - 0.5) * 0.38
            ax.bar(xs, [st.get((c, m), np.nan) for c, _ in COND], 0.38, color=col, label=f"Stab. {lab}")
            mae = []
            for c, _ in COND:
                df = read_pred(c, m); mae.append(np.nan if df is None else (df.y_true - df.y_pred).abs().mean())
            ax2.plot(xs, mae, mk, color=mcol, label=f"MAE {lab}"); summary[f"MAE {lab}"] = np.round(mae, 3).tolist()
        ax.set_xticks(range(len(COND))); ax.set_xticklabels([l for _, l in COND]); ax.set_ylim(0, 100); ax.set_ylabel("Rule bootstrap stability (%)")
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.18))
        ax.set_title("(d) Rule stability and ordinal MAE (bootstrap, 10 resamples)", fontweight="bold")
    else:
        placeholder(ax, "(d) Rule stability and ordinal MAE", "figure_data/rule_stability.csv")
    finish(fig, "fig7_clinical_robustness", args, summary)


def fig3(args):
    p = need("figure_data/weights_segment.csv")
    if not p:
        finish(None, "fig3_adaptive_weights", args, {})
    w = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for col, lab, c, ls in (("facial", "Facial weight", "#a01c1c", "-"), ("eye", "Eye-tracking weight", "#2f6fa8", "--"), ("physio", "Physiological weight", "#2e8b4f", "-"), ("audio", "Audio weight", "#7a4fa8", ":")):
        ax.plot(w.frame, w[col], ls, color=c, lw=2, label=lab)
    ax.plot(w.frame, w.rel_physio * args.rel_scale, "-.", color="#555", lw=1.8, label=f"REL(physio) x {args.rel_scale} [FTOR reliability]")
    ax.set_xlabel("Time (frames)"); ax.set_ylabel("Modality weight / REL score"); ax.legend(fontsize=8, loc="upper right")
    ax.set_title("Modality weights over one test segment (exported from the model)", fontweight="bold")
    finish(fig, "fig3_adaptive_weights", args, {"frames": len(w)})


def finish(fig, name, args, summary):
    if missing and not args.preview:
        sys.exit("Missing inputs (nothing written; use --preview to see the other panels):\n  " + "\n  ".join(sorted(set(missing))))
    if fig is None:
        sys.exit("Missing inputs:\n  " + "\n  ".join(sorted(set(missing))))
    fig.tight_layout()
    out = os.path.join(OUT, name + ("_PREVIEW" if missing else "") + ".pdf")
    os.makedirs(OUT, exist_ok=True); fig.savefig(out); print("wrote", os.path.relpath(out, ROOT))
    print("\nNumbers computed for the caption and the text:")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", choices=["fig3", "fig4"])
    ap.add_argument("--expect-segments", type=int, default=54)
    ap.add_argument("--rel-scale", type=float, default=0.28)
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    (fig3 if a.which == "fig3" else fig4)(a)
