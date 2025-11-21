#!/usr/bin/env python
"""
Initialize Models for Institutional Crypto Trading System

This script initializes the model registry with pre-trained models.
It copies models from models/pretrained to data/models and registers them.
"""

import asyncio
import json
import logging
import os
import sys
import shutil
import torch
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/init_models.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Apply event loop patch for Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    logger.info("Applied Windows event loop patch (SelectorEventLoop)")

# Add project root to path
sys.path.insert(0, os.path.abspath("."))

from src.services.model.model_registry import ModelRegistry

async def copy_and_register_model(registry, source_path, model_name, model_type, description, metadata=None):
    """
    Copy a model file to the data/models directory and register it.
    
    Args:
        registry: Model registry instance
        source_path: Source path of the model file
        model_name: Name of the model
        model_type: Type of the model (pytorch, sklearn, etc.)
        description: Model description
        metadata: Model metadata
        
    Returns:
        str: Model ID
    """
    logger.info(f"Copying and registering model: {model_name} from {source_path}")
    
    try:
        # Read model file
        with open(source_path, "rb") as f:
            model_data = f.read()
        
        # Register model
        model_id = await registry.register_model(
            model_name=model_name,
            model_type=model_type,
            model_data=model_data,
            description=description,
            metadata=metadata or {}
        )
        
        logger.info(f"Successfully registered model: {model_id} ({model_name})")
        return model_id
        
    except Exception as e:
        logger.error(f"Error copying and registering model {model_name}: {e}")
        raise

async def register_lstm_model(registry):
    """Register LSTM model."""
    logger.info("Registering LSTM model...")
    
    # Source path
    source_path = "models/pretrained/lstm_model.pth"
    
    # Load config
    config_path = "models/pretrained/lstm_config.json"
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = json.load(f)
    else:
        config = {
            "input_size": 10,
            "hidden_size": 64,
            "num_layers": 2,
            "output_size": 1,
            "dropout": 0.2,
            "sequence_length": 20
        }
    
    # Register model
    model_id = await copy_and_register_model(
        registry=registry,
        source_path=source_path,
        model_name="lstm_price_predictor",
        model_type="pytorch",
        description="LSTM model for cryptocurrency price prediction",
        metadata=config
    )
    
    return model_id

async def register_transformer_model(registry):
    """Register Transformer model."""
    logger.info("Registering Transformer model...")
    
    # Source path
    source_path = "models/pretrained/transformer_model.pth"
    
    # Default config
    config = {
        "input_size": 10,
        "d_model": 128,
        "nhead": 8,
        "num_encoder_layers": 3,
        "num_decoder_layers": 3,
        "dim_feedforward": 512,
        "dropout": 0.1,
        "sequence_length": 20
    }
    
    # Register model
    model_id = await copy_and_register_model(
        registry=registry,
        source_path=source_path,
        model_name="transformer_price_predictor",
        model_type="pytorch",
        description="Transformer model for cryptocurrency price prediction",
        metadata=config
    )
    
    return model_id

async def register_rf_model(registry):
    """Register Random Forest model."""
    logger.info("Registering Random Forest model...")
    
    # Source path
    source_path = "models/pretrained/rf_model.pkl"
    
    # Load config
    config_path = "models/pretrained/rf_config.json"
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = json.load(f)
    else:
        config = {
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_split": 2,
            "min_samples_leaf": 1,
            "max_features": "auto",
            "bootstrap": True,
            "random_state": 42
        }
    
    # Register model
    model_id = await copy_and_register_model(
        registry=registry,
        source_path=source_path,
        model_name="random_forest_price_predictor",
        model_type="sklearn",
        description="Random Forest model for cryptocurrency price prediction",
        metadata=config
    )
    
    return model_id

async def register_xgb_model(registry):
    """Register XGBoost model."""
    logger.info("Registering XGBoost model...")
    
    # Source path
    source_path = "models/pretrained/xgb_model.pkl"
    
    # Load config
    config_path = "models/pretrained/xgb_config.json"
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = json.load(f)
    else:
        config = {
            "n_estimators": 100,
            "max_depth": 6,
            "learning_rate": 0.1,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "objective": "reg:squarederror",
            "random_state": 42
        }
    
    # Register model
    model_id = await copy_and_register_model(
        registry=registry,
        source_path=source_path,
        model_name="xgboost_price_predictor",
        model_type="xgboost",
        description="XGBoost model for cryptocurrency price prediction",
        metadata=config
    )
    
    return model_id

async def main():
    """Initialize models."""
    logger.info("=" * 80)
    logger.info("INITIALIZING MODELS FOR INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM")
    logger.info("=" * 80)
    
    # Create necessary directories
    os.makedirs("data", exist_ok=True)
    os.makedirs("data/models", exist_ok=True)
    os.makedirs("data/versions", exist_ok=True)
    os.makedirs("data/lifecycle", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # Create model registry
    registry = ModelRegistry(models_dir="data/models")
    await registry.initialize()
    
    # Register models
    model_ids = []
    
    # Register LSTM model
    if os.path.exists("models/pretrained/lstm_model.pth"):
        lstm_id = await register_lstm_model(registry)
        model_ids.append(lstm_id)
    else:
        logger.error("LSTM model file not found: models/pretrained/lstm_model.pth")
    
    # Register Transformer model
    if os.path.exists("models/pretrained/transformer_model.pth"):
        transformer_id = await register_transformer_model(registry)
        model_ids.append(transformer_id)
    else:
        logger.error("Transformer model file not found: models/pretrained/transformer_model.pth")
    
    # Register Random Forest model
    if os.path.exists("models/pretrained/rf_model.pkl"):
        rf_id = await register_rf_model(registry)
        model_ids.append(rf_id)
    else:
        logger.error("Random Forest model file not found: models/pretrained/rf_model.pkl")
    
    # Register XGBoost model
    if os.path.exists("models/pretrained/xgb_model.pkl"):
        xgb_id = await register_xgb_model(registry)
        model_ids.append(xgb_id)
    else:
        logger.error("XGBoost model file not found: models/pretrained/xgb_model.pkl")
    
    # Clean up
    await registry.cleanup()
    
    if model_ids:
        logger.info(f"Successfully registered {len(model_ids)} models: {model_ids}")
        logger.info("Model initialization completed successfully")
    else:
        logger.error("No models were registered. Check if model files exist in models/pretrained directory.")
        sys.exit(1)
    
    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())
