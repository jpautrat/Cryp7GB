#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create a pre-trained LSTM model for cryptocurrency price prediction.
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import pandas as pd
import logging
from models.lstm_model import LSTMPricePredictor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_synthetic_data(seq_length=60, num_samples=1000, input_dim=9):
    """
    Create synthetic data for training the LSTM model.
    
    Args:
        seq_length: Sequence length
        num_samples: Number of samples
        input_dim: Number of input features
        
    Returns:
        tuple: (X, y) where X is the input sequences and y is the target values
    """
    # Create random input sequences
    X = np.random.randn(num_samples, seq_length, input_dim).astype(np.float32)
    
    # Create target values (simple function of the inputs)
    # Last value in sequence + some noise
    y = (X[:, -1, 0] + 0.1 * np.random.randn(num_samples)).reshape(-1, 1).astype(np.float32)
    
    # Convert to tensors
    X_tensor = torch.tensor(X, dtype=torch.float32)
    y_tensor = torch.tensor(y, dtype=torch.float32)
    
    return X_tensor, y_tensor

def train_lstm_model(X, y, input_dim=9, hidden_dim=64, num_layers=2, output_dim=1, epochs=10):
    """
    Train an LSTM model.
    
    Args:
        X: Input sequences
        y: Target values
        input_dim: Number of input features
        hidden_dim: Number of hidden units
        num_layers: Number of LSTM layers
        output_dim: Number of output features
        epochs: Number of training epochs
        
    Returns:
        LSTMPricePredictor: Trained LSTM model
    """
    # Create model
    model = LSTMPricePredictor(
        input_size=input_dim,
        hidden_size=hidden_dim,
        num_layers=num_layers,
        output_size=output_dim
    )
    
    # Define loss function and optimizer
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    
    # Train model
    model.train()
    for epoch in range(epochs):
        # Forward pass
        outputs = model(X)
        loss = criterion(outputs, y)
        
        # Backward and optimize
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        if (epoch + 1) % 2 == 0:
            logger.info(f'Epoch [{epoch+1}/{epochs}], Loss: {loss.item():.4f}')
    
    # Set model to evaluation mode
    model.eval()
    
    return model

def create_pretrained_lstm_model():
    """
    Create and save a pre-trained LSTM model.
    
    Returns:
        str: Path to the saved model
    """
    logger.info("Creating pre-trained LSTM model...")
    
    # Create models directory if it doesn't exist
    os.makedirs("models/pretrained", exist_ok=True)
    
    # Create synthetic data
    X, y = create_synthetic_data(seq_length=60, num_samples=1000, input_dim=9)
    
    # Train model
    model = train_lstm_model(
        X=X,
        y=y,
        input_dim=9,
        hidden_dim=64,
        num_layers=2,
        output_dim=1,
        epochs=10
    )
    
    # Save the model
    model_path = "models/pretrained/lstm_model.pth"
    torch.save(model, model_path)
    logger.info(f"Model saved to {model_path}")
    
    # Also save just the state dict for compatibility
    state_dict_path = "models/pretrained/lstm_state_dict.pth"
    torch.save(model.state_dict(), state_dict_path)
    logger.info(f"Model state dict saved to {state_dict_path}")
    
    # Create a config file that points to this model
    config_path = "models/pretrained/lstm_config.json"
    import json
    config = {
        "lstm": {
            "path": model_path,
            "type": "pytorch",
            "class_name": "LSTMPricePredictor",
            "input_dim": 9,
            "enabled": True,
            "weight": 0.3
        }
    }
    
    with open(config_path, "w") as f:
        json.dump(config, f, indent=4)
    
    logger.info(f"Model config saved to {config_path}")
    
    return model_path

if __name__ == "__main__":
    create_pretrained_lstm_model()
