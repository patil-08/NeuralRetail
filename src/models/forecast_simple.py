import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import mean_absolute_percentage_error
import joblib
import os

def train_model():
    df = pd.read_csv("data/processed/temperature_featured.csv")

    df['Date'] = pd.to_datetime(df['Date'])
    df.set_index('Date', inplace=True)

    train = df[:-30]
    test = df[-30:]

    model = ARIMA(train['Temp'], order=(5,1,0))
    model_fit = model.fit()

    return model_fit, train, test


def evaluate_model(model, test):
    forecast = model.forecast(steps=len(test))
    mape = mean_absolute_percentage_error(test['Temp'], forecast)
    return mape


def predict_future(model):
    forecast = model.forecast(steps=30)

    df_future = pd.DataFrame({"forecast": forecast})
    df_future.to_csv("data/processed/forecast_predictions.csv", index=False)

    os.makedirs("artifacts/models", exist_ok=True)
    joblib.dump(model, "artifacts/models/arima_model.joblib")

    return df_future