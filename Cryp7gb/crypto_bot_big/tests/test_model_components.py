"""
Test script for model components.

This script tests the model service components.
"""

import asyncio
import json
import logging
import os
import tempfile
import time
from typing import Dict

import numpy as np
import torch
import torch.nn as nn

from services.model.model_registry import ModelRegistry
from services.model.model_loader import ModelLoader
from services.model.model_trainer import ModelTrainer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_model_registry():
    """Test the model registry."""
    logger.info("Testing model registry...")
    
    # Create temporary directory for models
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create model registry
        registry = ModelRegistry(models_dir=temp_dir)
        
        # Initialize registry
        await registry.initialize()
        
        # Create a simple PyTorch model
        model = nn.Sequential(
            nn.Linear(10, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Serialize model
        buffer = tempfile.BytesIO()
        torch.save(model, buffer)
        model_data = buffer.getvalue()
        
        # Register model
        model_id = await registry.register_model(
            model_name="test_model",
            model_type="pytorch",
            model_data=model_data,
            description="Test model",
            metadata={"test": True}
        )
        
        logger.info(f"Registered model: {model_id}")
        
        # Get model info
        model_info = await registry.get_model(model_id)
        logger.info(f"Model info: {json.dumps(model_info, indent=2)}")
        
        # List models
        models = await registry.list_models()
        logger.info(f"Models: {json.dumps(models, indent=2)}")
        
        # Get model file
        model_file = await registry.get_model_file(model_id)
        logger.info(f"Model file size: {len(model_file)} bytes")
        
        # Update model metrics
        metrics = {
            "accuracy": 0.85,
            "precision": 0.82,
            "recall": 0.88,
            "f1": 0.85
        }
        
        await registry.update_model_metrics(model_id, metrics)
        
        # Get updated model info
        model_info = await registry.get_model(model_id)
        logger.info(f"Updated model info: {json.dumps(model_info, indent=2)}")
        
        # Clean up
        await registry.cleanup()
        
        logger.info("Model registry test completed")

async def test_model_loader():
    """Test the model loader."""
    logger.info("Testing model loader...")
    
    # Create temporary directory for models
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create model registry
        registry = ModelRegistry(models_dir=temp_dir)
        
        # Initialize registry
        await registry.initialize()
        
        # Create model loader
        loader = ModelLoader()
        
        # Create a simple PyTorch model
        model = nn.Sequential(
            nn.Linear(10, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Serialize model
        buffer = tempfile.BytesIO()
        torch.save(model, buffer)
        model_data = buffer.getvalue()
        
        # Register model
        model_id = await registry.register_model(
            model_name="test_model",
            model_type="pytorch",
            model_data=model_data,
            description="Test model",
            metadata={"test": True}
        )
        
        # Load model
        loaded_model = await loader.load_model(
            model_id=model_id,
            model_type="pytorch",
            model_registry=registry
        )
        
        logger.info(f"Loaded model: {loaded_model}")
        
        # Test prediction
        features = {"feature1": 0.1, "feature2": 0.2, "feature3": 0.3, "feature4": 0.4, "feature5": 0.5,
                   "feature6": 0.6, "feature7": 0.7, "feature8": 0.8, "feature9": 0.9, "feature10": 1.0}
        
        prediction = await loader.predict(
            model=loaded_model,
            model_type="pytorch",
            features=features
        )
        
        logger.info(f"Prediction: {prediction}")
        
        # Test batch prediction
        batch_features = [features.copy() for _ in range(5)]
        
        batch_prediction = await loader.predict(
            model=loaded_model,
            model_type="pytorch",
            features=batch_features,
            batch=True
        )
        
        logger.info(f"Batch prediction: {batch_prediction}")
        
        # Clean up
        await registry.cleanup()
        
        logger.info("Model loader test completed")

async def test_model_trainer():
    """Test the model trainer."""
    logger.info("Testing model trainer...")
    
    # Create temporary directory for models
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create model registry
        registry = ModelRegistry(models_dir=temp_dir)
        
        # Initialize registry
        await registry.initialize()
        
        # Create model trainer
        trainer = ModelTrainer(model_registry=registry)
        
        # Start training job
        job_id = await trainer.train_model(
            model_type="pytorch",
            model_name="test_model",
            dataset_id="test_dataset",
            hyperparameters={
                "hidden_size": 64,
                "num_layers": 2,
                "learning_rate": 0.001,
                "batch_size": 32,
                "epochs": 2
            },
            description="Test model"
        )
        
        logger.info(f"Started training job: {job_id}")
        
        # Wait for job to complete
        while True:
            job = await trainer.get_training_job(job_id)
            logger.info(f"Job status: {job['status']}")
            
            if job["status"] in ["completed", "failed"]:
                break
            
            await asyncio.sleep(1)
        
        # Get job details
        job = await trainer.get_training_job(job_id)
        logger.info(f"Job details: {json.dumps(job, indent=2)}")
        
        # Start evaluation job
        if job["status"] == "completed" and job["model_id"]:
            eval_job_id = await trainer.evaluate_model(
                model_id=job["model_id"],
                dataset_id="test_dataset"
            )
            
            logger.info(f"Started evaluation job: {eval_job_id}")
            
            # Wait for evaluation job to complete
            while True:
                eval_job = await trainer.get_evaluation_job(eval_job_id)
                logger.info(f"Evaluation job status: {eval_job['status']}")
                
                if eval_job["status"] in ["completed", "failed"]:
                    break
                
                await asyncio.sleep(1)
            
            # Get evaluation job details
            eval_job = await trainer.get_evaluation_job(eval_job_id)
            logger.info(f"Evaluation job details: {json.dumps(eval_job, indent=2)}")
        
        # Clean up
        await registry.cleanup()
        await trainer.cleanup()
        
        logger.info("Model trainer test completed")

async def test_lstm_model():
    """Test LSTM model for time series prediction."""
    logger.info("Testing LSTM model for time series prediction...")
    
    # Create LSTM model
    class LSTMModel(nn.Module):
        def __init__(self, input_size, hidden_size, num_layers, output_size):
            super(LSTMModel, self).__init__()
            self.hidden_size = hidden_size
            self.num_layers = num_layers
            self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
            self.fc = nn.Linear(hidden_size, output_size)
        
        def forward(self, x):
            # Initialize hidden state with zeros
            h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
            c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
            
            # Forward propagate LSTM
            out, _ = self.lstm(x, (h0, c0))
            
            # Decode the hidden state of the last time step
            out = self.fc(out[:, -1, :])
            return out
    
    # Create model
    input_size = 5  # Number of features
    hidden_size = 64
    num_layers = 2
    output_size = 1
    
    model = LSTMModel(input_size, hidden_size, num_layers, output_size)
    
    # Create sample data
    seq_length = 10
    batch_size = 3
    
    # Create random input and target
    x = torch.randn(batch_size, seq_length, input_size)
    y = torch.randn(batch_size, output_size)
    
    # Forward pass
    output = model(x)
    
    logger.info(f"Input shape: {x.shape}")
    logger.info(f"Output shape: {output.shape}")
    logger.info(f"Output: {output}")
    
    # Create temporary directory for models
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create model registry
        registry = ModelRegistry(models_dir=temp_dir)
        
        # Initialize registry
        await registry.initialize()
        
        # Serialize model
        buffer = tempfile.BytesIO()
        torch.save(model, buffer)
        model_data = buffer.getvalue()
        
        # Register model
        model_id = await registry.register_model(
            model_name="lstm_model",
            model_type="pytorch",
            model_data=model_data,
            description="LSTM model for time series prediction",
            metadata={
                "input_size": input_size,
                "hidden_size": hidden_size,
                "num_layers": num_layers,
                "output_size": output_size,
                "seq_length": seq_length
            }
        )
        
        logger.info(f"Registered LSTM model: {model_id}")
        
        # Clean up
        await registry.cleanup()
        
        logger.info("LSTM model test completed")

async def main():
    """Run all tests."""
    await test_model_registry()
    await test_model_loader()
    await test_model_trainer()
    await test_lstm_model()

if __name__ == "__main__":
    asyncio.run(main())
