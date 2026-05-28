"""Dataset ingestion utilities for NeuralRetail."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd
from loguru import logger

RAW_DATA_DIR = Path("data/raw")
PROCESSED_DATA_DIR = Path("data/processed")
DEFAULT_DATE_HINTS = ("date", "time", "timestamp", "_at")


def load_data(file_name: str, data_dir: Path | str = RAW_DATA_DIR, **read_csv_kwargs) -> pd.DataFrame:
    """Load a CSV dataset from the raw data directory.

    Parameters
    ----------
    file_name:
        Name of the CSV file to load.
    data_dir:
        Directory that contains raw datasets.
    **read_csv_kwargs:
        Extra keyword arguments forwarded to ``pandas.read_csv``.
    """

    data_path = Path(data_dir) / file_name
    logger.info("Loading dataset from {}", data_path)

    if not data_path.exists():
        raise FileNotFoundError(f"Dataset not found: {data_path}")

    if data_path.suffix.lower() != ".csv":
        raise ValueError(f"Expected a CSV file, received: {data_path.name}")

    dataframe = pd.read_csv(data_path, **read_csv_kwargs)
    logger.info("Loaded dataset with {} rows and {} columns", len(dataframe), len(dataframe.columns))
    return dataframe


def clean_data(dataframe: pd.DataFrame, date_columns: Iterable[str] | None = None) -> pd.DataFrame:
    """Clean a retail dataset with safe defaults.

    Cleaning rules:
    - remove duplicate rows
    - trim text columns
    - convert date columns to datetime
    - fill missing numeric values with median
    - fill missing categorical values with mode, or ``unknown`` if mode is unavailable
    """

    if dataframe.empty:
        logger.warning("Received an empty dataframe for cleaning")
        return dataframe.copy()

    cleaned_df = dataframe.copy()
    original_shape = cleaned_df.shape
    logger.info("Starting data cleaning for shape {}", original_shape)

    cleaned_df.columns = [column.strip() for column in cleaned_df.columns]
    cleaned_df = cleaned_df.drop_duplicates().reset_index(drop=True)

    _strip_text_columns(cleaned_df)
    inferred_date_columns = _detect_date_columns(cleaned_df, date_columns)
    _convert_date_columns(cleaned_df, inferred_date_columns)
    _handle_missing_values(cleaned_df)

    logger.info(
        "Finished cleaning. Shape changed from {} to {}",
        original_shape,
        cleaned_df.shape,
    )
    return cleaned_df


def save_data(
    dataframe: pd.DataFrame,
    file_name: str,
    output_dir: Path | str = PROCESSED_DATA_DIR,
    *,
    index: bool = False,
) -> Path:
    """Save a cleaned dataframe to the processed data directory."""

    output_path = Path(output_dir) / file_name
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Saving cleaned dataset to {}", output_path)
    dataframe.to_csv(output_path, index=index)
    logger.info("Saved dataset with {} rows and {} columns", len(dataframe), len(dataframe.columns))
    return output_path


def _strip_text_columns(dataframe: pd.DataFrame) -> None:
    """Remove leading and trailing spaces from text columns."""

    text_columns = dataframe.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        dataframe[column] = dataframe[column].apply(lambda value: value.strip() if isinstance(value, str) else value)


def _detect_date_columns(dataframe: pd.DataFrame, date_columns: Iterable[str] | None) -> list[str]:
    """Find date columns from explicit input or common retail naming patterns."""

    if date_columns is not None:
        valid_date_columns = [column for column in date_columns if column in dataframe.columns]
        missing_columns = sorted(set(date_columns) - set(valid_date_columns))
        if missing_columns:
            logger.warning("Ignored missing date columns: {}", missing_columns)
        return valid_date_columns

    inferred = [
        column
        for column in dataframe.columns
        if any(date_hint in column.lower() for date_hint in DEFAULT_DATE_HINTS)
    ]
    logger.info("Detected date columns: {}", inferred or "none")
    return inferred


def _convert_date_columns(dataframe: pd.DataFrame, date_columns: Iterable[str]) -> None:
    """Convert date-like columns to pandas datetime."""

    for column in date_columns:
        logger.info("Converting column '{}' to datetime", column)
        dataframe[column] = pd.to_datetime(dataframe[column], errors="coerce")


def _handle_missing_values(dataframe: pd.DataFrame) -> None:
    """Apply simple but reliable missing value handling."""

    numeric_columns = dataframe.select_dtypes(include=["number"]).columns
    categorical_columns = dataframe.select_dtypes(include=["object", "string", "category"]).columns

    for column in numeric_columns:
        missing_count = int(dataframe[column].isna().sum())
        if missing_count == 0:
            continue

        fill_value = dataframe[column].median()
        logger.info("Filling {} missing values in numeric column '{}' with median {}", missing_count, column, fill_value)
        dataframe[column] = dataframe[column].fillna(fill_value)

    for column in categorical_columns:
        missing_count = int(dataframe[column].isna().sum())
        if missing_count == 0:
            continue

        mode = dataframe[column].mode(dropna=True)
        fill_value = mode.iloc[0] if not mode.empty else "unknown"
        logger.info(
            "Filling {} missing values in categorical column '{}' with '{}'",
            missing_count,
            column,
            fill_value,
        )
        dataframe[column] = dataframe[column].fillna(fill_value)
