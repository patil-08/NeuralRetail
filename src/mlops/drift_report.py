"""Generate Evidently AI drift reports for NeuralRetail customer data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from evidently import ColumnMapping
from evidently.metric_preset import DataDriftPreset
from evidently.report import Report

CHURN_DATA_PATH = Path("data/processed/churn_cleaned.csv")
REPORTS_DIR = Path("outputs/reports")
DRIFT_REPORT_PATH = REPORTS_DIR / "churn_drift_report.html"
DRIFT_SUMMARY_PATH = REPORTS_DIR / "churn_drift_summary.json"
NUMERIC_COLUMNS = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]
TARGET_COLUMN = "Churn"


def _load_churn_data() -> pd.DataFrame:
    """Load the processed churn dataset used for drift monitoring."""

    if not CHURN_DATA_PATH.exists():
        raise FileNotFoundError(f"Churn data not found: {CHURN_DATA_PATH}")

    data = pd.read_csv(CHURN_DATA_PATH)
    for column in NUMERIC_COLUMNS:
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce")
    return data


def _split_reference_current(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split one dataset into reference and current windows for local demo monitoring."""

    if len(data) < 100:
        raise ValueError("At least 100 rows are required to build a drift report.")

    midpoint = len(data) // 2
    reference_data = data.iloc[:midpoint].copy()
    current_data = data.iloc[midpoint:].copy()
    return reference_data, current_data


def _build_column_mapping(data: pd.DataFrame) -> ColumnMapping:
    """Describe numerical, categorical, and target columns for Evidently."""

    numeric_features = [column for column in NUMERIC_COLUMNS if column in data.columns]
    ignored_columns = {"customerID", TARGET_COLUMN}
    categorical_features = [
        column
        for column in data.columns
        if column not in numeric_features and column not in ignored_columns
    ]

    return ColumnMapping(
        target=TARGET_COLUMN if TARGET_COLUMN in data.columns else None,
        numerical_features=numeric_features,
        categorical_features=categorical_features,
    )


def generate_drift_report() -> Path:
    """Generate and save an Evidently data drift report."""

    data = _load_churn_data()
    reference_data, current_data = _split_reference_current(data)
    column_mapping = _build_column_mapping(data)

    report = Report(metrics=[DataDriftPreset()])
    report.run(
        reference_data=reference_data,
        current_data=current_data,
        column_mapping=column_mapping,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report.save_html(str(DRIFT_REPORT_PATH))
    DRIFT_SUMMARY_PATH.write_text(report.json(), encoding="utf-8")
    return DRIFT_REPORT_PATH


def main() -> None:
    """CLI entrypoint."""

    report_path = generate_drift_report()
    print(f"Saved Evidently drift report to {report_path}")
    print(f"Saved drift summary JSON to {DRIFT_SUMMARY_PATH}")


if __name__ == "__main__":
    main()
