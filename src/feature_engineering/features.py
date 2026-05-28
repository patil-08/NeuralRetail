"""Reusable feature engineering helpers for retail and time-series datasets."""

from __future__ import annotations

from typing import Iterable

import pandas as pd
from loguru import logger

DEFAULT_CUSTOMER_ID_CANDIDATES = ("customer_id", "customerid", "customer", "client_id")
DEFAULT_DATE_CANDIDATES = ("order_date", "transaction_date", "invoice_date", "date", "ds")
DEFAULT_MONETARY_CANDIDATES = ("sales", "revenue", "amount", "price", "total_amount", "total")
DEFAULT_TARGET_CANDIDATES = ("sales", "revenue", "demand", "quantity", "units_sold", "y")


def create_rfm_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create Recency, Frequency, and Monetary features when transaction columns exist."""

    if df.empty:
        logger.warning("RFM step skipped because the dataframe is empty")
        return df.copy()

    feature_df = df.copy()
    customer_col = _find_first_matching_column(feature_df, DEFAULT_CUSTOMER_ID_CANDIDATES)
    date_col = _find_first_matching_column(feature_df, DEFAULT_DATE_CANDIDATES)
    monetary_col = _find_first_matching_column(feature_df, DEFAULT_MONETARY_CANDIDATES)

    required_columns = {"customer": customer_col, "date": date_col, "monetary": monetary_col}
    missing_requirements = [name for name, column in required_columns.items() if column is None]
    if missing_requirements:
        logger.info("Skipping RFM creation because required columns are missing: {}", missing_requirements)
        return feature_df

    logger.info(
        "Creating RFM features using customer='{}', date='{}', monetary='{}'",
        customer_col,
        date_col,
        monetary_col,
    )

    feature_df[date_col] = pd.to_datetime(feature_df[date_col], errors="coerce")
    feature_df[monetary_col] = pd.to_numeric(feature_df[monetary_col], errors="coerce")

    valid_transactions = feature_df.dropna(subset=[customer_col, date_col, monetary_col]).copy()
    if valid_transactions.empty:
        logger.warning("Skipping RFM creation because no valid transactions remain after type conversion")
        return feature_df

    reference_date = valid_transactions[date_col].max() + pd.Timedelta(days=1)
    rfm = (
        valid_transactions.groupby(customer_col)
        .agg(
            recency=(date_col, lambda series: (reference_date - series.max()).days),
            frequency=(date_col, "count"),
            monetary=(monetary_col, "sum"),
        )
        .reset_index()
    )

    feature_df = feature_df.merge(rfm, on=customer_col, how="left")
    _fill_numeric_missing(feature_df, ["recency", "frequency", "monetary"])
    logger.info("RFM feature creation completed")
    return feature_df


def create_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create day, month, weekday, and related features from a detected date column."""

    if df.empty:
        logger.warning("Time feature step skipped because the dataframe is empty")
        return df.copy()

    feature_df = df.copy()
    date_col = _find_first_matching_column(feature_df, DEFAULT_DATE_CANDIDATES)
    if date_col is None:
        logger.info("Skipping time feature creation because no date column was found")
        return feature_df

    logger.info("Creating time-based features from '{}'", date_col)
    feature_df[date_col] = pd.to_datetime(feature_df[date_col], errors="coerce")

    feature_df["day"] = feature_df[date_col].dt.day
    feature_df["month"] = feature_df[date_col].dt.month
    feature_df["weekday"] = feature_df[date_col].dt.weekday
    feature_df["weekofyear"] = feature_df[date_col].dt.isocalendar().week.astype("Int64")
    feature_df["is_weekend"] = feature_df["weekday"].isin([5, 6]).astype("Int64")

    _fill_numeric_missing(feature_df, ["day", "month", "weekday", "weekofyear", "is_weekend"])
    logger.info("Time-based feature creation completed")
    return feature_df


def create_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create lag features for common forecasting targets when date and target columns exist."""

    if df.empty:
        logger.warning("Lag feature step skipped because the dataframe is empty")
        return df.copy()

    feature_df = df.copy()
    date_col = _find_first_matching_column(feature_df, DEFAULT_DATE_CANDIDATES)
    target_col = _find_first_matching_column(feature_df, DEFAULT_TARGET_CANDIDATES)

    if date_col is None or target_col is None:
        logger.info(
            "Skipping lag feature creation because date or target column is missing: date='{}', target='{}'",
            date_col,
            target_col,
        )
        return feature_df

    logger.info("Creating lag features from date='{}' and target='{}'", date_col, target_col)
    feature_df[date_col] = pd.to_datetime(feature_df[date_col], errors="coerce")
    feature_df[target_col] = pd.to_numeric(feature_df[target_col], errors="coerce")

    group_col = _find_first_matching_column(feature_df, ("product_id", "product", "sku", "item_id", "store_id"))
    sort_columns = [date_col]
    if group_col is not None:
        sort_columns = [group_col, date_col]
        feature_df = feature_df.sort_values(sort_columns).copy()
        feature_df["lag_t_1"] = feature_df.groupby(group_col)[target_col].shift(1)
        feature_df["lag_t_7"] = feature_df.groupby(group_col)[target_col].shift(7)
        logger.info("Lag features were grouped by '{}'", group_col)
    else:
        feature_df = feature_df.sort_values(sort_columns).copy()
        feature_df["lag_t_1"] = feature_df[target_col].shift(1)
        feature_df["lag_t_7"] = feature_df[target_col].shift(7)

    _fill_numeric_missing(feature_df, ["lag_t_1", "lag_t_7"])
    logger.info("Lag feature creation completed")
    return feature_df


def feature_engineering_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """Run the full feature engineering flow in a safe, reusable order."""

    logger.info("Starting feature engineering pipeline with shape {}", df.shape)
    feature_df = create_rfm_features(df)
    feature_df = create_time_features(feature_df)
    feature_df = create_lag_features(feature_df)
    feature_df = _fill_remaining_missing_values(feature_df)
    logger.info("Feature engineering pipeline finished with shape {}", feature_df.shape)
    return feature_df


def _find_first_matching_column(df: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    """Return the first matching column name using case-insensitive comparison."""

    lower_to_original = {column.lower(): column for column in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_to_original:
            return lower_to_original[candidate.lower()]
    return None


def _fill_numeric_missing(df: pd.DataFrame, columns: Iterable[str]) -> None:
    """Fill missing values in numeric columns with median, then zero as a safe fallback."""

    for column in columns:
        if column not in df.columns:
            continue

        missing_count = int(df[column].isna().sum())
        if missing_count == 0:
            continue

        median_value = df[column].median()
        fill_value = 0 if pd.isna(median_value) else median_value
        logger.info("Filling {} missing values in '{}' with {}", missing_count, column, fill_value)
        df[column] = df[column].fillna(fill_value)


def _fill_remaining_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Clean up any remaining missing values after feature generation."""

    feature_df = df.copy()

    numeric_columns = feature_df.select_dtypes(include=["number"]).columns
    categorical_columns = feature_df.select_dtypes(include=["object", "string", "category"]).columns

    for column in numeric_columns:
        if feature_df[column].isna().sum() == 0:
            continue

        median_value = feature_df[column].median()
        fill_value = 0 if pd.isna(median_value) else median_value
        feature_df[column] = feature_df[column].fillna(fill_value)

    for column in categorical_columns:
        if feature_df[column].isna().sum() == 0:
            continue

        mode = feature_df[column].mode(dropna=True)
        fill_value = mode.iloc[0] if not mode.empty else "unknown"
        feature_df[column] = feature_df[column].fillna(fill_value)

    return feature_df
