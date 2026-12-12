# Audit of the V4 manuscript (FTOR-RST_V4.pdf / main.tex, 10 Dec 2026)

Tools: `python code/audit_manuscript.py` (numbers vs each other), `python code/audit_figures.py` (numbers read back out of the
vector figures), `python code/verify_numbers.py preds` (numbers vs your prediction files).
The first two cannot say whether a number is true; the third can, once `preds/` exists.

## Resolved since the previous version
Abstract and Table V agree (97.6%); the paired MAE difference (-0.18) agrees with Table II; rule stability 80.1% / 51.8% is the same in
text, Table II, abstract and the graphical abstract; the 25/50/75% intervals contain their estimates; Fig. 4(b) caption says n = 54;
UCI data sets are described as nominal or binary; reference [1] is complete; the author block is shown (TFS review is single-anonymous).

## Fixed in the files I return (no data needed)
| Problem | Fix |
|---|---|
| Abstract used "CI" (TFS: no abbreviations in the abstract) | "95% confidence interval" |
| Text said the REL row is the only one improving degraded accuracy at unchanged clean accuracy; Table III has five such rows | sentence rewritten to what the table supports |
| "smaller reduct (Table VI)": Table VI is the UCI benchmark | points to Section V-B |
| Table VI average SVM accuracy 85.9; the eight rows average 86.01 | 86.0 in table, text and cover letter |
| `Manuscript submitted ... on XXXX 2026` | `Manuscript received \today` |
| `\verify` notes vanished silently in a non-draft build | red in draft; a final build stops on any note |

## Still open: found by reading the figure files and the splits
| # | Finding | Evidence |
|---|---|---|
| 1 | **Fig. 4(b): the printed statistics are not those of the plotted points.** Legend and title say bias 0.012, SD 0.205, limits +0.41 / -0.39 (identical to the earlier 120-segment version). The 54 plotted points have bias 0.023, SD 0.178, limits +0.37 / -0.33 | `audit_figures.py` |
| 2 | **Fig. 4(d) does not match Table II.** "RST-AMFT" stability bars are 73 / 61 / 48 / 51 / 55: the classical-RST series (Table II: classical 48.2, RST-AMFT 51.8). MAE at 30%: figure 0.65 (RST-AMFT) and 0.32 (FTOR-RST), Table II 0.62 and 0.44 | `audit_figures.py` |
| 3 | **Fig. 3 is not model output.** Eye-tracking weight is exactly 0.450 for every frame 24-28, the REL line is exactly 0.235 with zero noise, the facial curve is a linear ramp, whereas all other curves carry about 0.006 of noise. The caption calls it "one 55-frame test segment" | `audit_figures.py` |
| 4 | Splits: cohort about 162,000 windows, "2,400 windows per split on average" (about 7,200 in total), test set 3,592 frames (a 15% split would hold about 24,000) | `audit_manuscript.py` |
| 5 | Intervals: 11 of 12 in Tables I-II are symmetric around the printed accuracy to within 0.05, as a normal-approximation formula gives, whereas the text says percentile cluster bootstrap on 20 test infants. The new 25%, 50% and cross-hospital intervals are each exactly +/- 0.8 around their estimate. Tables I rows for RST-AMFT and FTOR-RST share the interval [99.1, 99.8] | heuristic; settle with `verify_numbers.py` |
| 6 | Provenance: 14 of 18 distinctive values or identifiers (80.1 / 51.8, 95.3 / 92.1, 6.75 / 8.75, kappa 0.86 [0.82, 0.90], d = 0.47, both ethics numbers) are identical to a values file from an earlier chat session that I could not trace to prediction files | `audit_manuscript.py` |
| 7 | "n = 120 annotation segments, 3 clinicians": say what these segments are and who the clinicians are (labels: two annotators; rule ratings: five) | text |

Items 1-3 mean that Figures 3 and 4 as submitted would not survive a request for the data behind them. Item 5 and 6 are the ones
reviewers cannot see but editors can ask about: any reported number has to be reproducible from files you keep.

## How to close them
1. Export predictions (`code/export_predictions_cell.py`) and run `python code/verify_numbers.py preds`: recomputes Tables I-II, intervals and the paired test.
2. Export `figure_data/*.csv` from the notebook and run `python code/make_figures.py fig4` and `fig3`: every number in a title or legend is computed.
3. Paste the numbers it prints into the caption, then `python code/audit_figures.py`.
4. Reconcile the split sizes (item 4) and the clinician statement (item 7).
5. `bash code/build_submission.sh final` writes `submission/` only when all audits pass and `docs/verify_numbers_log.txt` says "All compared values match".
