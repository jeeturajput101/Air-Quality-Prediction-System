"""Model evaluation helpers used by the reports module."""

import json
import os

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

META_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "saved_model", "model_metadata.json")


def load_metrics():
    if not os.path.exists(META_PATH):
        return None
    with open(META_PATH) as f:
        return json.load(f)


def evaluate_predictions(y_true, y_pred):
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "MAE": round(mean_absolute_error(y_true, y_pred), 3),
        "RMSE": round(mean_squared_error(y_true, y_pred) ** 0.5, 3),
        "R2": round(r2_score(y_true, y_pred), 4),
        "n": int(len(y_true)),
    }
