#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create Default Models for Crypto Trading Bot

This script creates simple default models when pre-trained models cannot be downloaded.
"""

import os
import pickle
import numpy as np
import pandas as pd
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_random_forest_model():
    """Create a simple random forest model for price prediction."""
    logger.info("Creating default Random Forest model...")
    
    # Create models directory if it doesn't exist
    os.makedirs("models", exist_ok=True)
    
    # Create a simple random forest model
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=5,
        random_state=42
    )
    
    # Create some dummy data for fitting
    X = np.random.rand(100, 10)  # 10 features
    y = np.random.randint(0, 2, 100)  # Binary classification
    
    # Fit the model
    model.fit(X, y)
    
    # Save the model
    model_path = os.path.join("models", "rf_model.pkl")
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    logger.info(f"Default Random Forest model saved to {model_path}")
    return model_path

def create_xgboost_model():
    """Create a simple XGBoost-like model for price prediction."""
    logger.info("Creating default XGBoost-like model...")
    
    try:
        # Try to import XGBoost
        import xgboost as xgb
        
        # Create a simple XGBoost model
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.1,
            random_state=42
        )
        
        # Create some dummy data for fitting
        X = np.random.rand(100, 10)  # 10 features
        y = np.random.randint(0, 2, 100)  # Binary classification
        
        # Fit the model
        model.fit(X, y)
        
    except ImportError:
        # If XGBoost is not available, use RandomForest as a fallback
        logger.warning("XGBoost not available, using RandomForest as fallback")
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=3,
            random_state=42
        )
        
        # Create some dummy data for fitting
        X = np.random.rand(100, 10)  # 10 features
        y = np.random.randint(0, 2, 100)  # Binary classification
        
        # Fit the model
        model.fit(X, y)
    
    # Save the model
    model_path = os.path.join("models", "xgboost_model.pkl")
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    logger.info(f"Default XGBoost-like model saved to {model_path}")
    return model_path

def create_scaler():
    """Create a standard scaler for feature normalization."""
    logger.info("Creating default StandardScaler...")
    
    # Create a simple scaler
    scaler = StandardScaler()
    
    # Create some dummy data for fitting
    X = np.random.rand(100, 10)  # 10 features
    
    # Fit the scaler
    scaler.fit(X)
    
    # Save the scaler
    scaler_path = os.path.join("models", "scaler.pkl")
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    
    logger.info(f"Default StandardScaler saved to {scaler_path}")
    return scaler_path

def create_default_config():
    """Create a default configuration file."""
    logger.info("Creating default configuration file...")
    
    config = {
        "models": {
            "random_forest": {
                "enabled": True,
                "path": "models/rf_model.pkl",
                "type": "sklearn",
                "weight": 0.5
            },
            "xgboost": {
                "enabled": True,
                "path": "models/xgboost_model.pkl",
                "type": "sklearn",
                "weight": 0.5
            }
        },
        "model_selection": {
            "method": "ensemble",
            "update_interval": 3600,
            "performance_window": 24
        },
        "prediction": {
            "threshold": 0.6,
            "horizon": 12,
            "min_models": 1
        },
        "trading": {
            "candle_limit": 200,
            "update_interval": 10,
            "scan_interval": 0.05,
            "trading_fee": 0.0026,
            "min_order_size_btc": 0.00005,
            "max_open_orders": 80,
            "confidence_threshold": 0.6
        },
        "risk": {
            "max_position_pct": 0.15,
            "max_drawdown_pct": 0.25,
            "max_open_positions": 10,
            "var_confidence": 0.95,
            "var_window": 100
        }
    }
    
    # Save the configuration
    config_path = "config.json"
    with open(config_path, 'w') as f:
        import json
        json.dump(config, f, indent=4)
    
    logger.info(f"Default configuration saved to {config_path}")
    return config_path

def main():
    """Create all default models and configuration."""
    logger.info("Creating default models and configuration...")
    
    # Create models
    rf_path = create_random_forest_model()
    xgb_path = create_xgboost_model()
    scaler_path = create_scaler()
    
    # Create configuration
    config_path = create_default_config()
    
    logger.info("Default models and configuration created successfully")
    logger.info(f"Random Forest model: {rf_path}")
    logger.info(f"XGBoost model: {xgb_path}")
    logger.info(f"Scaler: {scaler_path}")
    logger.info(f"Configuration: {config_path}")

if __name__ == "__main__":
    main()
