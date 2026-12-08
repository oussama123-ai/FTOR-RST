#!/usr/bin/env python3
"""Fill paper/values.txt from real prediction files. Nothing is invented: keys without data stay empty.

Expected files in the folder (columns infant_id,y_true,y_pred; same frames, same order):
  SVM.csv MLP.csv LSTM.csv RF.csv Transformer.csv ARMOUR.csv Reza.csv RSTAMFT.csv FTOR.csv

Usage (from the repository root):
  python code/fill_values.py preds          # reads preds/*.csv, updates paper/values.txt
  python code/values_to_tex.py              # writes paper/values.tex
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigorous_eval import cluster_bootstrap_ci, paired_cluster_bootstrap  # noqa: E402

VALUES = os.path.join(HERE, "..", "paper", "values.txt")
METHODS = ["SVM", "MLP", "LSTM", "RF", "Transformer", "ARMOUR", "Reza", "RSTAMFT", "FTOR"]

folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "preds")
dfs = {n: pd.read_csv(os.path.join(folder, f"{n}.csv")) for n in METHODS
       if os.path.exists(os.path.join(folder, f"{n}.csv"))}
if not dfs:
    sys.exit(f"No prediction files found in {folder!r} (expected e.g. FTOR.csv, RSTAMFT.csv ...).")

vals = {}
K = int(max(d.y_true.max() for d in dfs.values())) + 1
for n, d in dfs.items():
    r = cluster_bootstrap_ci(d, K)
    k = n.lower()
    vals[f"ci_{k}"] = f"[{100*r['acc'][1]:.1f}, {100*r['acc'][2]:.1f}]"
    vals[f"qwk_{k}"] = f"{r['qwk'][0]:.2f}"
if "FTOR" in dfs and "RSTAMFT" in dfs:
    d, lo, hi, p = paired_cluster_bootstrap(dfs["FTOR"], dfs["RSTAMFT"], K, "ord_mae")
    pstr = "p<0.001" if p < 0.001 else f"p={p:.3f}"
    vals["paired_mae_ftor_vs_rstamft"] = f"{d:+.3f} (95\\% CI [{lo:+.3f}, {hi:+.3f}], ${pstr}$)"

lines = open(VALUES, encoding="utf-8").read().splitlines()
out = [f"{l.split('=')[0]}={vals[l.split('=')[0]]}"
       if ("=" in l and not l.startswith("#") and l.split("=")[0] in vals) else l
       for l in lines]
open(VALUES, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("filled:", sorted(vals))
