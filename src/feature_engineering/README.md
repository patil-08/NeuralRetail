# Feature Engineering

This module prepares reusable features for forecasting, segmentation, churn, and pricing intelligence.

## Current Capabilities

- Create RFM features when transaction columns exist
- Create time-based features from a valid date column
- Create lag features for forecasting targets
- Handle missing values safely
- Skip unavailable feature groups gracefully with logs

## Main Functions

- `create_rfm_features(df)`
- `create_time_features(df)`
- `create_lag_features(df)`
- `feature_engineering_pipeline(df)`
