"""Train regression models to predict AQI and save the best one.

Usage:  python -m models.train_model [dataset.csv]
Chronological train/test split is used to avoid data leakage.
"""

import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.tree import DecisionTreeRegressor

from models.preprocessing import (BASE_DATASET, add_time_features, clean,
                                   compute_aqi, feature_columns, load_dataset)

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_model")


def build_models():
    return {
        "LinearRegression": LinearRegression(),
        "DecisionTree": DecisionTreeRegressor(random_state=42),
        "RandomForest": RandomForestRegressor(
            n_estimators=200, max_depth=12, random_state=42, n_jobs=-1),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=300, max_depth=5, learning_rate=0.05, random_state=42),
    }


def main(dataset_path=BASE_DATASET):
    df = load_dataset(dataset_path)
    df = clean(df)
    df["aqi"] = compute_aqi(df)
    df = add_time_features(df)

    feats = feature_columns(df)
    X = df[feats].values
    y = df["aqi"].values

    # Chronological split (last 20% is the test set).
    split = int(len(df) * 0.8)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    results = {}
    best_name, best_score, best_model = None, -np.inf, None
    for name, model in build_models().items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, pred)
        rmse = mean_squared_error(y_test, pred) ** 0.5
        r2 = r2_score(y_test, pred)
        results[name] = {"MAE": round(mae, 3), "RMSE": round(rmse, 3),
                         "R2": round(r2, 4)}
        print(f"{name:20s} MAE={mae:.2f} RMSE={rmse:.2f} R2={r2:.4f}")
        if r2 > best_score:
            best_score, best_name, best_model = r2, name, model

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(best_model, os.path.join(MODEL_DIR, "best_model.joblib"))
    metadata = {
        "model_name": best_name,
        "features": feats,
        "metrics": results,
        "best_metrics": results[best_name],
        "train_rows": int(split),
        "test_rows": int(len(df) - split),
        "dataset": os.path.basename(dataset_path),
    }
    with open(os.path.join(MODEL_DIR, "model_metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"\nBest model: {best_name} -> saved to {MODEL_DIR}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else BASE_DATASET)
