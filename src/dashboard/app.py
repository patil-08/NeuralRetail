"""Modern Streamlit dashboard for the NeuralRetail platform."""

from __future__ import annotations

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.config.settings import get_settings

settings = get_settings()

TEMPERATURE_DATA_PATH = Path("data/processed/temperature_featured.csv")
CHURN_DATA_PATH = Path("data/processed/churn_cleaned.csv")
ARIMA_MODEL_PATH = Path("artifacts/models/arima_model.joblib")
CHURN_MODEL_PATH = Path("artifacts/models/churn_model.joblib")
MODEL_METRICS_PATH = Path("outputs/metrics/model_metrics.json")
FORECAST_HORIZON = 30
SEGMENT_COUNT = 3
SEGMENT_FEATURES = ["tenure", "MonthlyCharges", "TotalCharges"]
CHURN_NUMERIC_FALLBACK_COLUMNS = {
    "SeniorCitizen",
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
}

st.set_page_config(
    page_title="NeuralRetail Dashboard",
    page_icon="NR",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Apply dashboard styling for a polished operational UI."""

    st.markdown(
        """
        <style>
            :root {
                --bg: #081019;
                --surface: rgba(15, 24, 38, 0.88);
                --surface-strong: rgba(20, 32, 50, 0.96);
                --border: rgba(148, 163, 184, 0.18);
                --text: #eef4ff;
                --muted: #9aa8bc;
                --accent: #22c55e;
                --accent-2: #38bdf8;
                --warn: #f59e0b;
                --danger: #fb7185;
            }
            .stApp {
                background: linear-gradient(135deg, #081019 0%, #0b1320 48%, #101820 100%);
                color: var(--text);
            }
            [data-testid="stSidebar"] {
                background: #080f18;
                border-right: 1px solid var(--border);
            }
            [data-testid="stSidebar"] * {
                color: var(--text);
            }
            .block-container {
                max-width: 1440px;
                padding-top: 1.4rem;
                padding-bottom: 2rem;
            }
            div[data-testid="stVerticalBlock"] {
                gap: 1rem;
            }
            .stButton > button,
            .stFormSubmitButton > button {
                width: 100%;
                min-height: 44px;
                border-radius: 8px;
                border: 1px solid rgba(34, 197, 94, 0.35);
                background: linear-gradient(135deg, #16a34a 0%, #0284c7 100%);
                color: white;
                font-weight: 700;
                letter-spacing: 0;
                box-shadow: 0 12px 28px rgba(2, 132, 199, 0.22);
            }
            .stButton > button:hover,
            .stFormSubmitButton > button:hover {
                border-color: rgba(125, 211, 252, 0.8);
                color: white;
            }
            .stSelectbox [data-baseweb="select"],
            .stNumberInput input,
            .stTextInput input {
                border-radius: 8px;
            }
            div[data-testid="stDataFrame"] {
                border: 1px solid var(--border);
                border-radius: 8px;
                overflow: hidden;
            }
            .hero {
                position: relative;
                overflow: hidden;
                background:
                    linear-gradient(115deg, rgba(15, 23, 42, 0.98), rgba(13, 36, 47, 0.92)),
                    repeating-linear-gradient(90deg, rgba(148, 163, 184, 0.06) 0 1px, transparent 1px 42px);
                border: 1px solid var(--border);
                padding: 1.55rem 1.65rem;
                border-radius: 8px;
                box-shadow: 0 20px 42px rgba(0, 0, 0, 0.28);
                margin-bottom: 0.4rem;
            }
            .hero-grid {
                display: grid;
                grid-template-columns: minmax(0, 1.45fr) minmax(280px, 0.85fr);
                gap: 1.25rem;
                align-items: end;
            }
            .eyebrow {
                color: #7dd3fc;
                font-size: 0.78rem;
                font-weight: 800;
                letter-spacing: 0.14em;
                text-transform: uppercase;
                margin-bottom: 0.45rem;
            }
            .hero-title {
                font-size: clamp(2rem, 4vw, 3.6rem);
                font-weight: 800;
                letter-spacing: 0;
                line-height: 1.02;
                margin: 0 0 0.55rem 0;
            }
            .hero-subtitle {
                color: var(--muted);
                font-size: 1rem;
                max-width: 780px;
                margin: 0;
            }
            .hero-panel {
                border: 1px solid rgba(148, 163, 184, 0.16);
                background: rgba(8, 15, 24, 0.58);
                border-radius: 8px;
                padding: 0.95rem;
            }
            .hero-panel-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 1rem;
                padding: 0.62rem 0;
                border-bottom: 1px solid rgba(148, 163, 184, 0.12);
            }
            .hero-panel-row:last-child {
                border-bottom: 0;
            }
            .panel-label {
                color: var(--muted);
                font-size: 0.86rem;
            }
            .panel-value {
                color: var(--text);
                font-weight: 800;
            }
            .status-strip {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 0.8rem;
                margin: 0.25rem 0 0.2rem 0;
            }
            .status-item {
                border: 1px solid var(--border);
                border-radius: 8px;
                padding: 0.8rem 0.9rem;
                background: rgba(15, 23, 42, 0.72);
            }
            .status-label {
                color: var(--muted);
                font-size: 0.78rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
            }
            .status-value {
                color: var(--text);
                font-size: 1rem;
                font-weight: 800;
                margin-top: 0.22rem;
            }
            .metric-card {
                background: var(--surface);
                border: 1px solid var(--border);
                padding: 1rem 1.05rem;
                border-radius: 8px;
                box-shadow: 0 12px 28px rgba(0, 0, 0, 0.20);
                min-height: 118px;
            }
            .metric-label {
                color: var(--muted);
                font-size: 0.84rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                margin-bottom: 0.45rem;
            }
            .metric-value {
                font-size: 2.05rem;
                font-weight: 800;
                color: var(--text);
                line-height: 1.1;
            }
            .metric-footnote {
                color: #86efac;
                font-size: 0.88rem;
                margin-top: 0.55rem;
            }
            .section-header {
                border-left: 4px solid var(--accent-2);
                padding: 0.15rem 0 0.15rem 0.9rem;
                margin: 0.35rem 0 0.55rem 0;
            }
            .section-title {
                font-size: 1.3rem;
                font-weight: 800;
                color: var(--text);
                margin-bottom: 0.2rem;
            }
            .section-caption {
                color: var(--muted);
                font-size: 0.95rem;
                margin-bottom: 0;
            }
            .insight-panel {
                background: var(--surface);
                border: 1px solid var(--border);
                padding: 1rem;
                border-radius: 8px;
                box-shadow: 0 12px 28px rgba(0, 0, 0, 0.18);
            }
            .result-card {
                background: linear-gradient(135deg, rgba(20, 184, 166, 0.18), rgba(14, 165, 233, 0.16));
                border: 1px solid rgba(125, 211, 252, 0.28);
                padding: 1.25rem;
                border-radius: 8px;
                box-shadow: 0 14px 32px rgba(0, 0, 0, 0.24);
                text-align: center;
            }
            .result-title {
                color: #bae6fd;
                font-size: 0.95rem;
                margin-bottom: 0.4rem;
            }
            .result-value {
                font-size: 2.4rem;
                font-weight: 800;
                color: #ffffff;
            }
            .result-caption {
                color: #cbd5e1;
                font-size: 0.95rem;
                margin-top: 0.35rem;
            }
            .risk-meter {
                width: 100%;
                height: 10px;
                border-radius: 999px;
                overflow: hidden;
                background: rgba(148, 163, 184, 0.18);
                margin-top: 0.9rem;
            }
            .risk-fill {
                height: 100%;
                border-radius: 999px;
                background: linear-gradient(90deg, #22c55e, #f59e0b, #fb7185);
            }
            @media (max-width: 900px) {
                .hero-grid,
                .status-strip {
                    grid-template-columns: 1fr;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_temperature_data() -> pd.DataFrame:
    """Load and prepare the temperature trend dataset."""

    dataframe = pd.read_csv(TEMPERATURE_DATA_PATH)
    dataframe["Date"] = pd.to_datetime(dataframe["Date"], errors="coerce")
    dataframe["Temp"] = pd.to_numeric(dataframe["Temp"], errors="coerce")
    return dataframe.dropna(subset=["Date", "Temp"]).sort_values("Date").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def load_churn_data() -> pd.DataFrame:
    """Load the churn dataset for form defaults and summary stats."""

    return pd.read_csv(CHURN_DATA_PATH)


@st.cache_data(show_spinner=False)
def load_model_metrics() -> dict[str, Any]:
    """Load saved model metrics generated by src.evaluate_models."""

    if not MODEL_METRICS_PATH.exists():
        return {}
    return json.loads(MODEL_METRICS_PATH.read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False)
def load_arima_model() -> Any:
    """Load the saved ARIMA model once for the session."""

    return joblib.load(ARIMA_MODEL_PATH)


@st.cache_resource(show_spinner=False)
def load_churn_model() -> Any:
    """Load the saved churn model once for the session."""

    return joblib.load(CHURN_MODEL_PATH)


def get_model_columns(model: Any) -> list[str] | None:
    """Return the feature order expected by a fitted sklearn pipeline."""

    feature_names = getattr(model, "feature_names_in_", None)
    if feature_names is None:
        return None
    return list(feature_names)


def get_categorical_columns(model: Any) -> set[str]:
    """Read categorical columns from the model preprocessor when available."""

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


def prepare_churn_features(model: Any, features: dict[str, Any]) -> pd.DataFrame:
    """Prepare one churn row so dashboard predictions match API predictions."""

    dataframe = pd.DataFrame([features])

    model_columns = get_model_columns(model)
    if model_columns is not None:
        dataframe = dataframe.reindex(columns=model_columns)

    categorical_columns = get_categorical_columns(model)
    if not categorical_columns:
        categorical_columns = set(dataframe.columns) - CHURN_NUMERIC_FALLBACK_COLUMNS

    numeric_columns = [col for col in dataframe.columns if col not in categorical_columns]

    for col in numeric_columns:
        dataframe[col] = pd.to_numeric(dataframe[col], errors="coerce").fillna(0)

    for col in categorical_columns:
        if col in dataframe.columns:
            dataframe[col] = dataframe[col].fillna("missing").astype(str)

    return dataframe


def build_churn_reasons(features: dict[str, Any], probability: float) -> list[str]:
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


@st.cache_data(show_spinner=False)
def build_customer_segments() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create simple customer value segments from the churn dataset."""

    customers = load_churn_data().copy()
    for column in SEGMENT_FEATURES:
        customers[column] = pd.to_numeric(customers[column], errors="coerce")

    segment_input = customers[SEGMENT_FEATURES].fillna(customers[SEGMENT_FEATURES].median(numeric_only=True))
    scaled_features = StandardScaler().fit_transform(segment_input)
    customers["segment_id"] = KMeans(n_clusters=SEGMENT_COUNT, random_state=42, n_init=10).fit_predict(scaled_features)
    customers["churn_flag"] = customers["Churn"].astype(str).str.lower().map({"yes": 1, "no": 0}).fillna(0)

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
    return customers.drop(columns=["churn_flag"]), summary


def render_metric_card(label: str, value: str, footnote: str) -> None:
    """Display a styled KPI card."""

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-footnote">{footnote}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, caption: str) -> None:
    """Display a compact section header."""

    st.markdown(
        f"""
        <div class="section-header">
            <div class="section-title">{title}</div>
            <p class="section-caption">{caption}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_strip(items: list[tuple[str, str]]) -> None:
    """Display compact health/status badges under the hero."""

    html_items = "\n".join(
        (
            '<div class="status-item">'
            f'<div class="status-label">{label}</div>'
            f'<div class="status-value">{value}</div>'
            "</div>"
        )
        for label, value in items
    )
    st.markdown(f'<div class="status-strip">{html_items}</div>', unsafe_allow_html=True)


def forecast_next_30_days(model: Any, history_df: pd.DataFrame) -> pd.DataFrame:
    """Generate the next 30-day forecast from the persisted ARIMA model."""

    if hasattr(model, "forecast"):
        forecast_values = model.forecast(steps=FORECAST_HORIZON)
    elif hasattr(model, "predict"):
        try:
            forecast_values = model.predict(n_periods=FORECAST_HORIZON)
        except TypeError:
            forecast_values = model.predict(FORECAST_HORIZON)
    else:
        raise ValueError("Loaded ARIMA model does not support forecasting.")

    forecast_series = pd.Series(forecast_values).astype(float)
    if len(forecast_series) != FORECAST_HORIZON:
        raise ValueError("Forecast output did not return exactly 30 values.")

    last_date = history_df["Date"].max()
    future_dates = [last_date + timedelta(days=offset) for offset in range(1, FORECAST_HORIZON + 1)]
    return pd.DataFrame({"Date": future_dates, "Forecast": forecast_series})


def build_trend_figure(dataframe: pd.DataFrame) -> go.Figure:
    """Create the main temperature trend chart."""

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=dataframe["Date"],
            y=dataframe["Temp"],
            mode="lines",
            name="Temperature",
            line={"color": "#34d399", "width": 3},
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Temp: %{y:.2f}<extra></extra>",
        )
    )
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 10, "r": 10, "t": 24, "b": 10},
        height=430,
        xaxis_title="Date",
        yaxis_title="Temperature",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        font={"color": "#dbeafe"},
        xaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
        yaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
    )
    return figure


def build_forecast_figure(history_df: pd.DataFrame, forecast_df: pd.DataFrame) -> go.Figure:
    """Create a forecast chart with historical and predicted values."""

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=history_df["Date"],
            y=history_df["Temp"],
            mode="lines",
            name="Historical",
            line={"color": "#60a5fa", "width": 3},
        )
    )
    figure.add_trace(
        go.Scatter(
            x=forecast_df["Date"],
            y=forecast_df["Forecast"],
            mode="lines+markers",
            name="30-Day Forecast",
            line={"color": "#f97316", "width": 3, "dash": "solid"},
            marker={"size": 7, "color": "#f97316"},
        )
    )
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 10, "r": 10, "t": 24, "b": 10},
        height=450,
        xaxis_title="Date",
        yaxis_title="Temperature / Forecast",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        font={"color": "#dbeafe"},
        xaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
        yaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
    )
    return figure


def build_segment_scatter(customers: pd.DataFrame) -> go.Figure:
    """Create a customer segmentation scatter plot."""

    figure = go.Figure()
    colors = {
        "Value Watch": "#fb7185",
        "Growth Customers": "#38bdf8",
        "Loyal High Value": "#22c55e",
    }

    for segment_name, segment_df in customers.groupby("segment_name"):
        figure.add_trace(
            go.Scatter(
                x=segment_df["tenure"],
                y=segment_df["MonthlyCharges"],
                mode="markers",
                name=segment_name,
                marker={
                    "size": 8,
                    "opacity": 0.72,
                    "color": colors.get(segment_name, "#94a3b8"),
                    "line": {"width": 0},
                },
                text=segment_df["customerID"],
                hovertemplate=(
                    "Customer: %{text}<br>Tenure: %{x} months"
                    "<br>Monthly Charges: %{y:.2f}<extra></extra>"
                ),
            )
        )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 10, "r": 10, "t": 24, "b": 10},
        height=470,
        xaxis_title="Tenure (months)",
        yaxis_title="Monthly Charges",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        font={"color": "#dbeafe"},
        xaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
        yaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
    )
    return figure


def build_segment_bar(summary: pd.DataFrame) -> go.Figure:
    """Create a segment-size bar chart."""

    figure = go.Figure(
        go.Bar(
            x=summary["segment_name"],
            y=summary["customer_count"],
            marker_color=["#fb7185", "#38bdf8", "#22c55e"],
            hovertemplate="%{x}<br>Customers: %{y}<extra></extra>",
        )
    )
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 10, "r": 10, "t": 24, "b": 10},
        height=320,
        xaxis_title="Segment",
        yaxis_title="Customers",
        font={"color": "#dbeafe"},
        xaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
        yaxis={"gridcolor": "rgba(148, 163, 184, 0.12)", "zerolinecolor": "rgba(148, 163, 184, 0.18)"},
    )
    return figure


def build_confusion_matrix_figure(matrix: list[list[int]]) -> go.Figure:
    """Create a compact confusion matrix heatmap for churn evaluation."""

    figure = go.Figure(
        data=go.Heatmap(
            z=matrix,
            x=["Predicted Stay", "Predicted Churn"],
            y=["Actual Stay", "Actual Churn"],
            colorscale=[
                [0.0, "#0f172a"],
                [0.5, "#0284c7"],
                [1.0, "#22c55e"],
            ],
            text=matrix,
            texttemplate="%{text}",
            textfont={"color": "#ffffff", "size": 18},
            hovertemplate="%{y}<br>%{x}<br>Count: %{z}<extra></extra>",
        )
    )
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 10, "r": 10, "t": 24, "b": 10},
        height=340,
        font={"color": "#dbeafe"},
    )
    return figure


def render_model_metrics_page() -> None:
    """Render saved evaluation metrics for the trained models."""

    render_section_header("Model Metrics", "Evaluation results generated from holdout test data.")
    metrics = load_model_metrics()

    if not metrics:
        st.warning(
            "Metrics file not found. Run this command first: "
            "`python -m src.evaluate_models`"
        )
        return

    churn_metrics = metrics.get("churn", {})
    forecast_metrics = metrics.get("forecast", {})

    kpi_columns = st.columns(4)
    with kpi_columns[0]:
        render_metric_card(
            "Churn Accuracy",
            f"{churn_metrics.get('accuracy', 0) * 100:.2f}%",
            "Correct churn decisions on holdout data",
        )
    with kpi_columns[1]:
        render_metric_card(
            "Churn ROC-AUC",
            f"{churn_metrics.get('roc_auc', 0) * 100:.2f}%",
            "Ranking quality for churn risk",
        )
    with kpi_columns[2]:
        render_metric_card(
            "Forecast MAPE",
            f"{forecast_metrics.get('mape_percent', 0):.2f}%",
            "Average percentage forecast error",
        )
    with kpi_columns[3]:
        render_metric_card(
            "Forecast RMSE",
            f"{forecast_metrics.get('rmse', 0):.2f}",
            "Forecast error magnitude",
        )

    left_col, right_col = st.columns([1, 1], gap="large")
    with left_col:
        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Churn Evaluation</div>
                <p class="section-caption">Classification metrics from the test split.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        churn_table = pd.DataFrame(
            [
                ["Accuracy", churn_metrics.get("accuracy", 0)],
                ["ROC-AUC", churn_metrics.get("roc_auc", 0)],
                ["Precision", churn_metrics.get("precision", 0)],
                ["Recall", churn_metrics.get("recall", 0)],
                ["F1 Score", churn_metrics.get("f1_score", 0)],
                ["Test Rows", churn_metrics.get("test_rows", 0)],
            ],
            columns=["Metric", "Value"],
        )
        st.dataframe(churn_table, use_container_width=True, hide_index=True)

    with right_col:
        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Confusion Matrix</div>
                <p class="section-caption">Actual versus predicted churn labels.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        confusion_matrix = churn_metrics.get("confusion_matrix", [[0, 0], [0, 0]])
        st.plotly_chart(build_confusion_matrix_figure(confusion_matrix), use_container_width=True)

    st.markdown(
        """
        <div class="insight-panel">
            <div class="section-title">Forecast Evaluation</div>
            <p class="section-caption">ARIMA forecast quality over the final 30-day test window.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    forecast_table = pd.DataFrame(
        [
            ["MAPE (%)", forecast_metrics.get("mape_percent", 0)],
            ["MAE", forecast_metrics.get("mae", 0)],
            ["RMSE", forecast_metrics.get("rmse", 0)],
            ["Horizon Days", forecast_metrics.get("horizon_days", 0)],
            ["Test Rows", forecast_metrics.get("test_rows", 0)],
        ],
        columns=["Metric", "Value"],
    )
    st.dataframe(forecast_table, use_container_width=True, hide_index=True)


def render_trends_page() -> None:
    """Render the historical trends page."""

    data = load_temperature_data()
    render_section_header("Trends Intelligence", "Historical temperature monitoring with fast operational KPIs.")

    stats_columns = st.columns(3)
    with stats_columns[0]:
        render_metric_card("Average Temperature", f"{data['Temp'].mean():.2f}", "Mean of the full observed history")
    with stats_columns[1]:
        render_metric_card("Peak Temperature", f"{data['Temp'].max():.2f}", "Maximum recorded value in the dataset")
    with stats_columns[2]:
        render_metric_card("Minimum Temperature", f"{data['Temp'].min():.2f}", "Lowest observed value in the dataset")

    chart_col, info_col = st.columns([2.4, 1], gap="large")
    with chart_col:
        st.plotly_chart(build_trend_figure(data), use_container_width=True)
    with info_col:
        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Dataset Snapshot</div>
                <p class="section-caption">Recent observations feeding the forecasting layer.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(data.tail(8), use_container_width=True, hide_index=True)


def render_forecast_page() -> None:
    """Render the demand forecasting page."""

    render_section_header("Forecast Studio", "A 30-day outlook with historical and predicted values separated clearly.")

    history_df = load_temperature_data()
    model = load_arima_model()
    forecast_df = forecast_next_30_days(model, history_df)

    kpi_columns = st.columns(3)
    with kpi_columns[0]:
        render_metric_card("Forecast Horizon", f"{FORECAST_HORIZON} days", "Forward-looking prediction window")
    with kpi_columns[1]:
        render_metric_card("Expected Avg", f"{forecast_df['Forecast'].mean():.2f}", "Average predicted value across 30 days")
    with kpi_columns[2]:
        render_metric_card("Peak Forecast", f"{forecast_df['Forecast'].max():.2f}", "Highest predicted point in the horizon")

    st.plotly_chart(build_forecast_figure(history_df, forecast_df), use_container_width=True)

    preview_left, preview_right = st.columns([1.35, 1], gap="large")
    with preview_left:
        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Forecast Preview</div>
                <p class="section-caption">The next predicted values generated by the ARIMA model.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(forecast_df.head(10), use_container_width=True, hide_index=True)
    with preview_right:
        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Forecast Notes</div>
                <p class="section-caption">This forecast uses the persisted ARIMA artifact from the project model registry.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write(
            "Historical observations are shown in blue, while future predictions are highlighted in orange to make the horizon easy to scan."
        )


def render_segments_page() -> None:
    """Render customer segmentation analytics."""

    render_section_header("Customer Segmentation", "KMeans clusters based on tenure, monthly charges, and total charges.")
    customers, summary = build_customer_segments()

    metric_columns = st.columns(3)
    with metric_columns[0]:
        render_metric_card("Segments", f"{len(summary)}", "Customer groups generated by KMeans")
    with metric_columns[1]:
        render_metric_card("Customers", f"{len(customers):,}", "Rows included in segmentation")
    with metric_columns[2]:
        highest_value = summary.sort_values("avg_total_charges").iloc[-1]
        render_metric_card("Highest Value", highest_value["segment_name"], "Segment with greatest average total charges")

    chart_col, profile_col = st.columns([1.55, 1], gap="large")
    with chart_col:
        st.plotly_chart(build_segment_scatter(customers), use_container_width=True)
    with profile_col:
        st.plotly_chart(build_segment_bar(summary), use_container_width=True)

    display_summary = summary.copy()
    display_summary["avg_tenure"] = display_summary["avg_tenure"].round(2)
    display_summary["avg_monthly_charges"] = display_summary["avg_monthly_charges"].round(2)
    display_summary["avg_total_charges"] = display_summary["avg_total_charges"].round(2)
    display_summary["churn_rate"] = (display_summary["churn_rate"] * 100).round(2).astype(str) + "%"
    display_summary = display_summary[
        [
            "segment_name",
            "customer_count",
            "avg_tenure",
            "avg_monthly_charges",
            "avg_total_charges",
            "churn_rate",
            "description",
        ]
    ]

    st.markdown(
        """
        <div class="insight-panel">
            <div class="section-title">Segment Profiles</div>
            <p class="section-caption">Each segment turns raw customer records into a business-friendly group.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.dataframe(display_summary, use_container_width=True, hide_index=True)

    export_df = customers[
        [
            "customerID",
            "tenure",
            "MonthlyCharges",
            "TotalCharges",
            "Churn",
            "segment_name",
        ]
    ]
    st.download_button(
        "Download Segmented Customers",
        export_df.to_csv(index=False).encode("utf-8"),
        "customer_segments.csv",
        "text/csv",
    )


def render_churn_page() -> None:
    """Render the churn prediction experience."""

    render_section_header("Churn Predictor", "Score a customer profile with the trained churn model.")
    churn_df = load_churn_data()
    model = load_churn_model()

    summary_columns = st.columns(3)
    with summary_columns[0]:
        churn_rate = (churn_df["Churn"].astype(str).str.lower() == "yes").mean() * 100
        render_metric_card("Observed Churn Rate", f"{churn_rate:.1f}%", "Share of churned customers in the sample data")
    with summary_columns[1]:
        render_metric_card("Customers", f"{len(churn_df):,}", "Total records available for churn modeling")
    with summary_columns[2]:
        render_metric_card("Avg Monthly Charge", f"{churn_df['MonthlyCharges'].astype(float).mean():.2f}", "Typical revenue exposure")

    with st.form("churn_prediction_form"):
        col1, col2, col3 = st.columns(3, gap="large")

        with col1:
            gender = st.selectbox("Gender", ["Female", "Male"])
            senior_citizen = st.selectbox("Senior Citizen", [0, 1])
            partner = st.selectbox("Partner", ["Yes", "No"])
            dependents = st.selectbox("Dependents", ["Yes", "No"])
            tenure = st.slider("Tenure (months)", min_value=0, max_value=72, value=12)
            phone_service = st.selectbox("Phone Service", ["Yes", "No"])
            multiple_lines = st.selectbox("Multiple Lines", ["No", "Yes", "No phone service"])

        with col2:
            internet_service = st.selectbox("Internet Service", ["DSL", "Fiber optic", "No"])
            online_security = st.selectbox("Online Security", ["Yes", "No", "No internet service"])
            online_backup = st.selectbox("Online Backup", ["Yes", "No", "No internet service"])
            device_protection = st.selectbox("Device Protection", ["Yes", "No", "No internet service"])
            tech_support = st.selectbox("Tech Support", ["Yes", "No", "No internet service"])
            streaming_tv = st.selectbox("Streaming TV", ["Yes", "No", "No internet service"])
            streaming_movies = st.selectbox("Streaming Movies", ["Yes", "No", "No internet service"])

        with col3:
            contract = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
            paperless_billing = st.selectbox("Paperless Billing", ["Yes", "No"])
            payment_method = st.selectbox(
                "Payment Method",
                [
                    "Electronic check",
                    "Mailed check",
                    "Bank transfer (automatic)",
                    "Credit card (automatic)",
                ],
            )
            monthly_charges = st.number_input("Monthly Charges", min_value=0.0, max_value=200.0, value=70.0, step=0.1)
            total_charges = st.number_input("Total Charges", min_value=0.0, max_value=10000.0, value=850.0, step=0.1)
            customer_id = st.text_input("Customer ID", value="NR-0001")

        submitted = st.form_submit_button("Predict Churn Risk")

    if submitted:
        input_features = {
            "customerID": customer_id,
            "gender": gender,
            "SeniorCitizen": senior_citizen,
            "Partner": partner,
            "Dependents": dependents,
            "tenure": tenure,
            "PhoneService": phone_service,
            "MultipleLines": multiple_lines,
            "InternetService": internet_service,
            "OnlineSecurity": online_security,
            "OnlineBackup": online_backup,
            "DeviceProtection": device_protection,
            "TechSupport": tech_support,
            "StreamingTV": streaming_tv,
            "StreamingMovies": streaming_movies,
            "Contract": contract,
            "PaperlessBilling": paperless_billing,
            "PaymentMethod": payment_method,
            "MonthlyCharges": monthly_charges,
            "TotalCharges": total_charges,
        }
        input_df = prepare_churn_features(model, input_features)
        probability = float(model.predict_proba(input_df)[:, 1][0])
        prediction_label = "High churn risk" if probability >= 0.5 else "Low churn risk"
        risk_width = max(0, min(100, probability * 100))
        top_reasons = build_churn_reasons(input_features, probability)

        result_col, details_col = st.columns([1, 1.2], gap="large")
        with result_col:
            st.markdown(
                f"""
                <div class="result-card">
                    <div class="result-title">Predicted Churn Probability</div>
                    <div class="result-value">{probability:.2%}</div>
                    <div class="result-caption">{prediction_label}</div>
                    <div class="risk-meter"><div class="risk-fill" style="width: {risk_width:.1f}%"></div></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with details_col:
            st.markdown(
                """
                <div class="insight-panel">
                    <div class="section-title">Model Readout</div>
                    <p class="section-caption">The scored feature row below is shaped exactly as the trained model expects.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.dataframe(input_df, use_container_width=True, hide_index=True)

        st.markdown(
            """
            <div class="insight-panel">
                <div class="section-title">Top Churn Reasons</div>
                <p class="section-caption">Business-readable explanation generated from the customer's input profile.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for reason in top_reasons:
            st.write(f"- {reason}")


def main() -> None:
    """Render the full dashboard."""

    inject_custom_css()

    st.markdown(
        """
        <div class="hero">
            <div class="hero-grid">
                <div>
                    <div class="eyebrow">NeuralRetail AI Platform</div>
                    <div class="hero-title">Retail Intelligence Control Center</div>
                    <p class="hero-subtitle">Monitor demand signals, forecast the next operating window, and score churn risk from one focused workspace.</p>
                </div>
                <div class="hero-panel">
                    <div class="hero-panel-row">
                        <span class="panel-label">Model serving</span>
                        <span class="panel-value">Online</span>
                    </div>
                    <div class="hero-panel-row">
                        <span class="panel-label">Forecast horizon</span>
                        <span class="panel-value">30 days</span>
                    </div>
                    <div class="hero-panel-row">
                        <span class="panel-label">Workspace</span>
                        <span class="panel-value">NeuralRetail</span>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_status_strip(
        [
            ("Demand model", "ARIMA"),
            ("Churn model", "Random Forest"),
            ("Segments", "KMeans"),
            ("Metrics", "Tracked"),
        ]
    )

    with st.sidebar:
        st.markdown("## NeuralRetail")
        st.caption("Retail analytics workspace")
        page = st.radio(
            "Go to",
            ["Trends", "Forecast", "Segments", "Churn", "Model Metrics"],
            label_visibility="collapsed",
        )
        st.markdown("---")
        st.caption(f"Environment: `{settings.app_env}`")
        st.caption(f"Dashboard Port: `{settings.streamlit_port}`")

    try:
        if page == "Trends":
            render_trends_page()
        elif page == "Forecast":
            render_forecast_page()
        elif page == "Segments":
            render_segments_page()
        elif page == "Model Metrics":
            render_model_metrics_page()
        else:
            render_churn_page()
    except FileNotFoundError as exc:
        st.error(f"Required project file was not found: {exc}")
    except Exception as exc:
        st.error(f"Dashboard could not load the requested page: {exc}")


if __name__ == "__main__":
    main()
