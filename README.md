# NeuralRetail - AI Sales Intelligence Platform

NeuralRetail is a retail analytics project with a FastAPI backend, Streamlit dashboard, SQLite storage, demand forecasting, customer segmentation, and churn prediction.

## Features

- Demand forecasting endpoint with 30-day forecast output.
- Churn prediction endpoint with customer feature JSON input.
- Customer segmentation using KMeans over tenure, monthly charges, and total charges.
- Inventory reorder recommendations using forecast demand, lead time, and safety stock.
- Revenue intelligence summary with monthly revenue, annualized revenue, and value bands.
- JWT demo authentication endpoints for secured API access.
- SQLite database storage for demand forecast and churn prediction history.
- Streamlit dashboard pages for Trends, Forecast, Segments, and Churn.
- Swagger UI for API testing.
- Pytest coverage for the main API endpoints.

## Project Structure

```text
NeuralRetail/
|-- data/
|   |-- raw/
|   |-- interim/
|   `-- processed/
|-- notebooks/
|-- src/
|   |-- api/
|   |-- config/
|   |-- dashboard/
|   |-- data_ingestion/
|   |-- feature_engineering/
|   |-- mlops/
|   |-- models/
|   `-- utils/
|-- tests/
|-- Dockerfile
|-- docker-compose.yml
|-- requirements.txt
`-- README.md
```

## Main Modules

- `src/data_ingestion/`: load raw sales, customer, inventory, and transaction data.
- `src/feature_engineering/`: build reusable features for forecasting, churn, and segmentation.
- `src/models/`: train and evaluate ML and deep learning models.
- `src/api/`: serve predictions and analytics through FastAPI.
- `src/dashboard/`: business dashboard built with Streamlit.
- `src/mlops/`: orchestration, tracking, drift checks, and monitoring utilities.

## Local Run

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Start the FastAPI backend:

```bash
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Open Swagger:

```text
http://127.0.0.1:8000/docs
```

Start the Streamlit dashboard in a second terminal:

```bash
python -m streamlit run src/dashboard/app.py --server.port 8501
```

Open the dashboard:

```text
http://localhost:8501
```

## API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | API health check |
| GET | `/predict/demand` | Generate 30-day demand forecast |
| POST | `/predict/churn` | Score customer churn risk |
| GET | `/segments/customers` | Return customer segment profiles |
| GET | `/inventory/reorder` | Return stock risk and reorder recommendations |
| GET | `/revenue/summary` | Return revenue KPIs and customer value bands |
| POST | `/auth/token` | Create a JWT access token |
| GET | `/auth/me` | Verify the current JWT-authenticated user |
| GET | `/predictions/demand/history` | View saved demand forecast records |
| GET | `/predictions/churn/history` | View saved churn prediction records |

## Database

The project uses SQLite:

```text
neural_retail.db
```

Main tables:

```text
demand_forecasts
churn_predictions
```

The active database URL is configured in `src/config/settings.py`:

```python
database_url = "sqlite:///./neural_retail.db"
```

## Generated Outputs

Important generated/processed outputs:

```text
data/processed/forecast_predictions.csv
data/processed/churn_predictions.csv
data/processed/customer_segments.csv
```

## Tests

Run:

```bash
pytest
```

## Model Metrics and MLflow

Generate evaluation metrics and log local MLflow runs:

```bash
python -m src.evaluate_models
```

Open the MLflow UI:

```bash
python -m mlflow ui --port 5000
```

Then visit:

```text
http://127.0.0.1:5000
```

## Drift Monitoring

Generate an Evidently AI drift report for the churn dataset:

```bash
python -m src.mlops.drift_report
```

Report outputs:

```text
outputs/reports/churn_drift_report.html
outputs/reports/churn_drift_summary.json
```

## Authentication

Create a demo JWT token:

```bash
curl -X POST http://127.0.0.1:8000/auth/token \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"admin\",\"password\":\"admin123\"}"
```

Verify the token with:

```bash
curl http://127.0.0.1:8000/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Kubernetes and Helm

Kubernetes manifests are in:

```text
deployment/k8s/
```

Helm chart files are in:

```text
deployment/helm/
```

Example local deployment commands:

```bash
kubectl apply -f deployment/k8s/
helm install neuralretail deployment/helm
```

## Future Scope

- Add SHAP explanations for churn decisions.
- Add model metric reports for ROC-AUC and MAPE.
- Add authentication for API and dashboard users.
- Add optional deployment using Streamlit Cloud, Render, or Railway.
