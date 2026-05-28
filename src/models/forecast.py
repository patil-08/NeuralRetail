"""Prophet-based demand forecasting utilities for NeuralRetail."""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from loguru import logger
from prophet import Prophet

DATA_PATH = Path("data/processed/temperature_featured.csv")
PREDICTIONS_PATH = Path("data/processed/forecast_predictions.csv")
MODEL_PATH = Path("artifacts/models/prophet_forecast.joblib")
TEST_DAYS = 30


def train_model(data_path: Path | str = DATA_PATH) -> tuple[Prophet, pd.DataFrame, pd.DataFrame]:
    """Load time-series data, prepare it for Prophet, and train the model."""

    logger.info("Loading forecasting dataset from {}", data_path)
    dataframe = pd.read_csv(data_path)
    prepared_df = _prepare_prophet_dataframe(dataframe)

    if len(prepared_df) <= TEST_DAYS:
        raise ValueError(
            f"Dataset must contain more than {TEST_DAYS} rows for train/test split. "
            f"Received {len(prepared_df)} rows."
        )

    train_df = prepared_df.iloc[:-TEST_DAYS].copy()
    test_df = prepared_df.iloc[-TEST_DAYS:].copy()
    logger.info("Split dataset into {} training rows and {} test rows", len(train_df), len(test_df))

    model = Prophet()
    logger.info("Training Prophet model")
    model.fit(train_df)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    logger.info("Saved trained Prophet model to {}", MODEL_PATH)
    return model, train_df, test_df


def predict_future(
    model: Prophet,
    periods: int = TEST_DAYS,
    history_df: pd.DataFrame | None = None,
    output_path: Path | str = PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Generate future predictions and save the resulting forecast."""

    logger.info("Generating {} future predictions", periods)

    if history_df is not None:
        future_df = model.make_future_dataframe(periods=periods, freq=_infer_frequency(history_df))
    else:
        future_df = model.make_future_dataframe(periods=periods)

    forecast_df = model.predict(future_df)
    prediction_columns = ["ds", "yhat", "yhat_lower", "yhat_upper"]
    predictions = forecast_df[prediction_columns].tail(periods).copy()

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(output_path, index=False)
    logger.info("Saved forecast predictions to {}", output_path)
    return predictions


def evaluate_model(
    model: Prophet,
    test_df: pd.DataFrame,
    *,
    save_predictions: bool = True,
    output_path: Path | str = PREDICTIONS_PATH,
) -> float:
    """Evaluate the Prophet model on the test window using MAPE."""

    logger.info("Evaluating Prophet model on {} test rows", len(test_df))
    predictions = model.predict(test_df[["ds"]])

    evaluation_df = test_df[["ds", "y"]].copy()
    evaluation_df["yhat"] = predictions["yhat"].values
    evaluation_df["yhat_lower"] = predictions["yhat_lower"].values
    evaluation_df["yhat_upper"] = predictions["yhat_upper"].values

    mape = _calculate_mape(evaluation_df["y"], evaluation_df["yhat"])
    logger.info("Model evaluation completed with MAPE {:.4f}", mape)

    if save_predictions:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        evaluation_df.to_csv(output_path, index=False)
        logger.info("Saved evaluation predictions to {}", output_path)

    return mape


def _prepare_prophet_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Standardize raw columns into Prophet's expected ``ds`` and ``y`` format."""

    date_column = _find_column(dataframe, ("ds", "date", "Date", "order_date", "transaction_date"))
    target_column = _find_column(dataframe, ("y", "Temp", "temp", "sales", "revenue", "demand", "quantity"))

    if date_column is None:
        raise ValueError("Could not find a date column for forecasting.")
    if target_column is None:
        raise ValueError("Could not find a target column for forecasting.")

    logger.info("Preparing Prophet dataframe using date='{}' and target='{}'", date_column, target_column)

    prepared_df = dataframe.copy()
    prepared_df[date_column] = pd.to_datetime(prepared_df[date_column], errors="coerce")
    prepared_df[target_column] = pd.to_numeric(prepared_df[target_column], errors="coerce")
    prepared_df = prepared_df.rename(columns={date_column: "ds", target_column: "y"})
    prepared_df = prepared_df[["ds", "y"]].dropna().sort_values("ds").reset_index(drop=True)

    if prepared_df.empty:
        raise ValueError("Prepared Prophet dataframe is empty after cleaning.")

    return prepared_df


def _find_column(dataframe: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    """Return the first matching column from a list of candidates."""

    lower_to_original = {column.lower(): column for column in dataframe.columns}
    for candidate in candidates:
        if candidate.lower() in lower_to_original:
            return lower_to_original[candidate.lower()]
    return None


def _infer_frequency(history_df: pd.DataFrame) -> str:
    """Infer a pandas frequency string for future forecasting."""

    inferred_frequency = pd.infer_freq(history_df["ds"])
    if inferred_frequency is None:
        logger.warning("Could not infer time-series frequency. Falling back to daily frequency.")
        return "D"
    return inferred_frequency


def _calculate_mape(actual: pd.Series, predicted: pd.Series) -> float:
    """Calculate Mean Absolute Percentage Error while safely handling zero targets."""

    evaluation_df = pd.DataFrame({"actual": actual, "predicted": predicted}).dropna()
    non_zero_actual = evaluation_df[evaluation_df["actual"] != 0]

    if non_zero_actual.empty:
        logger.warning("MAPE could not be computed because all actual values are zero")
        return 0.0

    absolute_percentage_error = (
        (non_zero_actual["actual"] - non_zero_actual["predicted"]).abs() / non_zero_actual["actual"].abs()
    )
    return float(absolute_percentage_error.mean() * 100)
