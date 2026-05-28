# Models

This module contains training pipelines for Prophet, LSTM, clustering models, churn models, and optimization logic.

## Current Capabilities

- Prophet-based univariate demand forecasting
- XGBoost-based churn prediction
- Automatic `date -> ds` and `target -> y` standardization
- Train/test split using the last 30 days
- Train/test split using an 80/20 ratio for churn modeling
- MAPE-based evaluation
- ROC-AUC-based classification evaluation
- Model artifact and prediction export

## Main Functions

- `train_model()`
- `predict_future()`
- `evaluate_model()`
