#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create all pre-trained models for the cryptocurrency trading system.
"""

import os
import json
import logging
import importlib.util
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def import_module_from_file(module_name, file_path):
    """
    Import a module from a file path.
    
    Args:
        module_name: Name to give the module
        file_path: Path to the module file
        
    Returns:
        module: Imported module
    """
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

def create_all_models():
    """
    Create all pre-trained models.
    
    Returns:
        dict: Dictionary of model paths
    """
    logger.info("Creating all pre-trained models...")
    
    # Create models directory if it doesn't exist
    os.makedirs("models/pretrained", exist_ok=True)
    
    model_paths = {}
    
    # Create transformer model
    try:
        transformer_module = import_module_from_file("create_pretrained_transformer", "models/create_pretrained_model.py")
        model_paths["transformer"] = transformer_module.create_pretrained_model()
        logger.info(f"Transformer model created: {model_paths['transformer']}")
    except Exception as e:
        logger.error(f"Error creating transformer model: {e}")
    
    # Create LSTM model
    try:
        lstm_module = import_module_from_file("create_pretrained_lstm", "models/create_pretrained_lstm.py")
        model_paths["lstm"] = lstm_module.create_pretrained_lstm_model()
        logger.info(f"LSTM model created: {model_paths['lstm']}")
    except Exception as e:
        logger.error(f"Error creating LSTM model: {e}")
    
    # Create Random Forest model
    try:
        rf_module = import_module_from_file("create_pretrained_rf", "models/create_pretrained_rf.py")
        model_paths["random_forest"] = rf_module.create_pretrained_rf_model()
        logger.info(f"Random Forest model created: {model_paths['random_forest']}")
    except Exception as e:
        logger.error(f"Error creating Random Forest model: {e}")
    
    # Create XGBoost model
    try:
        xgb_module = import_module_from_file("create_pretrained_xgb", "models/create_pretrained_xgb.py")
        model_paths["xgboost"] = xgb_module.create_pretrained_xgb_model()
        logger.info(f"XGBoost model created: {model_paths['xgboost']}")
    except Exception as e:
        logger.error(f"Error creating XGBoost model: {e}")
    
    # Update main config.json
    update_main_config(model_paths)
    
    return model_paths

def update_main_config(model_paths):
    """
    Update the main config.json file to use all models.
    
    Args:
        model_paths: Dictionary of model paths
    """
    logger.info("Updating main config.json...")
    
    config_path = "config.json"
    
    # Load existing config if it exists
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Initialize models section if it doesn't exist
    if "models" not in config:
        config["models"] = {}
    
    # Add transformer model
    if "transformer" in model_paths and model_paths["transformer"]:
        config["models"]["transformer"] = {
            "enabled": True,
            "path": model_paths["transformer"],
            "type": "pytorch",
            "weight": 0.4
        }
    
    # Add LSTM model
    if "lstm" in model_paths and model_paths["lstm"]:
        config["models"]["lstm"] = {
            "enabled": True,
            "path": model_paths["lstm"],
            "type": "pytorch",
            "weight": 0.3
        }
    
    # Add Random Forest model
    if "random_forest" in model_paths and model_paths["random_forest"]:
        config["models"]["random_forest"] = {
            "enabled": True,
            "path": model_paths["random_forest"],
            "type": "sklearn",
            "weight": 0.15
        }
    
    # Add XGBoost model
    if "xgboost" in model_paths and model_paths["xgboost"]:
        config["models"]["xgboost"] = {
            "enabled": True,
            "path": model_paths["xgboost"],
            "type": "sklearn",
            "weight": 0.15
        }
    
    # Update model selection method
    if "model_selection" not in config:
        config["model_selection"] = {}
    
    config["model_selection"]["method"] = "ensemble"
    config["model_selection"]["update_interval"] = 3600
    config["model_selection"]["performance_window"] = 24
    
    # Save updated config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=4)
    
    logger.info(f"Config updated: {config_path}")

if __name__ == "__main__":
    create_all_models()
