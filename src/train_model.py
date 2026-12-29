
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

import joblib
import os

# STEP 1: Load training and testing datasets

train_df = pd.read_csv("data/processed/train.csv")
test_df = pd.read_csv("data/processed/test.csv")

X_train = train_df["message"]
y_train = train_df["label"]

X_test = test_df["message"]
y_test = test_df["label"]

print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# STEP 2: Create ML pipeline

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=10000
        )
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=1000,
            class_weight="balanced"
        )
    )
])


# STEP 3: Train the model

print("\nTraining model...")

model.fit(X_train, y_train)

print("Model training completed!")


# STEP 4: Test the model

y_pred = model.predict(X_test)


# STEP 5: Calculate accuracy

accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:", round(accuracy * 100, 2), "%")


# STEP 6: Classification report

print("\nClassification Report:")

print(
    classification_report(
        y_test,
        y_pred,
        zero_division=0
    )
)


# STEP 7: Confusion matrix

print("\nConfusion Matrix:")

print(
    confusion_matrix(
        y_test,
        y_pred,
        labels=["legitimate", "scam"]
    )
)


# STEP 8: Save trained model

os.makedirs("models", exist_ok=True)

joblib.dump(model, "models/scam_detector.pkl")

print("\nModel saved successfully!")
