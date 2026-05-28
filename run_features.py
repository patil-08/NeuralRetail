from src.data_ingestion.ingest import load_data, clean_data, save_data
from src.feature_engineering.features import feature_engineering_pipeline

# Load data
df = load_data("temperature.csv")

# Clean data
df = clean_data(df)

# Feature engineering
df = feature_engineering_pipeline(df)

# Save output
path = save_data(df, "temperature_featured.csv")

print("Saved to:", path)