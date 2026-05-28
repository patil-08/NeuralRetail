from src.models.forecast_simple import train_model, evaluate_model, predict_future

model, train, test = train_model()

mape = evaluate_model(model, test)
print("MAPE:", mape)

future = predict_future(model)
print(future.head())