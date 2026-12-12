#!/usr/bin/env python3
"""Internal-consistency audit of paper/main.tex (numbers repeated in abstract, tables, text, captions).

It cannot tell whether a number is TRUE (that needs your prediction files: see verify_numbers.py).
It finds numbers that contradict each other, claims the tables do not support, wrong cross-references and
TFS formatting rules. Exit code 1 if any ERROR is found.

Usage (repo root):  python code/audit_manuscript.py [paper/main.tex] [--pdf paper/main.pdf]
"""
import os
import re
import subprocess
import sys

ERR, WARN, OK = [], [], []


def err(m): ERR.append(m)
def warn(m): WARN.append(m)
def ok(m): OK.append(m)


def rows(tex, label):
    """Return the data rows of the table with \\label{label} as lists of cleaned cells."""
    m = re.search(r"\\begin\{table\*?\}(?:(?!\\end\{table).)*?\\label\{" + label + r"\}.*?\\end\{table\*?\}", tex, re.S)
    body = re.search(r"\\midrule(.*?)\\bottomrule", m.group(0), re.S).group(1)
    out = []
    for line in body.split("\\\\"):
        line = re.sub(r"\\midrule|\\textbf\{|\\emph\{|~\\cite\{[^}]*\}", "", line)
        line = line.replace("}", "").replace("$", "").replace("\\%", "").strip()
        if "&" in line:
            out.append([c.strip() for c in line.split("&")])
    return out


def num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def ci(s):
    m = re.search(r"\[\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\]", s)
    return (float(m.group(1)), float(m.group(2))) if m else None


def main(path, pdf=None):
    t = open(path, encoding="utf-8").read()
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", t, re.S).group(1)
    plain = re.sub(r"\\%", "%", abstract)
    plain = re.sub(r"\\[a-zA-Z]+", " ", plain)
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-%.,\[\]]*", plain)

    # ---- TFS format rules --------------------------------------------------------------
    (ok if 150 <= len(words) <= 250 else err)(f"abstract length {len(words)} words (TFS: 150-250)")
    if re.search(r"\bCI\b", abstract):
        err("abstract uses the abbreviation 'CI' (TFS: abstract must be free of abbreviations) -> write 'confidence interval'")
    if re.search(r"\\cite|\\footnote", abstract):
        err("abstract contains a citation or footnote (not allowed)")
    if re.search(r"\\anonymoustrue", t):
        err("\\anonymoustrue: TFS uses SINGLE-anonymous review (reviewers know the authors); an anonymised manuscript is not required")
    if pdf and os.path.exists(pdf):
        pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
        (ok if pages <= 10 else (warn if pages <= 12 else err))(f"{pages} pages (TFS full paper: usually <= 10; initial submission > 12 may be returned)")

    # ---- tables ------------------------------------------------------------------------
    T1, T2, T3 = rows(t, "tab:main"), rows(t, "tab:miss"), rows(t, "tab:abl")
    T5, T6 = rows(t, "tab:gen"), rows(t, "tab:bench")
    for name, T, ia, ic in (("Table I", T1, 1, 2), ("Table II", T2, 1, 2)):
        for r in T:
            a, c = num(r[ia]), ci(r[ic])
            if c and not (c[0] <= a <= c[1]):
                err(f"{name}: {r[0]} accuracy {a} lies outside its own CI {c}")
    cis1 = {}
    for r in T1:
        cis1.setdefault(r[2], []).append(r[0])
    for k, v in cis1.items():
        if len(v) > 1:
            warn(f"Table I: identical CI {k} for {' and '.join(v)} (check the file used for both)")

    ftor1 = next(r for r in T1 if r[0].startswith("FTOR"))
    ftor2, amft2, cls2 = (next(r for r in T2 if r[0].startswith(k)) for k in ("FTOR", "RST-AMFT", "Classical"))
    amft1 = next(r for r in T1 if r[0].startswith("RST-AMFT"))

    # ---- abstract vs tables ---------------------------------------------------------------
    def cite_pair(label, a, c):
        return re.search(rf"{re.escape(a)}\\?%\s*\(95\\?%\s*(?:CI|confidence interval)\s*\[{re.escape(c)}\]", abstract)
    for label, row in (("clean accuracy (FTOR-RST)", ftor1), ("30% missing accuracy (FTOR-RST)", ftor2), ("30% missing accuracy (RST-AMFT)", amft2)):
        a, c = num(row[1]), ci(row[2])
        pat = re.escape(row[1]) + r"\\?%[^()]{0,40}\(95\\?%\s*(?:CI|confidence interval)\s*\[" + f"{c[0]}, {c[1]}" + r"\]"
        (ok if re.search(pat, abstract) else err)(f"abstract <-> table: {label} = {row[1]} {row[2]}")
    for label, a in (("rule overlap FTOR-RST", ftor2[4]), ("rule overlap RST-AMFT", amft2[4])):
        (ok if a in abstract else err)(f"abstract <-> Table II: {label} {a}")
    xs = next(r for r in T5 if r[0].startswith("Cross-hospital (")); xs_ftor = xs[2]
    m = re.search(r"Cross-hospital accuracy is ([\d.]+)", abstract)
    if m and m.group(1) != xs_ftor:
        err(f"abstract says cross-hospital accuracy {m.group(1)}% but Table V gives FTOR-RST {xs_ftor}% (RST-AMFT {xs[1]}%)")
    else:
        ok("abstract <-> Table V cross-hospital accuracy")

    # ---- derived quantities in the text -----------------------------------------------------
    rel = 100 * (num(amft2[3]) - num(ftor2[3])) / num(amft2[3])
    m = re.search(r"corresponds to \$-([\d.]+)\\%\$ relative to RST-AMFT", t)
    (ok if m and abs(float(m.group(1)) - rel) < 0.1 else err)(f"MAE reduction vs RST-AMFT: text {m.group(1) if m else '?'}% vs computed {rel:.1f}%")
    m = re.search(r"paired infant-level comparison is \$(-[\d.]+)\$", t)
    diff = num(ftor2[3]) - num(amft2[3])
    if m and abs(float(m.group(1)) - diff) > 0.03:
        err(f"paired MAE difference at 30% missing is {m.group(1)} in the text but Table II gives {ftor2[3]} - {amft2[3]} = {diff:+.2f}")
    m = re.search(r"paired infant-level difference in ordinal MAE is \$(-[\d.]+)\$", t)
    d1 = num(ftor1[4]) - num(amft1[4])
    (ok if m and abs(float(m.group(1)) - d1) <= 0.03 else err)(f"paired MAE difference on clean data: text {m.group(1) if m else '?'} vs Table I {d1:+.2f}")
    m = re.search(r"76\\% at 30\\% missingness \(48\\%\)", t)
    if m:
        err(f"Section V-E says rule stability 76% (classical 48%) at 30% missingness; Table II / abstract give {ftor2[4]}% (classical {cls2[4]}%)")
    m = re.search(r"accuracy \+([\d.]+) points, MAE \$-([\d.]+)\\%\$, stability \+([\d.]+) points", t)
    if m:
        chk = (num(ftor2[1]) - num(amft2[1]), rel, num(ftor2[4]) - num(amft2[4]))
        (ok if all(abs(float(a) - b) < 0.11 for a, b in zip(m.groups(), chk)) else err)(f"Discussion improvements {m.groups()} vs computed {tuple(round(x, 1) for x in chk)}")
    m = re.search(r"\(\$([\d.]+)\$ points vs\.\\ \$([\d.]+)\$ under random\)", t)
    mc = re.search(r"achieves ([\d.]+)\\% \(CI \[[^\]]*\]\) vs\.\\ ([\d.]+)\\%", t)
    if m and mc:
        (ok if abs((float(mc.group(1)) - float(mc.group(2))) - float(m.group(1))) < 0.06 and abs((num(ftor2[1]) - num(amft2[1])) - float(m.group(2))) < 0.06 else err)("contiguous vs random gap (3.2 vs 1.6)")

    # ---- low-data / cross-hospital CIs vs point estimates ------------------------------------
    m = re.search(r"Low-?data CIs are \[([\d., ]+)\] at 25\\% training infants, \[([\d., ]+)\] at 50\\%, and \[([\d., ]+)\] at 75\\%", t)
    if m:
        for lab, c, key in zip(("25%", "50%", "75%"), m.groups(), ("25", "50", "75")):
            lo, hi = (float(x) for x in c.split(","))
            row = next(r for r in T5 if r[0].startswith(key))
            p = num(row[2])
            (ok if lo <= p <= hi else err)(f"low-data CI at {lab} of training data [{lo}, {hi}] vs FTOR-RST accuracy {p} in Table V" + ("" if lo <= p <= hi else " (CI does not contain the point estimate)"))
    m = re.search(r"cross-hospital CI and .*? are \[([\d., ]+)\] and \[([\d., ]+)\]", t)
    if m:
        lo, hi = (float(x) for x in m.group(1).split(","))
        (ok if lo <= num(xs_ftor) <= hi else err)(f"cross-hospital accuracy CI [{lo}, {hi}] vs Table V FTOR-RST {xs_ftor}")

    # ---- ablation table and the claims made about it -----------------------------------------
    body = [r for r in T3 if not r[0].startswith("Full without")]
    mae30 = [num(r[4]) for r in body]
    (ok if all(a > b for a, b in zip(mae30, mae30[1:])) else err)("ablation: each added term lowers MAE at 30% missing")
    best_clean = min(body, key=lambda r: num(r[2]))
    (ok if "full" not in best_clean[0].lower() else err)(f"ablation: lowest clean MAE is in row '{best_clean[0]}'")
    base_acc = num(body[0][1])
    improving = [r[0] for r in body[1:] if num(r[1]) == base_acc and num(r[3]) > num(body[0][3])]
    if re.search(r"REL row is the only one that improves degraded-data accuracy", t) and len(improving) > 1:
        err(f"text says the REL row is the only one improving degraded accuracy at unchanged clean accuracy, but the table shows {len(improving)} such rows: {', '.join(improving)}")
    (ok if (body[0][3], body[0][4]) == (cls2[1], cls2[3]) and (body[-1][3], body[-1][4]) == (ftor2[1], ftor2[3]) else err)("ablation endpoints equal Table II (classical RST / full FTOR-RST at 30% missing)")
    (ok if body[-1][1:3] == [num_s for num_s in (ftor1[1], ftor1[4])] else err)("ablation full row (clean) equals Table I FTOR-RST")

    # ---- benchmark table ---------------------------------------------------------------------
    data = [r for r in T6 if not r[0].startswith("Average")]
    avg = next(r for r in T6 if r[0].startswith("Average"))
    for j, name in ((1, "FRFS reduct"), (2, "FTOR reduct"), (3, "FRFS acc"), (4, "FTOR acc")):
        calc = sum(num(r[j]) for r in data) / len(data)
        rep = num(avg[j])
        (ok if abs(calc - rep) < 0.051 else err)(f"Table VI average {name}: reported {rep} vs computed {calc:.3f}")
    m = re.search(r"\(([\d.]+) vs\.\ ([\d.]+) features for FRFS\) with higher SVM accuracy \(([\d.]+)\\% vs\.\ ([\d.]+)\\%\)", t)
    if m:
        (ok if (m.group(1), m.group(2), m.group(3), m.group(4)) == (avg[2], avg[1], avg[4], avg[3]) else err)(f"benchmark paragraph {m.groups()} vs Table VI averages {avg[1:]}")

    # ---- cohort / sizes ----------------------------------------------------------------------
    def tonum(x): return int(re.sub(r"[^\d]", "", x))
    sp = re.search(r"\((\d+)/(\d+)/(\d+) segments(?:; ([\d{},\\]+) windows per split on average)?\); the test set contains (\d+) infants and ([\d{},\\]+) frames", t)
    if sp:
        tr, va, te = (int(x) for x in sp.groups()[:3])
        ninf, n_frames = int(sp.group(5)), tonum(sp.group(6))
        (ok if tr + va + te == 355 else err)(f"segments {tr}+{va}+{te} vs 355 total")
        (ok if abs(ninf - 0.15 * 133) <= 1 else warn)(f"test infants {ninf} vs 15% of 133 = {0.15*133:.1f}")
        tot = re.search(r"\$\\approx\$\s*([\d{},\\]+)\s*windows", t)
        total = tonum(tot.group(1)) if tot else 162000
        if sp.group(4) and 3 * tonum(sp.group(4)) < 0.5 * total:
            err(f"splits hold {tonum(sp.group(4)):,} windows on average (about {3*tonum(sp.group(4)):,} in total) but the cohort has about {total:,} windows")
        if n_frames < 0.5 * 0.15 * total:
            err(f"the test set has {n_frames:,} frames; a 15% infant-level split of about {total:,} windows should give about {int(0.15*total):,} (reconcile frames, windows and splits)")
        n_cap = re.search(r"Bland--Altman plot at segment level \(\$n=(\d+)\$ (?:test )?segments", t)
        if n_cap:
            (ok if int(n_cap.group(1)) == te else err)(f"Fig. 4(b) caption n={n_cap.group(1)} vs {te} test segments")
    n_cl = re.search(r"\$n=(\d+)\$ annotation segments, (\d+) clinicians", t)
    if n_cl:
        warn(f"clinician agreement uses {n_cl.group(1)} 'annotation segments' and {n_cl.group(2)} clinicians; say in the text which segments these are and who the clinicians are (labels come from two annotators, rule ratings from five)")

    # ---- intervals that look constructed ------------------------------------------------------
    sym = tot_i = 0
    for T, ia, ic in ((T1, 1, 2), (T2, 1, 2)):
        for r in T:
            a, c = num(r[ia]), ci(r[ic])
            if c:
                tot_i += 1
                sym += abs((c[0] + c[1]) / 2 - a) <= 0.051
    if tot_i and sym / tot_i >= 0.8:
        warn(f"{sym} of {tot_i} intervals in Tables I-II are symmetric around the printed accuracy to within 0.05, as a normal-approximation formula gives; a percentile cluster bootstrap on 20 test infants is usually asymmetric near the 100% ceiling. Recompute them (verify_numbers.py)")

    # ---- graphical abstract numbers (if present) ------------------------------------------------
    ga = os.path.join(os.path.dirname(path), "graphical_abstract", "make_ga.py")
    if os.path.exists(ga):
        for tok in re.findall(r'\("([-\d.]+%?(?: vs [\d.]+%)?)",', open(ga, encoding="utf-8").read()):
            parts = [p for p in re.findall(r"[\d.]+", tok) if p not in ("", ".")]
            (ok if all(p in t for p in parts) else warn)(f"graphical abstract number '{tok}' appears in the manuscript")

    refs_txt = open(os.path.join(os.path.dirname(path), "refs.tex"), encoding="utf-8").read()
    nv = len(re.findall(r"\\verify\{", t.split("\\newcommand{\\verify}")[-1])) + len(re.findall(r"\\verify\{", refs_txt))
    if nv:
        err(f"{nv} \\verify note(s) remain in main.tex / refs.tex (each marks a conflict found by the audits; a final build refuses to run)")
    else:
        ok("no \\verify note left")
    # ---- references --------------------------------------------------------------------------
    refs = open(os.path.join(os.path.dirname(path), "refs.tex"), encoding="utf-8").read()
    defined = set(re.findall(r"\\bibitem\{([^}]+)\}", refs))
    cited = {k.strip() for c in re.findall(r"\\cite\{([^}]+)\}", t) for k in c.split(",")}
    (ok if not cited - defined else err)(f"cited keys without bibitem: {sorted(cited - defined)}")
    if defined - cited:
        warn(f"bibitems never cited (IEEE style expects every entry to be cited): {sorted(defined - cited)}")
    for k in defined:
        item = re.search(r"\\bibitem\{" + k + r"\}(.*?)(?=\\bibitem|\\end\{thebibliography\})", refs, re.S).group(1)
        if re.search(r",\s*\.\s*$", item.strip()) or re.search(r"20\d\d,\s*\.?\s*$", item.strip()):
            warn(f"reference '{k}' looks incomplete (no volume/pages/DOI/status): {re.sub(chr(10), ' ', item.strip())[:90]}")

    # ---- disclosures required by TFS --------------------------------------------------------
    (ok if re.search(r"AI assistant.*?\\cite\{", t, re.S) else err)("AI-generated text disclosed in the acknowledgments with a citation (required by TFS)")
    (ok if "elothmani2026rstamft" in abstract or re.search(r"novel contribution", abstract) else err)("novel contribution relative to the earlier paper stated in the abstract")
    (ok if re.search(r"novel contribution relative to our earlier", t) else warn)("novel contribution stated in the conclusion")

    # ---- provenance ---------------------------------------------------------------------------
    chat_strings = ["80.1", "51.8", "95.3", "92.1", "91.2", "86.7", "0.947", "93.2", "6.75", "8.75", "[0.82, 0.90]", "[0.852, 0.889]",
                    "[95.9, 97.8]", "[96.2, 98.0]", "Cohen's $d=0.47", "Cohen's $d=0.38", "IRB-MRC-MHT-2022-001", "KFU-REC-2023-10-28"]
    hits = [s for s in chat_strings if s in t or s.replace("$", "") in t]
    warn(f"{len(hits)}/{len(chat_strings)} distinctive values/identifiers are identical to the earlier chat-generated values file that could not be traced to prediction files: {hits}")
    warn("ethics approval numbers, hospital/committee names and annotation statements must be copied from the real approval letters")

    # ---- report ------------------------------------------------------------------------------
    for tag, lst in (("ERROR", ERR), ("WARN ", WARN), ("ok   ", OK)):
        for m in lst:
            print(f"[{tag}] {m}")
    print(f"\n{len(ERR)} errors, {len(WARN)} warnings, {len(OK)} checks passed")
    return 1 if ERR else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pdf = sys.argv[sys.argv.index("--pdf") + 1] if "--pdf" in sys.argv else None
    if pdf and pdf in args:
        args.remove(pdf)
    sys.exit(main(args[0] if args else "paper/main.tex", pdf))
