"""SQLAlchemy database models and session management for NeuralRetail."""

from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    Text,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from src.config.settings import get_settings

# Load settings
settings = get_settings()

# Base class
Base = declarative_base()

# Database engine
engine = create_engine(
    settings.resolved_database_url,
    connect_args={"check_same_thread": False}
    if settings.resolved_database_url.startswith("sqlite")
    else {},
    pool_pre_ping=True,
)

# Session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# -----------------------------
# TABLE: Demand Forecast
# -----------------------------
class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    predicted_value = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# -----------------------------
# TABLE: Churn Prediction
# -----------------------------
class ChurnPrediction(Base):
    __tablename__ = "churn_predictions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(255), nullable=False, index=True)
    features_json = Column(Text, nullable=True)
    churn_probability = Column(Float, nullable=False)
    prediction = Column(Integer, nullable=False)
    top_reasons = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# -----------------------------
# TABLE: Customer Segment
# -----------------------------
class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(255), nullable=False, index=True)
    segment_id = Column(Integer, nullable=False, index=True)
    segment_name = Column(String(255), nullable=False)
    tenure = Column(Float, nullable=True)
    monthly_charges = Column(Float, nullable=True)
    total_charges = Column(Float, nullable=True)
    churn = Column(String(50), nullable=True)
    features_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# -----------------------------
# INIT DB
# -----------------------------
def init_db():
    """Create all tables in database."""
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_schema()


def _migrate_sqlite_schema():
    """Add new nullable columns to existing SQLite tables without dropping data."""

    if not settings.resolved_database_url.startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "churn_predictions" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("churn_predictions")
    }
    migrations = {
        "features_json": "ALTER TABLE churn_predictions ADD COLUMN features_json TEXT",
        "top_reasons": "ALTER TABLE churn_predictions ADD COLUMN top_reasons TEXT",
    }

    with engine.begin() as connection:
        for column_name, statement in migrations.items():
            if column_name not in existing_columns:
                connection.execute(text(statement))
