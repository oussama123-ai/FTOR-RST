# preds/ (local only, git-ignored)

Infant-level prediction files, never published. One CSV per method, columns `infant_id,y_true,y_pred`
(same frames in the same order for every method):

    preds/SVM.csv MLP.csv LSTM.csv RF.csv Transformer.csv ARMOUR.csv Reza.csv RSTAMFT.csv FTOR.csv
    preds/miss30/Classical.csv RSTAMFT.csv FTOR.csv        (30% missing frames)

Write them with `code/export_predictions_cell.py`, then `python code/verify_numbers.py preds`.

For the figures, add the stress-test conditions as sub-folders with the same file names (`RSTAMFT.csv`, `FTOR.csv`):
`preds/miss10 preds/miss20 preds/miss30 preds/miss40 preds/miss50 preds/noisy_physio preds/noisy_facial`.
