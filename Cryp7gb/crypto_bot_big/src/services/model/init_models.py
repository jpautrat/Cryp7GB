"""
Initialize Models for Institutional Crypto Trading System

This script initializes pre-trained models for the model service.
"""

import asyncio
import json
import logging
import os
import sys
import io
import tempfile
import numpy as np
import torch
import torch.nn as nn

from src.services.model.model_registry import ModelRegistry
from src.services.model.models.lstm_price_predictor import create_lstm_model
from src.services.model.models.xgboost_price_predictor import create_xgboost_model
from src.services.model.models.autoencoder_anomaly_detector import create_autoencoder_model

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def init_lstm_model(registry, config):
    """Initialize LSTM model."""
    logger.info("Initializing LSTM model...")
    
    # Get model configuration
    model_config = config.get("models", {}).get("lstm_price_predictor", {})
    
    input_size = model_config.get("input_size", 10)
    hidden_size = model_config.get("hidden_size", 64)
    num_layers = model_config.get("num_layers", 2)
    output_size = model_config.get("output_size", 1)
    dropout = model_config.get("dropout", 0.2)
    
    # Create model
    model = create_lstm_model(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        output_size=output_size,
        dropout=dropout
    )
    
    # Serialize model
    buffer = io.BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    model_id = await registry.register_model(
        model_name="lstm_price_predictor",
        model_type="pytorch",
        model_data=model_data,
        description="LSTM model for cryptocurrency price prediction",
        metadata={
            "input_size": input_size,
            "hidden_size": hidden_size,
            "num_layers": num_layers,
            "output_size": output_size,
            "dropout": dropout
        }
    )
    
    logger.info(f"Registered LSTM model: {model_id}")
    
    return model_id

async def init_xgboost_model(registry, config):
    """Initialize XGBoost model."""
    logger.info("Initializing XGBoost model...")
    
    try:
        import xgboost as xgb
        
        # Get model configuration
        model_config = config.get("models", {}).get("xgboost_price_predictor", {})
        
        n_estimators = model_config.get("n_estimators", 100)
        max_depth = model_config.get("max_depth", 6)
        learning_rate = model_config.get("learning_rate", 0.1)
        subsample = model_config.get("subsample", 0.8)
        colsample_bytree = model_config.get("colsample_bytree", 0.8)
        
        # Create model
        model = xgb.XGBRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            colsample_bytree=colsample_bytree
        )
        
        # Train on dummy data
        X = np.random.rand(100, 10)
        y = np.random.rand(100)
        model.fit(X, y)
        
        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            model.save_model(temp_path)
            
            with open(temp_path, "rb") as f:
                model_data = f.read()
            
            # Register model
            model_id = await registry.register_model(
                model_name="xgboost_price_predictor",
                model_type="xgboost",
                model_data=model_data,
                description="XGBoost model for cryptocurrency price prediction",
                metadata={
                    "n_estimators": n_estimators,
                    "max_depth": max_depth,
                    "learning_rate": learning_rate,
                    "subsample": subsample,
                    "colsample_bytree": colsample_bytree
                }
            )
            
            logger.info(f"Registered XGBoost model: {model_id}")
            
            return model_id
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
            
    except ImportError:
        logger.error("XGBoost is not installed. Skipping XGBoost model initialization.")
        return None

async def init_autoencoder_model(registry, config):
    """Initialize autoencoder model."""
    logger.info("Initializing autoencoder model...")
    
    # Get model configuration
    model_config = config.get("models", {}).get("autoencoder_anomaly_detector", {})
    
    input_size = model_config.get("input_size", 10)
    hidden_sizes = model_config.get("hidden_sizes", [64, 32])
    latent_size = model_config.get("latent_size", 8)
    dropout = model_config.get("dropout", 0.2)
    
    # Create model
    model = create_autoencoder_model(
        input_size=input_size,
        hidden_sizes=hidden_sizes,
        latent_size=latent_size,
        dropout=dropout
    )
    
    # Serialize model
    buffer = io.BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    model_id = await registry.register_model(
        model_name="autoencoder_anomaly_detector",
        model_type="pytorch",
        model_data=model_data,
        description="Autoencoder model for anomaly detection in cryptocurrency markets",
        metadata={
            "input_size": input_size,
            "hidden_sizes": hidden_sizes,
            "latent_size": latent_size,
            "dropout": dropout
        }
    )
    
    logger.info(f"Registered autoencoder model: {model_id}")
    
    return model_id

async def main():
    """Initialize models."""
    # Load configuration
    config_path = 'config.json'
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Get model directory
    models_dir = config.get("services", {}).get("model", {}).get("models_dir", "data/models")
    
    # Create model registry
    registry = ModelRegistry(models_dir=models_dir)
    await registry.initialize()
    
    # Initialize models
    await init_lstm_model(registry, config)
    await init_xgboost_model(registry, config)
    await init_autoencoder_model(registry, config)
    
    # Clean up
    await registry.cleanup()
    
    logger.info("Model initialization completed")

if __name__ == '__main__':
    asyncio.run(main())
