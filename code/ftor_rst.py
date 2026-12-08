#!/usr/bin/env python3
"""FTOR-RST selection module -- reference implementation written from paper/main.tex.

STATUS
------
Written from the equations and Algorithm 1 of the manuscript. It is NOT extracted from the
authors' notebook. Before reporting numbers from it, check it against the notebook code
(see the \\verify{} notes in main.tex: k, RED, rule extraction).

Score(B) = gamma_fuz(B) + lam_T*TCS(B) + lam_O*ORS(B) + lam_R*REL(B) - lam_D*RED(B)

Hyper-parameters tuned in the paper (lambdas, k, eps, alpha_cut, thresholds) have NO defaults
here on purpose: take them from your validated run.

Implementation choices where the manuscript is silent (all marked ASSUMPTION below):
  A1  sigma_hat_m = median pairwise distance over ALL features of modality m (training data),
      computed once, not recomputed on B_m.
  A2  gamma^(w): per-object term max_d lower_d(x) averaged over the objects of window w
      (neighbours are still searched globally); windows = non-overlapping blocks of T frames.
  A3  ORS uses infant-grouped out-of-fold k-NN; Conf(i->j) are proportions of all objects.
  A4  Granules for rule extraction are alpha-cuts around a random sample of centre objects;
      antecedent = [min, max] of the granule per selected feature; confidence of a rule
      "D >= d*" = share of covered objects with D >= d*; vacuous rules (d* = 0) are skipped.

Usage:  python code/ftor_rst.py --selftest
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from sklearn.neighbors import NearestNeighbors


# ------------------------------------------------------------------ config / rules
@dataclass
class FTORConfig:
    # tuned hyper-parameters: no defaults on purpose
    lam_T: float
    lam_O: float
    lam_R: float
    lam_D: float
    k: int
    eps: float
    alpha_cut: float
    theta_conf: float
    theta_supp: float
    delta_ord: float
    # values stated in the manuscript
    T: int = 10
    rel_alpha: Tuple[float, float, float] = (0.45, 0.30, 0.25)
    # implementation details (not specified in the manuscript)
    n_folds_ors: int = 5
    ors_eps: float = 1e-6
    n_pairs_sigma: int = 20000
    n_pairs_red: int = 20000
    seed: int = 0


@dataclass
class Rule:
    antecedent: Dict[int, Tuple[float, float]]  # feature index -> (lo, hi), standardised units
    d_star: int
    confidence: float
    support: float
    ord_conf: float

    def to_text(self, names: Optional[Sequence[str]] = None,
                mu: Optional[np.ndarray] = None, sd: Optional[np.ndarray] = None) -> str:
        parts = []
        for j, (lo, hi) in sorted(self.antecedent.items()):
            if mu is not None and sd is not None:
                lo, hi = lo * sd[j] + mu[j], hi * sd[j] + mu[j]
            nm = names[j] if names is not None else f"x{j}"
            parts.append(f"{lo:.3g} <= {nm} <= {hi:.3g}")
        return (f"IF {' AND '.join(parts)} THEN D >= {self.d_star}  "
                f"[conf={self.confidence:.2f}, supp={self.support:.3f}, ordconf={self.ord_conf:.3f}]")


# ------------------------------------------------------------------ selector
class FTORSelector:
    def __init__(self, cfg: FTORConfig):
        self.cfg = cfg

    # ---- setup -----------------------------------------------------------------
    def fit(self, X: np.ndarray, y: np.ndarray, feature_modality: Sequence[str],
            recording_id: np.ndarray, infant_id: np.ndarray,
            snr: Dict[str, float], miss: Dict[str, float], tc: Dict[str, float]) -> "FTORSelector":
        """X: (n, d) features standardised on training infants. y: ints 0..K-1.
        Rows of one recording must be in temporal order. snr/miss/tc: per-modality values in [0, 1]
        (SNR min-max normalised on training data, missing-frame fraction, temporal consistency)."""
        cfg = self.cfg
        self.X = np.asarray(X, float)
        self.y = np.asarray(y, int)
        self.n, self.d = self.X.shape
        self.K = int(self.y.max()) + 1
        self.mod = list(feature_modality)
        self.modalities = sorted(set(self.mod))
        self.rng = np.random.default_rng(cfg.seed)
        a1, a2, a3 = cfg.rel_alpha
        self.rel = {m: a1 * snr[m] + a2 * (1.0 - miss[m]) + a3 * tc[m] for m in self.modalities}

        # A1: sigma_hat_m from a sample of pairs over all features of modality m
        pi = self.rng.integers(0, self.n, cfg.n_pairs_sigma)
        pj = self.rng.integers(0, self.n, cfg.n_pairs_sigma)
        self.sigma = {}
        for m in self.modalities:
            cols = [j for j in range(self.d) if self.mod[j] == m]
            dist = np.linalg.norm(self.X[pi][:, cols] - self.X[pj][:, cols], axis=1)
            med = float(np.median(dist[dist > 0])) if np.any(dist > 0) else 1.0
            self.sigma[m] = med / max(self.rel[m], 1e-6)           # sigma_tilde_m = sigma_hat_m / REL(m)

        # pair sample + per-feature kernels for RED
        self._pi = self.rng.integers(0, self.n, cfg.n_pairs_red)
        self._pj = self.rng.integers(0, self.n, cfg.n_pairs_red)
        self._fk = {}
        self._rho = {}

        # windows for TCS (A2): non-overlapping blocks of T consecutive frames per recording
        rec = np.asarray(recording_id)
        order = np.argsort(rec, kind="stable")
        self._win = -np.ones(self.n, int)
        self._win_rec = {}
        wid = 0
        for r in np.unique(rec):
            idx = order[rec[order] == r]
            nb = len(idx) // cfg.T
            ids = []
            for b in range(nb):
                self._win[idx[b * cfg.T:(b + 1) * cfg.T]] = wid
                ids.append(wid)
                wid += 1
            self._win_rec[r] = ids
        self._n_win = wid

        # infant-grouped folds for ORS (A3)
        inf = np.asarray(infant_id)
        uniq = self.rng.permutation(np.unique(inf))
        nf = min(cfg.n_folds_ors, len(uniq))
        fold_of = {u: i % nf for i, u in enumerate(uniq)}
        f = np.array([fold_of[u] for u in inf])
        self._folds = [(np.where(f != i)[0], np.where(f == i)[0]) for i in range(nf)]

        self._cache = {}
        self.gamma_C = self.evaluate(list(range(self.d)))["gamma"]
        return self

    # ---- fuzzy lower approximation (Eq. lower) -----------------------------------
    def _lower(self, Xq, Xr, yr, cols, same: bool) -> np.ndarray:
        """lower_d(x) for each query x and class d, k-NN in the space of B (cols)."""
        k = self.cfg.k
        Zq, Zr = Xq[:, cols], Xr[:, cols]
        nn = NearestNeighbors(n_neighbors=min(k + (1 if same else 0), len(Zr))).fit(Zr)
        _, idx = nn.kneighbors(Zq)
        if same:                                                    # drop the query itself
            keep = idx != np.arange(len(Zq))[:, None]
            keep[keep.all(axis=1), -1] = False
            idx = idx[keep].reshape(len(Zq), -1)
        # R_B(x, y) = prod_m exp(-||f_Bm(x)-f_Bm(y)||^2 / (2 sigma_tilde_m^2))
        logR = np.zeros(idx.shape)
        colpos = {c: p for p, c in enumerate(cols)}
        for m in self.modalities:
            pos = [colpos[c] for c in cols if self.mod[c] == m]
            if not pos:
                continue
            diff = Zq[:, None, pos] - Zr[idx][:, :, pos]
            logR -= (diff ** 2).sum(-1) / (2.0 * self.sigma[m] ** 2)
        R = np.exp(logR)
        ynb = yr[idx]
        return np.stack([np.maximum(1.0 - R, (ynb == d)).mean(axis=1) for d in range(self.K)], axis=1)

    # ---- the five terms -----------------------------------------------------------
    def _red(self, B: List[int]) -> float:
        if len(B) < 2:
            return 0.0
        for a in B:
            if a not in self._fk:
                s = self.sigma[self.mod[a]]
                self._fk[a] = np.exp(-((self.X[self._pi, a] - self.X[self._pj, a]) ** 2) / (2 * s ** 2))
        vals = []
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                key = (min(a, b), max(a, b))
                if key not in self._rho:
                    ka, kb = self._fk[a], self._fk[b]
                    self._rho[key] = float(np.minimum(ka, kb).sum() / max(np.maximum(ka, kb).sum(), 1e-12))
                vals.append(self._rho[key])
        return float(np.mean(vals))

    def _ors(self, cols: List[int]) -> float:
        cm = np.zeros((self.K, self.K))
        for tr, te in self._folds:
            low = self._lower(self.X[te], self.X[tr], self.y[tr], cols, same=False)
            np.add.at(cm, (self.y[te], low.argmax(1)), 1)
        cm /= max(cm.sum(), 1)
        off = cm.copy()
        np.fill_diagonal(off, 0)
        far = sum(off[i, j] for i in range(self.K) for j in range(self.K) if abs(i - j) > 1)
        return float(1.0 - far / (off.sum() + self.cfg.ors_eps))

    def _tcs(self, g: np.ndarray) -> float:
        ok = self._win >= 0
        wsum = np.bincount(self._win[ok], weights=g[ok], minlength=self._n_win)
        wcnt = np.bincount(self._win[ok], minlength=self._n_win)
        gw = wsum / np.maximum(wcnt, 1)
        v = [np.var(gw[ids]) for ids in self._win_rec.values() if len(ids) >= 2]
        return float(np.clip(1.0 - 4.0 * np.mean(v), 0.0, 1.0)) if v else 1.0

    def evaluate(self, B: Sequence[int]) -> Dict[str, float]:
        B = sorted(B)
        key = tuple(B)
        if key in self._cache:
            return self._cache[key]
        c = self.cfg
        low = self._lower(self.X, self.X, self.y, B, same=True)
        g = low.max(axis=1)
        gamma = float(g.mean())
        tcs = self._tcs(g)
        ors = self._ors(B)
        rel = float(np.mean([self.rel[self.mod[a]] for a in B]))
        red = self._red(B)
        score = gamma + c.lam_T * tcs + c.lam_O * ors + c.lam_R * rel - c.lam_D * red
        res = dict(score=score, gamma=gamma, tcs=tcs, ors=ors, rel=rel, red=red)
        self._cache[key] = res
        return res

    # ---- Algorithm 1, lines 1-6 -----------------------------------------------------
    def select(self, verbose: bool = False) -> List[int]:
        R: List[int] = []
        self.history = []
        gam = 0.0
        while len(R) < self.d and gam < self.gamma_C - self.cfg.eps:
            cand = {a: self.evaluate(R + [a]) for a in range(self.d) if a not in R}
            a_star = max(cand, key=lambda a: cand[a]["score"])
            R.append(a_star)
            gam = cand[a_star]["gamma"]
            self.history.append((a_star, cand[a_star]))
            if verbose:
                print(f"+ feature {a_star:2d}  " + "  ".join(f"{k}={v:.3f}" for k, v in cand[a_star].items()))
        self.reduct = R
        return R

    # ---- Algorithm 1, lines 7-12 ----------------------------------------------------
    def extract_rules(self, reduct: Optional[List[int]] = None, max_granules: int = 500) -> List[Rule]:
        cfg = self.cfg
        cols = sorted(reduct if reduct is not None else self.reduct)
        centres = self.rng.choice(self.n, size=min(max_granules, self.n), replace=False)
        Z = self.X[:, cols]
        rules: Dict[tuple, Rule] = {}
        for ci in centres:
            logR = np.zeros(self.n)
            for m in self.modalities:
                pos = [p for p, c in enumerate(cols) if self.mod[c] == m]
                if pos:
                    logR -= ((Z[:, pos] - Z[ci, pos]) ** 2).sum(1) / (2.0 * self.sigma[m] ** 2)
            G = np.where(np.exp(logR) >= cfg.alpha_cut)[0]
            if len(G) == 0:
                continue
            d_star = int(np.bincount(self.y[G], minlength=self.K).argmax())
            if d_star == 0:                       # 'D >= 0' is vacuous: skip
                continue
            lo, hi = Z[G].min(0), Z[G].max(0)
            cov = np.where(((Z >= lo) & (Z <= hi)).all(1))[0]
            conf = float(np.mean(self.y[cov] >= d_star))
            supp = len(cov) / self.n
            ordc = float(np.mean(self.y[cov] <= d_star - 2))
            if conf >= cfg.theta_conf and supp >= cfg.theta_supp and ordc <= cfg.delta_ord:
                sig = (d_star,) + tuple(np.round(np.r_[lo, hi], 2))
                rules.setdefault(sig, Rule({c: (float(lo[p]), float(hi[p])) for p, c in enumerate(cols)},
                                           d_star, conf, supp, ordc))
        return sorted(rules.values(), key=lambda r: (-r.confidence, -r.support))


# ------------------------------------------------------------------ self-test
def _synthetic(seed: int = 0):
    """3 modalities; f0,f1 informative (A), f2 informative (B), f3 = noisy copy of f0 (redundant),
    f4,f5 pure noise (C). Ordinal level persists inside a recording."""
    rng = np.random.default_rng(seed)
    rows = []
    for inf in range(30):
        for rec in range(2):
            lvl = rng.integers(0, 6)
            for t in range(60):
                if rng.random() < 0.05:
                    lvl = int(np.clip(lvl + rng.choice([-1, 1]), 0, 5))
                z = lvl + rng.normal(0, 0.35, 3)
                rows.append([z[0], z[1], z[2], z[0] + rng.normal(0, 0.1), rng.normal(), rng.normal(),
                             lvl, inf, inf * 2 + rec])
    A = np.array(rows)
    X = (A[:, :6] - A[:, :6].mean(0)) / A[:, :6].std(0)
    return X, A[:, 6].astype(int), A[:, 7].astype(int), A[:, 8].astype(int)


def selftest() -> None:
    X, y, inf, rec = _synthetic()
    mods = ["A", "A", "B", "A", "C", "C"]
    # DEMO hyper-parameters for the smoke test only -- not the paper's values
    cfg = FTORConfig(lam_T=0.1, lam_O=0.1, lam_R=0.1, lam_D=0.1, k=10, eps=0.01,
                     alpha_cut=0.5, theta_conf=0.8, theta_supp=0.01, delta_ord=0.1)
    sel = FTORSelector(cfg).fit(X, y, mods, rec, inf,
                                snr=dict(A=0.9, B=0.8, C=0.2), miss=dict(A=0.02, B=0.04, C=0.3),
                                tc=dict(A=0.9, B=0.85, C=0.3))
    print(f"gamma(C) = {sel.gamma_C:.3f}")
    R = sel.select(verbose=True)
    print("selected features:", R)
    rules = sel.extract_rules(max_granules=200)
    print(f"{len(rules)} rules; first 3:")
    for r in rules[:3]:
        print("  ", r.to_text([f"f{i}" for i in range(6)]))
    assert 4 not in R[:2] and 5 not in R[:2], "noise features should not be picked first"
    assert any(j in R for j in (0, 1, 2)), "an informative feature must be selected"
    print("selftest OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    selftest() if args.selftest else ap.print_help()
