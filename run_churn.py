from src.models.churn import train_model, evaluate_model, predict

# Train model
model, X_test, y_test = train_model()

# Evaluate model
roc_auc = evaluate_model(model, X_test, y_test)
print("ROC-AUC:", roc_auc)

# Predict
predictions = predict(model, X_test)
print(predictions.head())