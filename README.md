# FTOR-RST

Fuzzy Temporal Ordinal Reliability Rough Set Learning for Robust and Interpretable Multimodal Infant Pain
Assessment. Manuscript prepared for IEEE Transactions on Fuzzy Systems (single-anonymous review).

**Status: not yet submitted.** The numbers in `paper/main.tex` have to be confirmed against the prediction files;
`docs/AUDIT_REPORT.md` lists what still disagrees.

| Path | Content |
|---|---|
| `paper/` | `main.tex`, `refs.tex`, `cover_letter.tex`, figures, `Picture1.jpg` (biography photo) |
| `code/audit_manuscript.py` | Internal-consistency audit of the manuscript (abstract, tables, text, captions, TFS rules) |
| `code/audit_figures.py` | Reads the plotted values back out of the vector figures and compares them with the manuscript |
| `code/make_figures.py` | Regenerates Fig. 3 and Fig. 4 from `figure_data/` and `preds/`; every number printed in a figure is computed |
| `code/verify_numbers.py` | Recomputes Tables I-II from `preds/` with infant-level cluster bootstrap and compares |
| `code/rigorous_eval.py` | Metrics, cluster bootstrap, paired tests, Holm correction |
| `code/ftor_rst.py` | Reference implementation of the selection module, written from the manuscript equations (not the original notebook: read its header) |
| `code/export_predictions_cell.py` | Notebook cell that writes `preds/<Method>.csv` |
| `code/build_submission.sh` | `draft` build (red notes) or `final` build (refuses while anything is unresolved) |
| `push_to_github.sh` | Publishes this folder to GitHub (see `docs/PUSH_TO_GITHUB_FR.md`) |
| `docs/` | Audit report, TFS checklist, GitHub instructions (French) |
| `figure_data/` | Inputs of `make_figures.py` (CSV files are git-ignored) |

```bash
pip install -r requirements.txt
python code/ftor_rst.py --selftest && python code/rigorous_eval.py selftest
python code/audit_manuscript.py                 # internal consistency
python code/verify_numbers.py preds             # against your predictions
python code/make_figures.py fig4                # figures from real data (see figure_data/README.md)
python code/audit_figures.py                    # figures vs manuscript
bash code/build_submission.sh draft             # needs IEEEtran.cls (TeX Live: tlmgr install ieeetran; Overleaf has it)
bash code/build_submission.sh final             # writes submission/ only when the audit is clean
```

Infant-level data and predictions are not included. Data are available on reasonable request under a data use agreement.
License: MIT.
