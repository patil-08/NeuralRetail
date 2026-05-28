import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestClassifier


# ---------------------------
# 1. Load dataset
# ---------------------------
df = pd.read_csv("data/raw/churn.csv")

# ---------------------------
# 2. Basic cleaning
# ---------------------------
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
df = df.dropna(subset=["Churn"])

# Target column
y = df["Churn"].map({"No": 0, "Yes": 1})

# Features (remove ID + target)
X = df.drop(["Churn", "customerID"], axis=1)


# ---------------------------
# 3. Column separation
# ---------------------------
categorical_cols = X.select_dtypes(include=["object"]).columns.tolist()
numerical_cols = X.select_dtypes(exclude=["object"]).columns.tolist()


# ---------------------------
# 4. Preprocessing
# ---------------------------
preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="median")),
                ]
            ),
            numerical_cols,
        ),
        (
            "cat",
            Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("encoder", OneHotEncoder(handle_unknown="ignore")),
                ]
            ),
            categorical_cols,
        ),
    ]
)


# ---------------------------
# 5. Model pipeline
# ---------------------------
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", RandomForestClassifier(n_estimators=100, random_state=42))
])


# ---------------------------
# 6. Train-test split
# ---------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)


# ---------------------------
# 7. Train model
# ---------------------------
model.fit(X_train, y_train)


# ---------------------------
# 8. Save model
# ---------------------------
joblib.dump(model, "artifacts/models/churn_model.joblib")

print("Model trained and saved successfully!")
