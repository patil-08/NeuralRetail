from src.models.forecast import train_model, evaluate_model, predict_future

# Train model
model, train_df, test_df = train_model()

# Evaluate
mape = evaluate_model(model, test_df)
print("MAPE:", mape)

# Predict next 30 days
future = predict_future(model, periods=30, history_df=train_df)

print(future.head())