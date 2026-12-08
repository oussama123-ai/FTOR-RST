# FTOR-RST

Fuzzy Temporal Ordinal Reliability Rough Set Learning for Robust and Interpretable Multimodal
Infant Pain Assessment (manuscript prepared for IEEE Transactions on Fuzzy Systems).

**Status: working draft.** `paper/main.tex` still contains red `\verify{}` notes and empty values;
no result table is shipped until it is regenerated from real predictions.

## Layout

| Path | Content |
|---|---|
| `paper/` | LaTeX source (`main.tex`, `refs.tex`, `cover_letter.tex`), `values.txt` (value store), figures, graphical abstract |
| `code/ftor_rst.py` | Reference implementation of the selection module, written from the manuscript equations (not the original notebook; read its header) |
| `code/rigorous_eval.py` | Infant-level evaluation: cluster bootstrap CIs, paired tests, Holm correction, grouped CV |
| `code/fill_values.py`, `code/values_to_tex.py` | Fill `paper/values.txt` from `preds/` and convert it to `paper/values.tex` |
| `code/export_predictions_cell.py` | Notebook cell that writes `preds/<Method>.csv` |
| `preds/` | Local only (git-ignored): infant-level predictions |
| `docs/CHECKLIST.md` | Submission checklist |

## Quick start

```bash
pip install -r requirements.txt
python code/ftor_rst.py --selftest         # smoke test on synthetic data
python code/rigorous_eval.py selftest
```

## Reproducing the values in the paper

1. In the notebook, export one file per method with `code/export_predictions_cell.py`
   (columns `infant_id,y_true,y_pred`; same frames and order for all methods):
   SVM, MLP, LSTM, RF, Transformer, ARMOUR, Reza, RSTAMFT, FTOR.
2. `python code/fill_values.py preds` fills CIs, QWK and the paired MAE test in `paper/values.txt`.
3. Fill the remaining keys by hand from your training logs (IRB numbers, label mapping, data availability, ...).
4. `bash code/run_all.sh` builds `paper/values.tex` and `paper/main.pdf`.
   Switch `\drafttrue` to `\draftfalse` in `main.tex` for the submission build: any unresolved value then stops the build.

LaTeX needs the `IEEEtran` class (TeX Live: `tlmgr install ieeetran`; Overleaf has it). It is not redistributed here.

## Data

Infant-level data and predictions are not included. Availability statement: see `data_availability` in `paper/values.txt`.

## Citation

```bibtex
@article{elothmani2026ftorrst,
  title   = {{FTOR-RST}: Fuzzy Temporal Ordinal Reliability Rough Set Learning for Robust and Interpretable Multimodal Infant Pain Assessment},
  author  = {El Othmani, Oussama},
  journal = {IEEE Transactions on Fuzzy Systems},
  year    = {2026},
  note    = {Manuscript in preparation}
}
```

## License

MIT, see `LICENSE`.
