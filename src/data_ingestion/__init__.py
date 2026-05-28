"""Data ingestion module."""

from src.data_ingestion.ingest import clean_data, load_data, save_data

__all__ = ["load_data", "clean_data", "save_data"]
