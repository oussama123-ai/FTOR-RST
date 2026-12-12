# figure_data/ (local only: the CSV files are git-ignored)

Inputs of `python code/make_figures.py`. Write them from your notebook, never by hand.

| File | Columns | Used by |
|---|---|---|
| `segments_test.csv` | `segment_id,nfcs,comfort,nips,model_rstamft,model_ftor` (scores 0-10, the **54 test segments** only) | Fig. 4(a), 4(b) |
| `rule_stability.csv` | `condition,method,stability_pct` with conditions `clean miss10 miss30 noisy_physio noisy_facial`, methods `RSTAMFT FTOR` (from the rule bootstrap) | Fig. 4(d) |
| `weights_segment.csv` | `frame,facial,eye,physio,audio,rel_physio` (model output on one real test segment) | Fig. 3 |

Fig. 4(c) and the MAE lines of Fig. 4(d) are computed from `preds/` (see `preds/README.md`; the sub-folders
`miss10 miss20 miss30 miss40 miss50 noisy_physio noisy_facial` hold one CSV per method).

```bash
python code/make_figures.py fig4      # writes paper/figures/fig7_clinical_robustness.pdf and prints the numbers for the caption
python code/make_figures.py fig3      # writes paper/figures/fig3_adaptive_weights.pdf
python code/audit_figures.py          # checks the figures against the manuscript
```
