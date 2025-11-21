#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Test script for the enhanced model manager with multiple ML models.
"""

import os
import time
import numpy as np
import pandas as pd
import logging
import json
from models.model_manager import ModelManager
from models.create_all_models import create_all_models

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_synthetic_data(num_samples=100, seq_length=60, input_dim=9):
    """
    Create synthetic data for testing the models.

    Args:
        num_samples: Number of samples
        seq_length: Sequence length for time series data
        input_dim: Number of input features

    Returns:
        dict: Dictionary of feature arrays for different model types
    """
    # Create random data
    sklearn_features = np.random.randn(num_samples, input_dim).astype(np.float32)
    sequence_features = np.random.randn(num_samples, seq_length, input_dim).astype(np.float32)

    return {
        "sklearn": sklearn_features,
        "keras": sequence_features,
        "pytorch": sequence_features
    }

def test_model_manager():
    """Test the enhanced model manager with multiple ML models."""
    logger.info("Testing enhanced model manager...")

    # Create all models if they don't exist
    if not os.path.exists("models/pretrained/transformer_model.pth"):
        logger.info("Creating pre-trained models...")
        create_all_models()

    # Initialize model manager
    model_manager = ModelManager(config_path="config.json", use_gpu=False)

    # Get initial metrics
    initial_metrics = model_manager.get_metrics()
    logger.info(f"Initial metrics: {json.dumps(initial_metrics, indent=2)}")

    # Create synthetic data
    features = create_synthetic_data()

    # Make predictions with all models
    logger.info("Making predictions with all models...")
    prediction = model_manager.predict(features)
    logger.info(f"Ensemble prediction: {prediction['signal']} with confidence {prediction['confidence']:.4f}")
    logger.info(f"Models used: {prediction['models_used']}")
    logger.info(f"Model predictions: {prediction['model_predictions']}")
    logger.info(f"Model confidences: {prediction['model_confidences']}")

    # Simulate feedback for model performance
    logger.info("Simulating feedback for model performance...")
    prediction_id = prediction["prediction_id"]

    # Update performance for each model (randomly correct or incorrect)
    for model_name in prediction["model_predictions"]:
        correct = np.random.choice([True, False], p=[0.7, 0.3])  # 70% correct
        model_manager.update_model_performance(model_name, correct, prediction_id)
        logger.info(f"Updated performance for {model_name}: {'correct' if correct else 'incorrect'}")

    # Make more predictions and update performance
    logger.info("Making more predictions and updating performance...")
    for i in range(10):
        # Create new synthetic data
        features = create_synthetic_data()

        # Make prediction
        prediction = model_manager.predict(features)
        prediction_id = prediction["prediction_id"]

        # Update performance for each model
        for model_name in prediction["model_predictions"]:
            correct = np.random.choice([True, False], p=[0.6, 0.4])  # 60% correct
            model_manager.update_model_performance(model_name, correct, prediction_id)

        # Sleep briefly to simulate time passing
        time.sleep(0.1)

    # Update model weights based on performance
    logger.info("Updating model weights based on performance...")
    model_manager.update_model_weights()

    # Get updated metrics
    updated_metrics = model_manager.get_metrics(include_history=True, window_hours=1)

    # Convert metrics to JSON-serializable format
    def convert_to_serializable(obj):
        if isinstance(obj, (np.int64, np.int32, np.int16, np.int8)):
            return int(obj)
        elif isinstance(obj, (np.float64, np.float32, np.float16)):
            return float(obj)
        elif isinstance(obj, (np.bool_)):
            return bool(obj)
        elif isinstance(obj, dict):
            return {k: convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_serializable(item) for item in obj]
        else:
            return obj

    serializable_metrics = convert_to_serializable(updated_metrics)
    logger.info(f"Updated metrics: {json.dumps(serializable_metrics, indent=2)}")

    # Make final prediction with updated weights
    logger.info("Making final prediction with updated weights...")
    final_prediction = model_manager.predict(features)
    logger.info(f"Final prediction: {final_prediction['signal']} with confidence {final_prediction['confidence']:.4f}")
    logger.info(f"Models used: {final_prediction['models_used']}")
    logger.info(f"Model predictions: {final_prediction['model_predictions']}")
    logger.info(f"Model confidences: {final_prediction['model_confidences']}")

    logger.info("Test completed successfully!")

if __name__ == "__main__":
    test_model_manager()
