"""XGBoost-based churn prediction utilities for NeuralRetail."""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from loguru import logger
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

DATA_PATH = Path("data/processed/churn_cleaned.csv")
MODEL_PATH = Path("artifacts/models/churn_model.joblib")
PREDICTIONS_PATH = Path("data/processed/churn_predictions.csv")
TARGET_COLUMN = "Churn"
TEST_SIZE = 0.2
RANDOM_STATE = 42


def train_model(data_path: Path | str = DATA_PATH) -> tuple[Pipeline, pd.DataFrame, pd.Series]:
    """Load churn data, build a preprocessing pipeline, and train an XGBoost classifier."""

    logger.info("Loading churn dataset from {}", data_path)
    dataframe = pd.read_csv(data_path)

    if TARGET_COLUMN not in dataframe.columns:
        raise ValueError(f"Target column '{TARGET_COLUMN}' not found in dataset.")

    dataframe = dataframe.copy()
    dataframe[TARGET_COLUMN] = _encode_target(dataframe[TARGET_COLUMN])

    features = dataframe.drop(columns=[TARGET_COLUMN])
    target = dataframe[TARGET_COLUMN]
    logger.info("Prepared churn dataset with {} rows and {} feature columns", len(features), len(features.columns))

    X_train, X_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=target,
    )
    logger.info("Split churn data into {} training rows and {} test rows", len(X_train), len(X_test))

    model = _build_training_pipeline(X_train)
    logger.info("Training XGBoost churn classifier")
    model.fit(X_train, y_train)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    logger.info("Saved trained churn model to {}", MODEL_PATH)
    return model, X_test, y_test


def evaluate_model(model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> float:
    """Evaluate the churn model with ROC-AUC."""

    logger.info("Evaluating churn model on {} test rows", len(X_test))
    churn_probabilities = model.predict_proba(X_test)[:, 1]
    roc_auc = roc_auc_score(y_test, churn_probabilities)
    logger.info("Churn model evaluation completed with ROC-AUC {:.4f}", roc_auc)
    return float(roc_auc)


def predict(
    model: Pipeline,
    features: pd.DataFrame,
    *,
    include_labels: bool = True,
    output_path: Path | str = PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Generate churn predictions and save them to disk."""

    logger.info("Generating churn predictions for {} rows", len(features))
    churn_probabilities = model.predict_proba(features)[:, 1]

    predictions_df = features.copy()
    predictions_df["churn_probability"] = churn_probabilities

    if include_labels:
        predictions_df["predicted_churn"] = (predictions_df["churn_probability"] >= 0.5).astype(int)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    predictions_df.to_csv(output_path, index=False)
    logger.info("Saved churn predictions to {}", output_path)
    return predictions_df


def _build_training_pipeline(features: pd.DataFrame) -> Pipeline:
    """Create a reusable preprocessing and modeling pipeline."""

    numeric_columns = features.select_dtypes(include=["number", "bool"]).columns.tolist()
    categorical_columns = features.select_dtypes(exclude=["number", "bool"]).columns.tolist()
    logger.info(
        "Building churn pipeline with {} numeric columns and {} categorical columns",
        len(numeric_columns),
        len(categorical_columns),
    )

    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", numeric_transformer, numeric_columns),
            ("categorical", categorical_transformer, categorical_columns),
        ]
    )

    classifier = XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=RANDOM_STATE,
    )

    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", classifier),
        ]
    )


def _encode_target(target: pd.Series) -> pd.Series:
    """Convert common churn labels into binary targets."""

    normalized_target = target.astype(str).str.strip().str.lower()
    mapping = {"yes": 1, "no": 0, "1": 1, "0": 0, "true": 1, "false": 0}
    encoded_target = normalized_target.map(mapping)

    if encoded_target.isna().any():
        invalid_labels = sorted(normalized_target[encoded_target.isna()].unique().tolist())
        raise ValueError(f"Unsupported churn labels found: {invalid_labels}")

    return encoded_target.astype(int)
