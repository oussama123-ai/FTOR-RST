# FTOR-RST — TFS package (template: IEEEtran journal, as used by IEEE Transactions on Fuzzy Systems)

## What is and is not in here
- NOT included: any invented/approximated result. Every number that was not in your original manuscript is read from `values.txt`;
  empty = red `[TODO: key]` in draft, **build error in submission mode** (`\draftfalse`).
- Numbers that ARE in the paper are your own earlier reported values (Table II/III/IV, abstract). Several contradict each other (see `\verify` notes);
  they are unchanged until you decide which is right.

## Workflow once you re-run the notebook
1. In the notebook, use `export_predictions_cell.py` to write `preds/<Method>.csv` for SVM, MLP, LSTM, RF, Transformer, ARMOUR, Reza, RSTAMFT, FTOR.
2. `python fill_values.py preds`  -> fills CIs, weighted kappa, paired MAE test in `values.txt`.
3. Fill the remaining keys in `values.txt` by hand from the notebook (30%-missing RST-AMFT row, facial-free ablation, cross-hospital and low-data
   CIs, contiguous-block missingness, public-dataset and benchmark results, IRB numbers, label-mapping, data availability, clinician agreement).
4. `python values_to_tex.py`, then resolve each red `\verify{}` (delete it once fixed), set `\drafttrue` -> `\draftfalse`, compile twice, fix the page count.
5. Fill the red fields in `cover_letter.tex`; replace `graphical_abstract` numbers in `make_ga.py` if they changed, rerun it (TFS may not need a graphical abstract: check).

## Honest assessment
- TFS is a methods journal: reviewers will expect the math to be right, a complexity analysis, and comparison with other fuzzy-rough selectors on standard benchmarks
  (a slot `benchmark_result` exists). The pain dataset alone is unlikely to be enough.
- I could not fetch TFS author instructions in this session (page limits, abstract length, graphical-abstract rules, fees): check them before submitting.
- The official `IEEEtran.cls` was not installed in my sandbox; I compiled with the IEEE `ieeecolor` class (same base) for the draft PDF. On Overleaf/TeX Live use plain `\documentclass[journal]{IEEEtran}` as written in main.tex.
- Authorship (one author, data from a clinical team) must be settled before submission.
