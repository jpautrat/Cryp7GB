"""
Test Model Service

This script tests the model service for the institutional crypto trading system.
"""

import asyncio
import aiohttp
import argparse
import json
import logging
import os
import sys
import time
import numpy as np
import torch
import torch.nn as nn

from src.services.model.models.lstm_price_predictor import LSTMPricePredictor, create_lstm_model
from src.services.model.models.xgboost_price_predictor import create_xgboost_model
from src.services.model.models.autoencoder_anomaly_detector import create_autoencoder_model
from src.services.model.models.bert_sentiment_analyzer import create_bert_sentiment_analyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def test_lstm_model(session, base_url):
    """Test LSTM model."""
    logger.info("Testing LSTM model...")
    
    # Create LSTM model
    input_size = 10
    hidden_size = 64
    num_layers = 2
    output_size = 1
    
    model = create_lstm_model(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        output_size=output_size
    )
    
    # Serialize model
    buffer = io.BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    files = {
        'model_file': ('lstm_model.pt', model_data, 'application/octet-stream'),
    }
    
    data = {
        'model_name': 'lstm_price_predictor',
        'model_type': 'pytorch',
        'description': 'LSTM model for price prediction',
        'metadata': json.dumps({
            'input_size': input_size,
            'hidden_size': hidden_size,
            'num_layers': num_layers,
            'output_size': output_size
        })
    }
    
    async with session.post(f"{base_url}/models", data=data, files=files) as response:
        result = await response.json()
        model_id = result['model_id']
        logger.info(f"Registered LSTM model: {model_id}")
    
    # Make prediction
    features = {}
    for i in range(input_size):
        features[f"feature_{i}"] = np.random.rand()
    
    async with session.post(f"{base_url}/models/{model_id}/predict", json=features) as response:
        prediction = await response.json()
        logger.info(f"LSTM prediction: {prediction}")
    
    # Make batch prediction
    batch_features = [features.copy() for _ in range(5)]
    
    async with session.post(f"{base_url}/models/{model_id}/predict?batch=true", json=batch_features) as response:
        batch_prediction = await response.json()
        logger.info(f"LSTM batch prediction: {batch_prediction}")
    
    return model_id

async def test_xgboost_model(session, base_url):
    """Test XGBoost model."""
    logger.info("Testing XGBoost model...")
    
    # Create XGBoost model
    try:
        import xgboost as xgb
        
        # Create a simple XGBoost model
        model = xgb.XGBRegressor(n_estimators=10)
        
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
            files = {
                'model_file': ('xgboost_model.bin', model_data, 'application/octet-stream'),
            }
            
            data = {
                'model_name': 'xgboost_price_predictor',
                'model_type': 'xgboost',
                'description': 'XGBoost model for price prediction',
                'metadata': json.dumps({
                    'n_estimators': 10,
                    'max_depth': 3
                })
            }
            
            async with session.post(f"{base_url}/models", data=data, files=files) as response:
                result = await response.json()
                model_id = result['model_id']
                logger.info(f"Registered XGBoost model: {model_id}")
            
            # Make prediction
            features = {}
            for i in range(10):
                features[f"feature_{i}"] = np.random.rand()
            
            async with session.post(f"{base_url}/models/{model_id}/predict", json=features) as response:
                prediction = await response.json()
                logger.info(f"XGBoost prediction: {prediction}")
            
            return model_id
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
            
    except ImportError:
        logger.error("XGBoost is not installed. Skipping XGBoost test.")
        return None

async def main():
    """Run the model service test."""
    parser = argparse.ArgumentParser(description='Test the model service')
    parser.add_argument('--host', type=str, default='localhost', help='Host of the model service')
    parser.add_argument('--port', type=int, default=8506, help='Port of the model service')
    
    args = parser.parse_args()
    
    # Create base URL
    base_url = f"http://{args.host}:{args.port}"
    
    # Create HTTP session
    async with aiohttp.ClientSession() as session:
        # Test service health
        try:
            async with session.get(f"{base_url}/health") as response:
                health = await response.json()
                logger.info(f"Service health: {health}")
        except Exception as e:
            logger.error(f"Error checking service health: {e}")
            logger.error("Make sure the model service is running.")
            return
        
        # Test LSTM model
        lstm_model_id = await test_lstm_model(session, base_url)
        
        # Test XGBoost model
        xgboost_model_id = await test_xgboost_model(session, base_url)
        
        # List models
        async with session.get(f"{base_url}/models") as response:
            models = await response.json()
            logger.info(f"Models: {models}")

if __name__ == '__main__':
    import io
    import tempfile
    asyncio.run(main())
