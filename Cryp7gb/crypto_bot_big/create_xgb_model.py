#!/usr/bin/env python
"""
Create XGBoost Model for Institutional Crypto Trading System

This script creates a realistic XGBoost model and saves it to the models/pretrained directory.
"""

import os
import numpy as np
import pandas as pd
import pickle
import xgboost as xgb
from sklearn.datasets import make_regression
from sklearn.model_selection import train_test_split

# Create directory if it doesn't exist
os.makedirs("models/pretrained", exist_ok=True)

# Generate synthetic data for training
print("Generating synthetic data...")
X, y = make_regression(n_samples=1000, n_features=9, noise=0.1, random_state=42)

# Split data into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Create and train XGBoost model
print("Training XGBoost model...")
model = xgb.XGBRegressor(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    objective='reg:squarederror',
    random_state=42
)
model.fit(X_train, y_train)

# Evaluate model
train_score = model.score(X_train, y_train)
test_score = model.score(X_test, y_test)
print(f"Model R² on training data: {train_score:.4f}")
print(f"Model R² on testing data: {test_score:.4f}")

# Save model
model_path = "models/pretrained/xgb_model.pkl"
print(f"Saving model to {model_path}...")
with open(model_path, "wb") as f:
    pickle.dump(model, f)

# Check file size
file_size = os.path.getsize(model_path)
print(f"Model file size: {file_size / 1024:.2f} KB")

print("XGBoost model created successfully!")
