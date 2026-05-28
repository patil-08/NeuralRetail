"""Evaluate NeuralRetail models and write metrics for reporting/dashboard use."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import mlflow
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.models import churn as churn_model
from src.models import forecast_simple

METRICS_DIR = Path("outputs/metrics")
CHURN_METRICS_PATH = METRICS_DIR / "churn_metrics.json"
FORECAST_METRICS_PATH = METRICS_DIR / "forecast_metrics.json"
SUMMARY_METRICS_PATH = METRICS_DIR / "model_metrics.json"
FORECAST_EVALUATION_PATH = Path("data/processed/forecast_evaluation.csv")
CHURN_EVALUATION_PATH = Path("data/processed/churn_evaluation.csv")
FORECAST_MODEL_PATH = Path("artifacts/models/arima_model.joblib")
CHURN_MODEL_PATH = Path("artifacts/models/churn_model.joblib")
MLFLOW_EXPERIMENT_NAME = "NeuralRetail Model Evaluation"


def evaluate_churn() -> dict:
    """Train and evaluate the churn model on a stratified holdout split."""

    model, X_test, y_test = churn_model.train_model()
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    evaluation_df = X_test.copy()
    evaluation_df["actual_churn"] = y_test.values
    evaluation_df["churn_probability"] = probabilities
    evaluation_df["predicted_churn"] = predictions
    CHURN_EVALUATION_PATH.parent.mkdir(parents=True, exist_ok=True)
    evaluation_df.to_csv(CHURN_EVALUATION_PATH, index=False)

    report = classification_report(y_test, predictions, output_dict=True, zero_division=0)
    return {
        "model": "XGBoost churn classifier",
        "evaluated_at": datetime.utcnow().isoformat(),
        "test_rows": int(len(y_test)),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "classification_report": report,
        "evaluation_predictions_path": str(CHURN_EVALUATION_PATH),
    }


def evaluate_forecast() -> dict:
    """Train and evaluate the ARIMA forecast model on the final 30 rows."""

    model, _train_df, test_df = forecast_simple.train_model()
    forecast_values = model.forecast(steps=len(test_df))
    forecast = pd.Series(list(forecast_values), index=test_df.index).astype(float)
    actual = test_df["Temp"].astype(float)

    evaluation_df = pd.DataFrame(
        {
            "Date": test_df.index.astype(str),
            "actual": actual.values,
            "forecast": forecast.values,
            "absolute_error": (actual - forecast).abs().values,
        }
    )
    FORECAST_EVALUATION_PATH.parent.mkdir(parents=True, exist_ok=True)
    evaluation_df.to_csv(FORECAST_EVALUATION_PATH, index=False)

    rmse = mean_squared_error(actual, forecast) ** 0.5
    return {
        "model": "ARIMA demand forecast",
        "evaluated_at": datetime.utcnow().isoformat(),
        "test_rows": int(len(test_df)),
        "horizon_days": int(len(test_df)),
        "mape_percent": round(float(mean_absolute_percentage_error(actual, forecast) * 100), 4),
        "mae": round(float(mean_absolute_error(actual, forecast)), 4),
        "rmse": round(float(rmse), 4),
        "evaluation_predictions_path": str(FORECAST_EVALUATION_PATH),
    }


def write_json(path: Path, payload: dict) -> None:
    """Write a JSON payload with stable formatting."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def log_metrics_to_mlflow(churn_metrics: dict, forecast_metrics: dict) -> None:
    """Log evaluation metrics and artifacts to a local MLflow experiment."""

    mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)

    with mlflow.start_run(run_name="churn_model_evaluation"):
        mlflow.log_param("model_type", churn_metrics["model"])
        mlflow.log_metric("accuracy", churn_metrics["accuracy"])
        mlflow.log_metric("roc_auc", churn_metrics["roc_auc"])
        mlflow.log_metric("precision", churn_metrics["precision"])
        mlflow.log_metric("recall", churn_metrics["recall"])
        mlflow.log_metric("f1_score", churn_metrics["f1_score"])
        mlflow.log_metric("test_rows", churn_metrics["test_rows"])

        for path in [CHURN_METRICS_PATH, CHURN_EVALUATION_PATH, CHURN_MODEL_PATH]:
            if path.exists():
                mlflow.log_artifact(str(path))

    with mlflow.start_run(run_name="forecast_model_evaluation"):
        mlflow.log_param("model_type", forecast_metrics["model"])
        mlflow.log_metric("mape_percent", forecast_metrics["mape_percent"])
        mlflow.log_metric("mae", forecast_metrics["mae"])
        mlflow.log_metric("rmse", forecast_metrics["rmse"])
        mlflow.log_metric("horizon_days", forecast_metrics["horizon_days"])
        mlflow.log_metric("test_rows", forecast_metrics["test_rows"])

        for path in [FORECAST_METRICS_PATH, FORECAST_EVALUATION_PATH, FORECAST_MODEL_PATH]:
            if path.exists():
                mlflow.log_artifact(str(path))


def main() -> None:
    """Evaluate all available project models."""

    churn_metrics = evaluate_churn()
    forecast_metrics = evaluate_forecast()
    summary = {
        "generated_at": datetime.utcnow().isoformat(),
        "churn": churn_metrics,
        "forecast": forecast_metrics,
    }

    write_json(CHURN_METRICS_PATH, churn_metrics)
    write_json(FORECAST_METRICS_PATH, forecast_metrics)
    write_json(SUMMARY_METRICS_PATH, summary)
    log_metrics_to_mlflow(churn_metrics, forecast_metrics)

    print(f"Saved churn metrics to {CHURN_METRICS_PATH}")
    print(f"Saved forecast metrics to {FORECAST_METRICS_PATH}")
    print(f"Saved combined metrics to {SUMMARY_METRICS_PATH}")
    print(f"Logged MLflow runs to experiment: {MLFLOW_EXPERIMENT_NAME}")


if __name__ == "__main__":
    main()
