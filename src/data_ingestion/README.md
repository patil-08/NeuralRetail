# Data Ingestion

This module contains the first retail ingestion pipeline.

## Current Capabilities

- Read CSV files from `data/raw/`
- Clean duplicate and missing values
- Convert date-like columns to datetime
- Save cleaned output to `data/processed/`
- Log each ingestion step for easier debugging

## Main Functions

- `load_data()`: reads a CSV file into a pandas DataFrame
- `clean_data()`: applies basic production-safe cleaning rules
- `save_data()`: writes the cleaned DataFrame to the processed layer
