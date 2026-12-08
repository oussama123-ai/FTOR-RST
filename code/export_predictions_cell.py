# Paste into your Colab/notebook AFTER evaluating each method on the held-out test set.
# One CSV per method, SAME frame order for all methods. infant_id = the infant each frame belongs to.
import pandas as pd
def export(name, infant_ids, y_true, y_pred, folder="preds"):
    import os; os.makedirs(folder, exist_ok=True)
    pd.DataFrame({"infant_id": infant_ids, "y_true": y_true, "y_pred": y_pred}).to_csv(f"{folder}/{name}.csv", index=False)
# example: export("FTOR", test_infant_ids, y_test, model_ftor.predict(X_test))
# names: SVM MLP LSTM RF Transformer ARMOUR Reza RSTAMFT FTOR  (also export 30%-missing versions as e.g. FTOR_miss30 if you want them tabulated)
