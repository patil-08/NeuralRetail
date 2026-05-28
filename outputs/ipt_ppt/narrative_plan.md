# NeuralRetail IPT Presentation Narrative Plan

Audience: external examiner, department review panel, internship mentor.

Objective: present the NeuralRetail project clearly, with enough technical evidence to explain the backend, ML models, API, dashboard, database, and proof screenshots.

Narrative arc: start with the project objective, show the data and model pipeline, explain the API/database/dashboard layers, then close with proof screenshots, expected viva questions, and final outcome.

Slide list:
1. Title and student/project identity.
2. Project objective and business problem.
3. Data and model assets used by backend.
4. System architecture.
5. FastAPI endpoints and request/response flow.
6. SQLite database storage.
7. Churn prediction logic.
8. Demand forecasting workflow.
9. Streamlit dashboard.
10. Screenshots to insert as proof.
11. External examiner Q&A preparation.
12. Final outcome and future scope.

Source plan:
- README.md and project structure.
- src/api/main.py for FastAPI routes.
- src/config/settings.py for database and port settings.
- src/db/models.py for database tables.
- src/dashboard/app.py for Streamlit dashboard.
- data/processed/churn_predictions.csv and forecast_predictions.csv for outputs.
- artifacts/models/churn_model.joblib and arima_model.joblib for trained models.
- form 3.pdf for internship identity/context.

Visual system:
- Clean academic technology style.
- Dark ink, paper background, teal accent, amber and coral highlights.
- Editable text boxes, cards, metric panels, and structured proof checklist.

Screenshot plan:
- VS Code project structure.
- Swagger /docs page.
- GET /predict/demand successful response.
- POST /predict/churn successful response with prediction 0 and prediction 1 examples.
- SQLite Viewer showing demand_forecasts and churn_predictions tables.
- Streamlit dashboard pages: Trends, Forecast, Churn.
- Terminal showing uvicorn server running.

Editability plan:
- All presentation text and structure should remain editable in PowerPoint.
