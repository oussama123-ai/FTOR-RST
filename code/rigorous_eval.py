#!/usr/bin/env python3
"""
rigorous_eval.py  --  infant-level evaluation for ordinal pain classification.

Why this exists
---------------
Frames/windows from the same infant are strongly correlated. Wilson CIs, McNemar
and Friedman tests computed over frames treat them as independent and are
over-confident. The unit of inference must be the INFANT (the cluster).

Input: a CSV with one row per frame/window and columns
    infant_id, y_true, y_pred            (ordinal ints 0..K-1)
for ONE method/condition. For comparisons pass two CSVs with identical rows
(same frames, same order) -- e.g. FTOR-RST vs RST-AMFT, or clean vs 30% missing.

Usage
-----
  python rigorous_eval.py single  ftor.csv
  python rigorous_eval.py compare ftor.csv rstamft.csv
  python rigorous_eval.py selftest
"""
import sys
import numpy as np
import pandas as pd

RNG_SEED = 0


# ----------------------------------------------------------------- metrics
def confusion(y, p, K):
    cm = np.zeros((K, K), dtype=int)
    np.add.at(cm, (y, p), 1)
    return cm


def metrics(y, p, K):
    y = np.asarray(y); p = np.asarray(p)
    acc = float(np.mean(y == p))
    f1s = []
    for k in range(K):
        tp = np.sum((y == k) & (p == k)); fp = np.sum((y != k) & (p == k)); fn = np.sum((y == k) & (p != k))
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    d = np.abs(y - p)
    # quadratic weighted kappa (agreement that respects ordinality)
    O = confusion(y, p, K).astype(float)
    w = (np.subtract.outer(np.arange(K), np.arange(K)) ** 2) / (K - 1) ** 2
    E = np.outer(O.sum(1), O.sum(0)) / max(O.sum(), 1)
    qwk = 1.0 - (w * O).sum() / max((w * E).sum(), 1e-12)
    return dict(acc=acc, macro_f1=float(np.mean(f1s)), ord_mae=float(d.mean()),
                severe_err=float(np.mean(d >= 2)),      # >=2-level (non-adjacent) errors
                qwk=float(qwk))


# ------------------------------------------------- consistency self-checks
def sanity_report(df, K, claimed_acc=None, claimed_errors=None):
    """Catches the kind of mismatch reviewers spot instantly
    (e.g. confusion matrix with 6 errors but text saying 8 errors / 99.5%)."""
    y = df.y_true.values; p = df.y_pred.values
    cm = confusion(y, p, K)
    n, err = cm.sum(), cm.sum() - np.trace(cm)
    print(f"frames={n}  infants={df.infant_id.nunique()}  errors={err}  acc={100*np.trace(cm)/n:.2f}%")
    if claimed_errors is not None and claimed_errors != err:
        print(f"  !! text claims {claimed_errors} errors, confusion matrix has {err}")
    if claimed_acc is not None and abs(claimed_acc - 100 * np.trace(cm) / n) > 0.05:
        print(f"  !! text claims {claimed_acc}% accuracy, data give {100*np.trace(cm)/n:.2f}%")
    print("  frames per infant: min/median/max =",
          df.groupby('infant_id').size().agg(['min', 'median', 'max']).tolist())
    print("  -> effective sample size is the number of infants, not frames.")
    return cm


# --------------------------------------------------- cluster (infant) bootstrap
def _split_by_infant(df):
    g = {k: (v.y_true.values, v.y_pred.values) for k, v in df.groupby('infant_id')}
    return list(g.keys()), g


def cluster_bootstrap_ci(df, K, B=5000, alpha=0.05, seed=RNG_SEED):
    """Percentile CI by resampling INFANTS with replacement (all their frames kept)."""
    rng = np.random.default_rng(seed)
    ids, g = _split_by_infant(df)
    out = {m: [] for m in metrics([0, 1], [0, 1], K)}
    for _ in range(B):
        pick = rng.choice(len(ids), len(ids), replace=True)
        y = np.concatenate([g[ids[i]][0] for i in pick]); p = np.concatenate([g[ids[i]][1] for i in pick])
        for m, v in metrics(y, p, K).items():
            out[m].append(v)
    point = metrics(df.y_true.values, df.y_pred.values, K)
    res = {}
    for m, v in out.items():
        lo, hi = np.percentile(v, [100 * alpha / 2, 100 * (1 - alpha / 2)])
        res[m] = (point[m], lo, hi)
    return res


def paired_cluster_bootstrap(dfA, dfB, K, metric='acc', B=5000, seed=RNG_SEED):
    """Paired difference A-B with infant-level resampling. Returns (diff, lo, hi, p_two_sided).
    dfA and dfB must contain the same frames in the same order."""
    assert len(dfA) == len(dfB) and (dfA.infant_id.values == dfB.infant_id.values).all() \
        and (dfA.y_true.values == dfB.y_true.values).all(), "frames must be aligned"
    rng = np.random.default_rng(seed)
    ids = dfA.infant_id.unique()
    idx = {i: np.where(dfA.infant_id.values == i)[0] for i in ids}
    y, pa, pb = dfA.y_true.values, dfA.y_pred.values, dfB.y_pred.values
    diffs = []
    for _ in range(B):
        pick = rng.choice(ids, len(ids), replace=True)
        ii = np.concatenate([idx[i] for i in pick])
        diffs.append(metrics(y[ii], pa[ii], K)[metric] - metrics(y[ii], pb[ii], K)[metric])
    diffs = np.array(diffs)
    point = metrics(y, pa, K)[metric] - metrics(y, pb, K)[metric]
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    p = 2 * min(np.mean(diffs <= 0), np.mean(diffs >= 0))
    return point, lo, hi, min(max(p, 1.0 / B), 1.0)


def per_infant_wilcoxon(dfA, dfB, K, metric='acc'):
    """Paired Wilcoxon signed-rank over per-infant metric values (infant = unit)."""
    from scipy.stats import wilcoxon
    a, b = [], []
    for i in dfA.infant_id.unique():
        m = (dfA.infant_id == i).values
        a.append(metrics(dfA.y_true.values[m], dfA.y_pred.values[m], K)[metric])
        b.append(metrics(dfB.y_true.values[m], dfB.y_pred.values[m], K)[metric])
    a, b = np.array(a), np.array(b)
    if np.allclose(a, b):
        return 0.0, 1.0, len(a)
    s, p = wilcoxon(a, b)
    return float(np.mean(a - b)), float(p), len(a)


def holm(pvals):
    """Holm-Bonferroni adjusted p-values (use when comparing against several baselines)."""
    p = np.asarray(pvals, float); o = np.argsort(p); adj = np.empty_like(p); run = 0.0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(run, 1.0)
    return adj


# ------------------------------------------------------------- CV splitter
def grouped_folds(infant_ids, site=None, n_splits=5, seed=RNG_SEED):
    """Infant-level K-fold (never splits an infant across folds). Stratifies by site if given.
    Use inside a nested loop: tune lambdas/alphas on inner folds only."""
    rng = np.random.default_rng(seed)
    ids = np.unique(infant_ids)
    folds = [[] for _ in range(n_splits)]
    groups = [ids] if site is None else [ids[[site[infant_ids == i][0] == s for i in ids]] for s in np.unique(site)]
    for grp in groups:
        grp = rng.permutation(grp)
        for j, i in enumerate(grp):
            folds[j % n_splits].append(i)
    for k in range(n_splits):
        test = np.array(folds[k])
        yield np.setdiff1d(ids, test), test


# ------------------------------------------------------------------- CLI
def _read(path):
    return pd.read_csv(path)[['infant_id', 'y_true', 'y_pred']]


def _fmt(t):
    return f"{100*t[0]:.2f}% [{100*t[1]:.2f}, {100*t[2]:.2f}]"


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    cmd = sys.argv[1]
    if cmd == 'selftest':
        return selftest()
    if cmd == 'single':
        df = _read(sys.argv[2]); K = int(df.y_true.max()) + 1
        sanity_report(df, K)
        for m, t in cluster_bootstrap_ci(df, K).items():
            print(f"{m:10s}", _fmt(t) if m in ('acc', 'macro_f1', 'severe_err') else f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]")
    elif cmd == 'compare':
        A, B = _read(sys.argv[2]), _read(sys.argv[3]); K = int(A.y_true.max()) + 1
        for m in ('acc', 'ord_mae', 'qwk', 'severe_err'):
            d, lo, hi, p = paired_cluster_bootstrap(A, B, K, m)
            print(f"{m:10s} diff={d:+.4f} CI[{lo:+.4f},{hi:+.4f}] p={p:.4f}")
        d, p, n = per_infant_wilcoxon(A, B, K)
        print(f"per-infant Wilcoxon on accuracy: mean diff={d:+.4f}, p={p:.4f}, n_infants={n}")


def selftest():
    """Synthetic demo: 20 test infants, 30-300 frames each, ~99.5% frame accuracy but
    errors concentrated in a few infants -> shows how much wider honest CIs are."""
    rng = np.random.default_rng(1); K = 6; rows = []
    for i in range(20):
        n = int(rng.integers(30, 300)); y = rng.integers(0, K, n)
        p = y.copy()
        err_rate = 0.03 if i < 3 else 0.0005           # a few hard infants
        flip = rng.random(n) < err_rate
        p[flip] = np.clip(y[flip] + rng.choice([-1, 1], flip.sum()), 0, K - 1)
        rows.append(pd.DataFrame(dict(infant_id=i, y_true=y, y_pred=p)))
    df = pd.concat(rows, ignore_index=True)
    sanity_report(df, K)
    wil = lambda a, n: (a - 1.96 * np.sqrt(a * (1 - a) / n), a + 1.96 * np.sqrt(a * (1 - a) / n))
    a = (df.y_true == df.y_pred).mean(); lo, hi = wil(a, len(df))
    print(f"naive frame-level 95% CI : {100*a:.2f}% [{100*lo:.2f}, {100*hi:.2f}]")
    t = cluster_bootstrap_ci(df, K, B=2000)['acc']
    print(f"infant-cluster bootstrap : {_fmt(t)}   <-- report this one")
    B = df.copy(); fl = rng.random(len(B)) < 0.02
    B.loc[fl, 'y_pred'] = np.clip(B.loc[fl, 'y_true'] + 1, 0, K - 1)
    d, lo, hi, p = paired_cluster_bootstrap(df, B, K, 'acc', B=2000)
    print(f"paired A-B accuracy diff : {d:+.4f} CI[{lo:+.4f},{hi:+.4f}] p={p:.4f}")
    print("Holm example:", holm([0.001, 0.02, 0.04]).round(4))


if __name__ == '__main__':
    main()
