from fastapi.testclient import TestClient

from src.api.main import app


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_demand_prediction_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/predict/demand")

    payload = response.json()
    assert response.status_code == 200
    assert payload["horizon_days"] == 30
    assert len(payload["forecast"]) == 30
    assert {"ds", "yhat"} <= set(payload["forecast"][0])


def test_customer_segments_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/segments/customers")

    payload = response.json()
    assert response.status_code == 200
    assert payload["segment_count"] == 3
    assert payload["total_customers"] > 0
    assert len(payload["segments"]) == 3

    with TestClient(app) as client:
        history_response = client.get("/segments/customers/history?limit=1")

    history_payload = history_response.json()
    assert history_response.status_code == 200
    assert history_payload
    assert "customer_id" in history_payload[0]
    assert "segment_name" in history_payload[0]
    assert history_payload[0]["features"]


def test_inventory_reorder_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/inventory/reorder")

    payload = response.json()
    assert response.status_code == 200
    assert len(payload) > 0
    assert {
        "sku",
        "product_name",
        "current_stock",
        "forecast_demand",
        "safety_stock",
        "reorder_quantity",
        "risk_level",
        "recommendation",
    } <= set(payload[0])
    assert payload[0]["reorder_quantity"] >= 0
    assert payload[0]["risk_level"] in {"Low", "Medium", "High"}


def test_revenue_summary_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/revenue/summary")

    payload = response.json()
    assert response.status_code == 200
    assert payload["total_customers"] > 0
    assert payload["average_monthly_charges"] >= 0
    assert payload["estimated_monthly_revenue"] >= 0
    assert payload["estimated_annual_revenue"] >= payload["estimated_monthly_revenue"]
    assert payload["high_value_customers"] > 0
    assert payload["churn_risk_revenue"] >= 0
    assert len(payload["value_bands"]) == 3


def test_jwt_auth_endpoints() -> None:
    with TestClient(app) as client:
        token_response = client.post(
            "/auth/token",
            json={"username": "admin", "password": "admin123"},
        )

    token_payload = token_response.json()
    assert token_response.status_code == 200
    assert token_payload["token_type"] == "bearer"
    assert token_payload["access_token"]

    with TestClient(app) as client:
        me_response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token_payload['access_token']}"},
        )

    me_payload = me_response.json()
    assert me_response.status_code == 200
    assert me_payload["username"] == "admin"
    assert me_payload["status"] == "authenticated"


def test_jwt_auth_rejects_invalid_credentials() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/auth/token",
            json={"username": "admin", "password": "wrong"},
        )

    assert response.status_code == 401


def test_churn_prediction_endpoint() -> None:
    sample_customer = {
        "features": {
            "customerID": "TEST-0001",
            "gender": "Female",
            "SeniorCitizen": 0,
            "Partner": "Yes",
            "Dependents": "Yes",
            "tenure": 72,
            "PhoneService": "Yes",
            "MultipleLines": "No",
            "InternetService": "DSL",
            "OnlineSecurity": "Yes",
            "OnlineBackup": "Yes",
            "DeviceProtection": "Yes",
            "TechSupport": "Yes",
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": "Two year",
            "PaperlessBilling": "No",
            "PaymentMethod": "Credit card (automatic)",
            "MonthlyCharges": 35.0,
            "TotalCharges": 2520.0,
        }
    }

    with TestClient(app) as client:
        response = client.post("/predict/churn", json=sample_customer)

    payload = response.json()
    assert response.status_code == 200
    assert 0 <= payload["churn_probability"] <= 1
    assert payload["predicted_churn"] in {0, 1}
    assert payload["top_reasons"]
    assert isinstance(payload["top_reasons"], list)

    with TestClient(app) as client:
        history_response = client.get("/predictions/churn/history?limit=1")

    history_payload = history_response.json()
    assert history_response.status_code == 200
    assert history_payload[0]["customer_id"] == "TEST-0001"
    assert history_payload[0]["features"]["customerID"] == "TEST-0001"
    assert history_payload[0]["top_reasons"]
