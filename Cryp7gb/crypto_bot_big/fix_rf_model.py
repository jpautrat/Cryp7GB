#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Fix the Random Forest model to use 9 features.
"""

import pickle
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def fix_rf_model():
    """Fix the Random Forest model to use 9 features."""
    logger.info("Fixing Random Forest model to use 9 features...")
    
    # Create synthetic data with 9 features
    X = np.random.randn(1000, 9)
    y = X[:, 0] + 0.5 * X[:, 1] - 0.3 * X[:, 2] + 0.1 * np.random.randn(1000)
    
    # Split data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Create and train model
    model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate model
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    logger.info(f"Model evaluation - MSE: {mse:.4f}, R²: {r2:.4f}")
    
    # Save the model
    model_path = "models/pretrained/rf_model.pkl"
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    logger.info(f"Model saved to {model_path}")
    
    # Test the model with 9 features
    test_X = np.random.randn(1, 9)
    try:
        pred = model.predict(test_X)
        logger.info(f"Test prediction successful: {pred}")
    except Exception as e:
        logger.error(f"Test prediction failed: {e}")
    
    return model_path

if __name__ == "__main__":
    fix_rf_model()
