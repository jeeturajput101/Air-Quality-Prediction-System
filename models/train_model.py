"""Train regression models to forecast NEXT-DAY AQI and save the best one.

Usage:  python -m models.train_model [dataset.csv]

The model predicts tomorrow's AQI from today's pollutant/weather readings,
the target day's calendar features, and a per-city baseline AQI. The
train/test split is chronological *within each city* (last 20% of every
city's timeline is the test set) to avoid data leakage across time.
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

from models.preprocessing import (BASE_DATASET, FORECAST_FEATURES,
                                   build_forecast_frame, load_dataset)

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
    frame = build_forecast_frame(df)
    if frame.empty:
        raise SystemExit("No usable rows: need at least 2 observations per "
                         "city to build next-day forecast targets.")

    # Chronological split within each city: the last 20% of every city's
    # timeline becomes the test set.
    sizes = frame.groupby("_city")["_city"].transform("size")
    test_rows = np.ceil(sizes * 0.2)
    frame["_test"] = (frame.groupby("_city").cumcount(ascending=False)
                      < test_rows)

    # City baseline AQI computed on TRAIN rows only, so test cities unseen
    # during training fall back to the global train mean (no leakage).
    is_test = frame["_test"].values
    city_means = frame.loc[~is_test].groupby("_city")["aqi"].mean()
    global_mean = float(frame.loc[~is_test, "aqi"].mean())
    frame["city_mean_aqi"] = (frame["_city"].map(city_means)
                              .fillna(global_mean))

    train = frame[~frame["_test"]]
    test = frame[frame["_test"]]
    feats = [c for c in FORECAST_FEATURES if c in frame.columns]
    X_train = train[feats].values.astype(float)
    y_train = train["target_aqi"].values.astype(float)
    X_test = test[feats].values.astype(float)
    y_test = test["target_aqi"].values.astype(float)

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
    feature_medians = {
        c: round(float(train[c].median()), 4) for c in feats}
    metadata = {
        "model_name": best_name,
        "task": "next_day_aqi_forecast",
        "features": feats,
        "feature_medians": feature_medians,
        "city_mean_aqi": {k: round(float(v), 2)
                          for k, v in city_means.items()},
        "global_mean_aqi": round(global_mean, 2),
        "metrics": results,
        "best_metrics": results[best_name],
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "dataset": os.path.basename(dataset_path),
    }
    with open(os.path.join(MODEL_DIR, "model_metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"\nBest model: {best_name} -> saved to {MODEL_DIR}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else BASE_DATASET)
