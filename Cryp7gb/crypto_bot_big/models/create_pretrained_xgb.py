#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create a pre-trained XGBoost model for cryptocurrency price prediction.
"""

import os
import numpy as np
import pandas as pd
import pickle
import logging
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
    Create synthetic data for training the XGBoost model.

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

def train_xgboost_model(X, y, n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42):
    """
    Train an XGBoost model.

    Args:
        X: Input features
        y: Target values
        n_estimators: Number of boosting rounds
        max_depth: Maximum depth of the trees
        learning_rate: Learning rate
        random_state: Random state for reproducibility

    Returns:
        XGBRegressor: Trained XGBoost model
    """
    try:
        from xgboost import XGBRegressor
    except ImportError:
        logger.error("XGBoost is not installed. Please install it with 'pip install xgboost'.")
        raise

    # Create model
    model = XGBRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        random_state=random_state
    )

    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=random_state)

    # Train model
    logger.info("Training XGBoost model...")
    model.fit(X_train, y_train)

    # Evaluate model
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    logger.info(f"Model evaluation - MSE: {mse:.4f}, R²: {r2:.4f}")

    return model

def create_pretrained_xgb_model():
    """
    Create and save a pre-trained XGBoost model.

    Returns:
        str: Path to the saved model
    """
    logger.info("Creating pre-trained XGBoost model...")

    # Create models directory if it doesn't exist
    os.makedirs("models/pretrained", exist_ok=True)

    # Create synthetic data
    X, y = create_synthetic_data(num_samples=1000, num_features=9)

    try:
        # Train model
        model = train_xgboost_model(
            X=X,
            y=y,
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )

        # Save the model
        model_path = "models/pretrained/xgb_model.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)

        logger.info(f"Model saved to {model_path}")

        # Create a config file that points to this model
        config_path = "models/pretrained/xgb_config.json"
        import json
        config = {
            "xgboost": {
                "path": model_path,
                "type": "sklearn",
                "class_name": "XGBRegressor",
                "input_dim": 9,
                "enabled": True,
                "weight": 0.2
            }
        }

        with open(config_path, "w") as f:
            json.dump(config, f, indent=4)

        logger.info(f"Model config saved to {config_path}")

        return model_path

    except ImportError:
        logger.warning("XGBoost not installed. Creating a placeholder config file.")

        # Create a placeholder config file
        config_path = "models/pretrained/xgb_config.json"
        import json
        config = {
            "xgboost": {
                "path": "models/pretrained/xgb_model.pkl",
                "type": "sklearn",
                "class_name": "XGBRegressor",
                "input_dim": 9,
                "enabled": False,
                "weight": 0.2,
                "note": "XGBoost not installed. Install with 'pip install xgboost' to enable."
            }
        }

        with open(config_path, "w") as f:
            json.dump(config, f, indent=4)

        logger.info(f"Placeholder config saved to {config_path}")

        return None

if __name__ == "__main__":
    create_pretrained_xgb_model()
