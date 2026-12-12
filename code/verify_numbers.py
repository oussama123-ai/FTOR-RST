#!/usr/bin/env python3
"""Check the numbers of Tables I and II in paper/main.tex against YOUR prediction files.

This is the step that turns "internally consistent" (audit_manuscript.py) into "true":
every accuracy, interval, weighted kappa and ordinal MAE is recomputed with the infant-level cluster
bootstrap of rigorous_eval.py and compared with what the manuscript prints.

Layout (columns infant_id,y_true,y_pred; same frames, same order for all methods):
  preds/<Method>.csv          clean data       SVM MLP LSTM RF Transformer ARMOUR Reza RSTAMFT FTOR
  preds/miss30/<Method>.csv   30% missing      Classical RSTAMFT FTOR

Usage (repo root):  python code/verify_numbers.py [preds] [paper/main.tex] [--boot 5000]
Exit code 1 if anything differs by more than the rounding tolerance.
"""
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from audit_manuscript import ci, num, rows  # noqa: E402
from rigorous_eval import cluster_bootstrap_ci, paired_cluster_bootstrap  # noqa: E402

FILE = {"SVM": "SVM", "MLP": "MLP", "LSTM": "LSTM", "Random forest": "RF", "Transformer": "Transformer",
        "ARMOUR": "ARMOUR", "Reza": "Reza", "RST-AMFT": "RSTAMFT", "FTOR-RST": "FTOR", "Classical RST": "Classical"}
bad = 0


def line(tag, what, printed, computed, tol):
    global bad
    ok = printed is not None and abs(printed - computed) <= tol
    bad += 0 if ok else 1
    print(f"  [{'ok ' if ok else 'DIFF'}] {tag:<14} {what:<8} manuscript {printed}  computed {computed:.3f}")


def table(tex, label, folder, K, B, has_kappa):
    for r in rows(tex, label):
        key = next((v for k, v in FILE.items() if r[0].startswith(k)), None)
        path = os.path.join(folder, f"{key}.csv")
        if key is None or not os.path.exists(path):
            print(f"  [skip] {r[0]}: {path} not found")
            continue
        res = cluster_bootstrap_ci(pd.read_csv(path), K, B=B)
        lo_hi = ci(r[2])
        line(r[0], "acc", num(r[1]), 100 * res["acc"][0], 0.06)
        line(r[0], "CI lo", lo_hi[0], 100 * res["acc"][1], 0.15)
        line(r[0], "CI hi", lo_hi[1], 100 * res["acc"][2], 0.15)
        if has_kappa:
            line(r[0], "kappa_w", num(r[3]), res["qwk"][0], 0.0006)
            line(r[0], "MAE", num(r[4]), res["ord_mae"][0], 0.006)
        else:
            line(r[0], "MAE", num(r[3]), res["ord_mae"][0], 0.006)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    B = int(sys.argv[sys.argv.index("--boot") + 1]) if "--boot" in sys.argv else 5000
    if "--boot" in sys.argv:
        args.remove(sys.argv[sys.argv.index("--boot") + 1])
    folder = args[0] if args else os.path.join(HERE, "..", "preds")
    tex = open(args[1] if len(args) > 1 else os.path.join(HERE, "..", "paper", "main.tex"), encoding="utf-8").read()
    K = 6
    print("Table I (clean data)")
    table(tex, "tab:main", folder, K, B, True)
    if os.path.isdir(os.path.join(folder, "miss30")):
        print("Table II (30% missing frames)")
        table(tex, "tab:miss", os.path.join(folder, "miss30"), K, B, False)
        a, b = (os.path.join(folder, "miss30", f"{m}.csv") for m in ("FTOR", "RSTAMFT"))
        if os.path.exists(a) and os.path.exists(b):
            d = paired_cluster_bootstrap(pd.read_csv(a), pd.read_csv(b), K, "ord_mae", B=B)
            m = re.search(r"paired infant-level comparison is \$(-?[\d.]+)\$ \(95\\% CI \$\[(-?[\d.]+), (-?[\d.]+)\]\$", tex)
            print("Paired ordinal MAE, FTOR-RST minus RST-AMFT, 30% missing")
            if m:
                for name, printed, comp in zip(("diff", "CI lo", "CI hi"), m.groups(), d[:3]):
                    line("paired", name, float(printed), comp, 0.006)
    msg = f"{bad} value(s) differ." if bad else "All compared values match."
    print("\n" + msg)
    import datetime
    os.makedirs(os.path.join(HERE, "..", "docs"), exist_ok=True)
    open(os.path.join(HERE, "..", "docs", "verify_numbers_log.txt"), "w").write(f"{datetime.datetime.now().isoformat(timespec='seconds')}  {msg}\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
