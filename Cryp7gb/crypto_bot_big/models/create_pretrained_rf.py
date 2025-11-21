#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create a pre-trained Random Forest model for cryptocurrency price prediction.
"""

import os
import numpy as np
import pandas as pd
import pickle
import logging
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_synthetic_data(num_samples=1000, num_features=9):
    """
    Create synthetic data for training the Random Forest model.

    Args:
        num_samples: Number of samples
        num_features: Number of features

    Returns:
        tuple: (X, y) where X is the features and y is the target values
    """
    # Create random features
    X = np.random.randn(num_samples, num_features)

    # Create target values (simple function of the inputs with some noise)
    y = X[:, 0] + 0.5 * X[:, 1] - 0.3 * X[:, 2] + 0.1 * np.random.randn(num_samples)

    return X, y

def train_random_forest_model(X, y, n_estimators=100, max_depth=10, random_state=42):
    """
    Train a Random Forest model.

    Args:
        X: Input features
        y: Target values
        n_estimators: Number of trees in the forest
        max_depth: Maximum depth of the trees
        random_state: Random state for reproducibility

    Returns:
        RandomForestRegressor: Trained Random Forest model
    """
    # Create model
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state
    )

    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=random_state)

    # Train model
    logger.info("Training Random Forest model...")
    model.fit(X_train, y_train)

    # Evaluate model
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    logger.info(f"Model evaluation - MSE: {mse:.4f}, R²: {r2:.4f}")

    return model

def create_pretrained_rf_model():
    """
    Create and save a pre-trained Random Forest model.

    Returns:
        str: Path to the saved model
    """
    logger.info("Creating pre-trained Random Forest model...")

    # Create models directory if it doesn't exist
    os.makedirs("models/pretrained", exist_ok=True)

    # Create synthetic data
    X, y = create_synthetic_data(num_samples=1000, num_features=10)

    # Train model
    model = train_random_forest_model(
        X=X,
        y=y,
        n_estimators=100,
        max_depth=10,
        random_state=42
    )

    # Save the model
    model_path = "models/pretrained/rf_model.pkl"
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)

    logger.info(f"Model saved to {model_path}")

    # Create a config file that points to this model
    config_path = "models/pretrained/rf_config.json"
    import json
    config = {
        "random_forest": {
            "path": model_path,
            "type": "sklearn",
            "class_name": "RandomForestRegressor",
            "input_dim": 9,
            "enabled": True,
            "weight": 0.2
        }
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=4)

    logger.info(f"Model config saved to {config_path}")

    return model_path

if __name__ == "__main__":
    create_pretrained_rf_model()
