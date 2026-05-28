"""FastAPI entrypoint for NeuralRetail."""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import hmac
import json
import os
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from loguru import logger
from pydantic import BaseModel, ConfigDict
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.config.settings import get_settings
from src.db.models import init_db, DemandForecast, ChurnPrediction, CustomerSegment
from src.db.database import SessionLocal

settings = get_settings()

ARIMA_MODEL_PATH = Path("artifacts/models/arima_model.joblib")
CHURN_MODEL_PATH = Path("artifacts/models/churn_model.joblib")
CHURN_DATA_PATH = Path("data/processed/churn_cleaned.csv")
SEGMENTS_OUTPUT_PATH = Path("data/processed/customer_segments.csv")
FORECAST_HORIZON = 30
SEGMENT_COUNT = 3
SEGMENT_FEATURES = ["tenure", "MonthlyCharges", "TotalCharges"]
INVENTORY_ITEMS = [
    {
        "sku": "SKU-001",
        "product_name": "Smart Retail Sensor",
        "current_stock": 20,
        "safety_stock": 15,
        "lead_time_days": 7,
    },
    {
        "sku": "SKU-002",
        "product_name": "Checkout Scanner",
        "current_stock": 58,
        "safety_stock": 20,
        "lead_time_days": 10,
    },
    {
        "sku": "SKU-003",
        "product_name": "Shelf Label Pack",
        "current_stock": 12,
        "safety_stock": 25,
        "lead_time_days": 5,
    },
    {
        "sku": "SKU-004",
        "product_name": "Inventory Tag Bundle",
        "current_stock": 85,
        "safety_stock": 30,
        "lead_time_days": 14,
    },
]
CHURN_NUMERIC_FALLBACK_COLUMNS = {
    "SeniorCitizen",
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
}


# =======================
# SCHEMAS
# =======================
class DemandForecastItem(BaseModel):
    ds: str
    yhat: float


class DemandForecastResponse(BaseModel):
    horizon_days: int
    forecast: list[DemandForecastItem]


class ChurnPredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: dict


class ChurnPredictionResponse(BaseModel):
    churn_probability: float
    predicted_churn: int
    top_reasons: list[str]


class DemandHistoryItem(BaseModel):
    id: int
    date: str
    predicted_value: float
    created_at: str


class ChurnHistoryItem(BaseModel):
    id: int
    customer_id: str
    features: dict | None = None
    churn_probability: float
    prediction: int
    top_reasons: list[str] = []
    created_at: str


class CustomerSegmentItem(BaseModel):
    segment_id: int
    segment_name: str
    customer_count: int
    avg_tenure: float
    avg_monthly_charges: float
    avg_total_charges: float
    churn_rate: float
    description: str


class CustomerSegmentsResponse(BaseModel):
    segment_count: int
    total_customers: int
    segments: list[CustomerSegmentItem]


class CustomerSegmentHistoryItem(BaseModel):
    id: int
    customer_id: str
    segment_id: int
    segment_name: str
    tenure: float | None = None
    monthly_charges: float | None = None
    total_charges: float | None = None
    churn: str | None = None
    features: dict | None = None
    created_at: str


class InventoryReorderItem(BaseModel):
    sku: str
    product_name: str
    current_stock: int
    forecast_demand: int
    safety_stock: int
    reorder_quantity: int
    risk_level: str
    recommendation: str


class RevenueValueBand(BaseModel):
    band: str
    customer_count: int
    average_monthly_charges: float
    estimated_monthly_revenue: float


class RevenueSummaryResponse(BaseModel):
    total_customers: int
    average_monthly_charges: float
    estimated_monthly_revenue: float
    estimated_annual_revenue: float
    high_value_customers: int
    churn_risk_revenue: float
    value_bands: list[RevenueValueBand]


class AuthTokenRequest(BaseModel):
    username: str
    password: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


class AuthUserResponse(BaseModel):
    username: str
    role: str
    status: str


# =======================
# APP INIT
# =======================
app = FastAPI(title="NeuralRetail API", version="0.1.0")
bearer_scheme = HTTPBearer()


@app.on_event("startup")
def startup_event():
    init_db()
    logger.info("Database initialized")


# =======================
# MODEL LOADERS
# =======================
@lru_cache
def _load_arima_model():
    if ARIMA_MODEL_PATH.exists():
        return joblib.load(ARIMA_MODEL_PATH)
    return None


@lru_cache
def _load_churn_model():
    if CHURN_MODEL_PATH.exists():
        model = joblib.load(CHURN_MODEL_PATH)
        _repair_sklearn_model_compatibility(model)
        return model
    return None


def _repair_sklearn_model_compatibility(model) -> None:
    """Patch old sklearn artifacts so they can run on newer sklearn versions."""

    visited = set()

    def visit(obj) -> None:
        obj_id = id(obj)
        if obj_id in visited:
            return
        visited.add(obj_id)

        class_name = obj.__class__.__name__
        if class_name == "ColumnTransformer" and not hasattr(obj, "force_int_remainder_cols"):
            obj.force_int_remainder_cols = True
        if class_name in {"DecisionTreeClassifier", "RandomForestClassifier"} and not hasattr(
            obj,
            "monotonic_cst",
        ):
            obj.monotonic_cst = None

        if isinstance(obj, dict):
            children = obj.values()
        elif isinstance(obj, (list, tuple, set)):
            children = obj
        else:
            children = getattr(obj, "__dict__", {}).values()

        for child in children:
            if hasattr(child, "__dict__") or isinstance(child, (dict, list, tuple, set)):
                visit(child)

    visit(model)


def _get_model_columns(model) -> list[str] | None:
    feature_names = getattr(model, "feature_names_in_", None)
    if feature_names is None:
        return None
    return list(feature_names)


def _get_categorical_columns(model) -> set[str]:
    if not hasattr(model, "named_steps"):
        return set()

    preprocessor = model.named_steps.get("preprocessor")
    if preprocessor is None:
        return set()

    categorical_columns = set()
    transformers = getattr(preprocessor, "transformers_", None) or getattr(preprocessor, "transformers", [])

    for name, transformer, columns in transformers:
        if name == "remainder" or transformer == "drop":
            continue

        transformer_name = transformer.__class__.__name__.lower()
        nested_steps = getattr(transformer, "named_steps", {})
        has_encoder = "encoder" in nested_steps or "onehot" in transformer_name

        if name in {"cat", "categorical"} or has_encoder:
            categorical_columns.update(list(columns))

    return categorical_columns


def _prepare_churn_features(model, features: dict) -> pd.DataFrame:
    df = pd.DataFrame([features])

    model_columns = _get_model_columns(model)
    if model_columns is not None:
        df = df.reindex(columns=model_columns)

    categorical_columns = _get_categorical_columns(model)
    if not categorical_columns:
        categorical_columns = set(df.columns) - CHURN_NUMERIC_FALLBACK_COLUMNS

    numeric_columns = [col for col in df.columns if col not in categorical_columns]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    for col in categorical_columns:
        if col in df.columns:
            df[col] = df[col].fillna("missing").astype(str)

    return df


def _build_churn_reasons(features: dict, probability: float) -> list[str]:
    """Create simple business-readable churn reasons from customer inputs."""

    reasons = []

    tenure = pd.to_numeric(features.get("tenure"), errors="coerce")
    monthly_charges = pd.to_numeric(features.get("MonthlyCharges"), errors="coerce")
    contract = str(features.get("Contract", "")).strip().lower()
    tech_support = str(features.get("TechSupport", "")).strip().lower()
    online_security = str(features.get("OnlineSecurity", "")).strip().lower()
    payment_method = str(features.get("PaymentMethod", "")).strip().lower()
    internet_service = str(features.get("InternetService", "")).strip().lower()

    if pd.notna(tenure) and tenure < 12:
        reasons.append("Low tenure indicates the customer is still early in the relationship.")
    elif pd.notna(tenure) and tenure >= 48:
        reasons.append("Long tenure reduces churn risk because the customer has stayed for many months.")

    if contract == "month-to-month":
        reasons.append("Month-to-month contract increases churn risk because cancellation is easier.")
    elif contract in {"one year", "two year"}:
        reasons.append("Long-term contract reduces churn risk because the customer is more committed.")

    if pd.notna(monthly_charges) and monthly_charges >= 80:
        reasons.append("High monthly charges can increase churn risk if the customer feels cost pressure.")
    elif pd.notna(monthly_charges) and monthly_charges <= 40:
        reasons.append("Lower monthly charges can reduce churn risk because the plan is more affordable.")

    if tech_support == "no":
        reasons.append("No tech support may increase churn risk because service issues are harder to resolve.")
    elif tech_support == "yes":
        reasons.append("Tech support enabled can reduce churn risk by improving service experience.")

    if online_security == "no":
        reasons.append("No online security may increase churn risk for internet service customers.")
    elif online_security == "yes":
        reasons.append("Online security enabled can improve customer stickiness.")

    if payment_method == "electronic check":
        reasons.append("Electronic check customers often show higher churn risk in telecom churn datasets.")

    if internet_service == "fiber optic" and pd.notna(monthly_charges) and monthly_charges >= 80:
        reasons.append("Fiber optic with high monthly charges can be a higher-risk cost profile.")

    if not reasons:
        if probability >= 0.5:
            reasons.append("The model found a higher-risk combination of customer attributes.")
        else:
            reasons.append("The model found a lower-risk combination of customer attributes.")

    return reasons[:5]


def _load_json_object(raw_value: str | None) -> dict | None:
    if not raw_value:
        return None
    try:
        loaded = json.loads(raw_value)
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else None


def _load_json_list(raw_value: str | None) -> list[str]:
    if not raw_value:
        return []
    try:
        loaded = json.loads(raw_value)
    except json.JSONDecodeError:
        return []
    if not isinstance(loaded, list):
        return []
    return [str(item) for item in loaded]


def _json_safe_record(record: dict) -> dict:
    """Convert pandas/numpy missing values into JSON-safe None values."""

    return {
        key: None if pd.isna(value) else value
        for key, value in record.items()
    }


def _encode_churn_target(series: pd.Series) -> pd.Series:
    normalized = series.astype(str).str.strip().str.lower()
    return normalized.map({"yes": 1, "no": 0, "1": 1, "0": 0}).fillna(0).astype(int)


def _load_customer_data() -> pd.DataFrame:
    if not CHURN_DATA_PATH.exists():
        raise FileNotFoundError(f"Customer data not found: {CHURN_DATA_PATH}")
    return pd.read_csv(CHURN_DATA_PATH).copy()


@lru_cache
def _build_customer_segments() -> tuple[pd.DataFrame, pd.DataFrame]:
    customers = _load_customer_data()
    missing_columns = [column for column in SEGMENT_FEATURES if column not in customers.columns]
    if missing_columns:
        raise ValueError(f"Missing segmentation columns: {missing_columns}")

    for column in SEGMENT_FEATURES:
        customers[column] = pd.to_numeric(customers[column], errors="coerce")

    segment_input = customers[SEGMENT_FEATURES].fillna(customers[SEGMENT_FEATURES].median(numeric_only=True))
    scaled_features = StandardScaler().fit_transform(segment_input)
    customers["segment_id"] = KMeans(n_clusters=SEGMENT_COUNT, random_state=42, n_init=10).fit_predict(scaled_features)

    if "Churn" in customers.columns:
        customers["churn_flag"] = _encode_churn_target(customers["Churn"])
    else:
        customers["churn_flag"] = 0

    summary = (
        customers.groupby("segment_id")
        .agg(
            customer_count=("customerID", "count"),
            avg_tenure=("tenure", "mean"),
            avg_monthly_charges=("MonthlyCharges", "mean"),
            avg_total_charges=("TotalCharges", "mean"),
            churn_rate=("churn_flag", "mean"),
        )
        .reset_index()
    )

    ordered_segment_ids = summary.sort_values("avg_total_charges")["segment_id"].tolist()
    segment_names = {
        ordered_segment_ids[0]: "Value Watch",
        ordered_segment_ids[1]: "Growth Customers",
        ordered_segment_ids[2]: "Loyal High Value",
    }
    descriptions = {
        "Value Watch": "Lower lifetime value customers who need cost-aware retention offers.",
        "Growth Customers": "Mid-value customers with room for upsell and engagement campaigns.",
        "Loyal High Value": "Long-tenure, high-value customers who should be protected and rewarded.",
    }

    customers["segment_name"] = customers["segment_id"].map(segment_names)
    summary["segment_name"] = summary["segment_id"].map(segment_names)
    summary["description"] = summary["segment_name"].map(descriptions)
    summary = summary.sort_values("avg_total_charges").reset_index(drop=True)

    SEGMENTS_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    customers.drop(columns=["churn_flag"]).to_csv(SEGMENTS_OUTPUT_PATH, index=False)
    return customers, summary


def _save_customer_segments(customers: pd.DataFrame) -> None:
    """Refresh customer segment rows in SQLite."""

    db = SessionLocal()
    try:
        db.query(CustomerSegment).delete()
        for row in customers.itertuples(index=False):
            record = _json_safe_record(row._asdict())
            db.add(
                CustomerSegment(
                    customer_id=str(record.get("customerID", "unknown")),
                    segment_id=int(record.get("segment_id", 0)),
                    segment_name=str(record.get("segment_name", "Unknown")),
                    tenure=record.get("tenure"),
                    monthly_charges=record.get("MonthlyCharges"),
                    total_charges=record.get("TotalCharges"),
                    churn=None if record.get("Churn") is None else str(record.get("Churn")),
                    features_json=json.dumps(record),
                )
            )
        db.commit()
    finally:
        db.close()


def _forecast_inventory_demand() -> list[float]:
    """Return demand values used by the inventory optimizer."""

    model = _load_arima_model()
    if model is None:
        return [10, 20, 30, 40, 50] * 6

    try:
        return list(map(float, model.forecast(steps=FORECAST_HORIZON)))
    except Exception:
        return [10, 20, 30, 40, 50] * 6


def _build_inventory_reorder_recommendations() -> list[InventoryReorderItem]:
    """Create simple EOQ-style reorder recommendations from forecast demand."""

    demand_values = _forecast_inventory_demand()
    average_daily_demand = max(1.0, sum(demand_values) / len(demand_values))
    recommendations = []

    for index, item in enumerate(INVENTORY_ITEMS):
        sku_multiplier = 0.75 + (index * 0.18)
        forecast_demand = int(round(average_daily_demand * item["lead_time_days"] * sku_multiplier))
        reorder_quantity = max(
            0,
            forecast_demand + item["safety_stock"] - item["current_stock"],
        )
        stock_gap = forecast_demand + item["safety_stock"] - item["current_stock"]

        if stock_gap > item["safety_stock"]:
            risk_level = "High"
            recommendation = "Place reorder immediately to avoid stockout during lead time."
        elif stock_gap > 0:
            risk_level = "Medium"
            recommendation = "Plan replenishment soon to stay above safety stock."
        else:
            risk_level = "Low"
            recommendation = "No reorder needed now; current stock covers expected demand."

        recommendations.append(
            InventoryReorderItem(
                sku=item["sku"],
                product_name=item["product_name"],
                current_stock=item["current_stock"],
                forecast_demand=forecast_demand,
                safety_stock=item["safety_stock"],
                reorder_quantity=reorder_quantity,
                risk_level=risk_level,
                recommendation=recommendation,
            )
        )

    return recommendations


def _build_revenue_summary() -> RevenueSummaryResponse:
    """Calculate revenue intelligence KPIs from customer billing data."""

    customers = _load_customer_data()
    required_columns = {"MonthlyCharges", "TotalCharges", "tenure"}
    missing_columns = required_columns - set(customers.columns)
    if missing_columns:
        raise ValueError(f"Missing revenue columns: {sorted(missing_columns)}")

    customers["MonthlyCharges"] = pd.to_numeric(customers["MonthlyCharges"], errors="coerce").fillna(0)
    customers["TotalCharges"] = pd.to_numeric(customers["TotalCharges"], errors="coerce").fillna(0)
    customers["tenure"] = pd.to_numeric(customers["tenure"], errors="coerce").fillna(0)

    total_customers = int(len(customers))
    estimated_monthly_revenue = float(customers["MonthlyCharges"].sum())
    average_monthly_charges = float(customers["MonthlyCharges"].mean())
    high_value_threshold = float(customers["MonthlyCharges"].quantile(0.75))
    high_value_customers = int((customers["MonthlyCharges"] >= high_value_threshold).sum())

    if "Churn" in customers.columns:
        churn_flags = _encode_churn_target(customers["Churn"])
        churn_risk_revenue = float(customers.loc[churn_flags == 1, "MonthlyCharges"].sum())
    else:
        churn_risk_revenue = 0.0

    customers["value_band"] = pd.qcut(
        customers["MonthlyCharges"].rank(method="first"),
        q=3,
        labels=["Value", "Growth", "Premium"],
    )
    band_summary = (
        customers.groupby("value_band", observed=True)
        .agg(
            customer_count=("customerID", "count"),
            average_monthly_charges=("MonthlyCharges", "mean"),
            estimated_monthly_revenue=("MonthlyCharges", "sum"),
        )
        .reset_index()
    )

    value_bands = [
        RevenueValueBand(
            band=str(row.value_band),
            customer_count=int(row.customer_count),
            average_monthly_charges=round(float(row.average_monthly_charges), 2),
            estimated_monthly_revenue=round(float(row.estimated_monthly_revenue), 2),
        )
        for row in band_summary.itertuples(index=False)
    ]

    return RevenueSummaryResponse(
        total_customers=total_customers,
        average_monthly_charges=round(average_monthly_charges, 2),
        estimated_monthly_revenue=round(estimated_monthly_revenue, 2),
        estimated_annual_revenue=round(estimated_monthly_revenue * 12, 2),
        high_value_customers=high_value_customers,
        churn_risk_revenue=round(churn_risk_revenue, 2),
        value_bands=value_bands,
    )


def _base64url_encode(raw_value: bytes) -> str:
    """Encode bytes using JWT-compatible base64url without padding."""

    return base64.urlsafe_b64encode(raw_value).rstrip(b"=").decode("utf-8")


def _base64url_decode(raw_value: str) -> bytes:
    """Decode JWT-compatible base64url values."""

    padding = "=" * (-len(raw_value) % 4)
    return base64.urlsafe_b64decode(raw_value + padding)


def _create_jwt_token(username: str, role: str = "admin") -> str:
    """Create a compact HS256 JWT token for local API demos."""

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.jwt_expire_minutes)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }

    encoded_header = _base64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_payload = _base64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    signature = hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{encoded_header}.{encoded_payload}.{_base64url_encode(signature)}"


def _verify_jwt_token(token: str) -> dict:
    """Verify a local HS256 JWT token and return its payload."""

    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".")
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token format")

    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    expected_signature = hmac.new(
        settings.jwt_secret_key.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    supplied_signature = _base64url_decode(encoded_signature)

    if not hmac.compare_digest(expected_signature, supplied_signature):
        raise HTTPException(status_code=401, detail="Invalid token signature")

    try:
        payload = json.loads(_base64url_decode(encoded_payload))
    except json.JSONDecodeError:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    expires_at = int(payload.get("exp", 0))
    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=401, detail="Token expired")

    return payload


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    return _verify_jwt_token(credentials.credentials)


# =======================
# ROUTES
# =======================
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/token", response_model=AuthTokenResponse)
def auth_token(payload: AuthTokenRequest):
    if payload.username != "admin" or payload.password != "admin123":
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return AuthTokenResponse(
        access_token=_create_jwt_token(payload.username),
        expires_in_minutes=settings.jwt_expire_minutes,
    )


@app.get("/auth/me", response_model=AuthUserResponse)
def auth_me(current_user: dict = Depends(get_current_user)):
    return AuthUserResponse(
        username=str(current_user.get("sub")),
        role=str(current_user.get("role", "admin")),
        status="authenticated",
    )


@app.get("/predictions/demand/history", response_model=list[DemandHistoryItem])
def demand_history(limit: int = 30):
    db = SessionLocal()
    try:
        rows = db.query(DemandForecast).order_by(DemandForecast.created_at.desc()).limit(limit).all()
        return [
            DemandHistoryItem(
                id=row.id,
                date=row.date.isoformat(),
                predicted_value=float(row.predicted_value),
                created_at=row.created_at.isoformat(),
            )
            for row in rows
        ]
    finally:
        db.close()


@app.get("/predictions/churn/history", response_model=list[ChurnHistoryItem])
def churn_history(limit: int = 30):
    db = SessionLocal()
    try:
        rows = db.query(ChurnPrediction).order_by(ChurnPrediction.created_at.desc()).limit(limit).all()
        return [
            ChurnHistoryItem(
                id=row.id,
                customer_id=row.customer_id,
                features=_load_json_object(row.features_json),
                churn_probability=float(row.churn_probability),
                prediction=int(row.prediction),
                top_reasons=_load_json_list(row.top_reasons),
                created_at=row.created_at.isoformat(),
            )
            for row in rows
        ]
    finally:
        db.close()


@app.get("/segments/customers/history", response_model=list[CustomerSegmentHistoryItem])
def customer_segments_history(limit: int = 30):
    db = SessionLocal()
    try:
        rows = db.query(CustomerSegment).order_by(CustomerSegment.created_at.desc()).limit(limit).all()
        return [
            CustomerSegmentHistoryItem(
                id=row.id,
                customer_id=row.customer_id,
                segment_id=int(row.segment_id),
                segment_name=row.segment_name,
                tenure=row.tenure,
                monthly_charges=row.monthly_charges,
                total_charges=row.total_charges,
                churn=row.churn,
                features=_load_json_object(row.features_json),
                created_at=row.created_at.isoformat(),
            )
            for row in rows
        ]
    finally:
        db.close()


@app.get("/segments/customers", response_model=CustomerSegmentsResponse)
def customer_segments():
    try:
        customers, summary = _build_customer_segments()
        _save_customer_segments(customers.drop(columns=["churn_flag"], errors="ignore"))
        segments = [
            CustomerSegmentItem(
                segment_id=int(row.segment_id),
                segment_name=str(row.segment_name),
                customer_count=int(row.customer_count),
                avg_tenure=round(float(row.avg_tenure), 2),
                avg_monthly_charges=round(float(row.avg_monthly_charges), 2),
                avg_total_charges=round(float(row.avg_total_charges), 2),
                churn_rate=round(float(row.churn_rate), 4),
                description=str(row.description),
            )
            for row in summary.itertuples(index=False)
        ]
        return CustomerSegmentsResponse(
            segment_count=len(segments),
            total_customers=len(customers),
            segments=segments,
        )
    except Exception as e:
        logger.error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/inventory/reorder", response_model=list[InventoryReorderItem])
def inventory_reorder():
    try:
        return _build_inventory_reorder_recommendations()
    except Exception as e:
        logger.error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/revenue/summary", response_model=RevenueSummaryResponse)
def revenue_summary():
    try:
        return _build_revenue_summary()
    except Exception as e:
        logger.error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


# =======================
# DEMAND FORECAST
# =======================
@app.get("/predict/demand", response_model=DemandForecastResponse)
def predict_demand():
    try:
        model = _load_arima_model()

        if model is None:
            forecast_values = [10, 20, 30, 40, 50] * 6
        else:
            try:
                forecast_values = model.forecast(steps=FORECAST_HORIZON)
                forecast_values = list(map(float, forecast_values))
            except Exception:
                forecast_values = [10, 20, 30, 40, 50] * 6

        forecast_dates = [
            pd.Timestamp.today() + timedelta(days=i)
            for i in range(1, FORECAST_HORIZON + 1)
        ]

        db = SessionLocal()
        results = []

        try:
            for date, value in zip(forecast_dates, forecast_values):
                results.append(
                    DemandForecastItem(
                        ds=date.strftime("%Y-%m-%d"),
                        yhat=float(value),
                    )
                )

                db.add(
                    DemandForecast(
                        date=date.date(),
                        predicted_value=float(value),
                    )
                )
            db.commit()
        finally:
            db.close()

        return DemandForecastResponse(
            horizon_days=FORECAST_HORIZON,
            forecast=results,
        )

    except Exception as e:
        logger.error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


# =======================
# CHURN PREDICTION (FINAL FIXED)
# =======================
@app.post("/predict/churn", response_model=ChurnPredictionResponse)
def predict_churn(payload: ChurnPredictionRequest):
    try:
        model = _load_churn_model()

        if model is None:
            raise HTTPException(status_code=500, detail="Model not found")

        df = _prepare_churn_features(model, payload.features)
        prob = float(model.predict_proba(df)[0][1])
        pred = int(prob >= 0.5)
        top_reasons = _build_churn_reasons(payload.features, prob)

        db = SessionLocal()
        try:
            db.add(
                ChurnPrediction(
                    customer_id=str(payload.features.get("customerID", "unknown")),
                    features_json=json.dumps(payload.features),
                    churn_probability=prob,
                    prediction=pred,
                    top_reasons=json.dumps(top_reasons),
                )
            )
            db.commit()
        finally:
            db.close()

        return {
            "churn_probability": prob,
            "predicted_churn": pred,
            "top_reasons": top_reasons,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
