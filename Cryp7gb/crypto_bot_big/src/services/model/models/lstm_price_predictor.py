"""
LSTM Price Predictor for Institutional Crypto Trading System

This module implements an LSTM model for cryptocurrency price prediction.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from typing import Dict, List, Tuple, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LSTMPricePredictor(nn.Module):
    """
    LSTM model for cryptocurrency price prediction.
    """
    
    def __init__(
        self,
        input_size: int,
        hidden_size: int,
        num_layers: int,
        output_size: int,
        dropout: float = 0.2
    ):
        """
        Initialize the LSTM model.
        
        Args:
            input_size: Number of input features
            hidden_size: Number of hidden units
            num_layers: Number of LSTM layers
            output_size: Number of output features
            dropout: Dropout probability
        """
        super(LSTMPricePredictor, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        # Fully connected layer
        self.fc = nn.Linear(hidden_size, output_size)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            x: Input tensor of shape (batch_size, seq_length, input_size)
            
        Returns:
            torch.Tensor: Output tensor of shape (batch_size, output_size)
        """
        # Initialize hidden state with zeros
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        
        # Forward propagate LSTM
        out, _ = self.lstm(x, (h0, c0))
        
        # Decode the hidden state of the last time step
        out = self.fc(out[:, -1, :])
        
        return out


class LSTMPricePredictorTrainer:
    """
    Trainer for LSTM price predictor model.
    """
    
    def __init__(
        self,
        device: torch.device = None
    ):
        """
        Initialize the trainer.
        
        Args:
            device: PyTorch device to use for training
        """
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    def prepare_data(
        self,
        data: np.ndarray,
        seq_length: int,
        train_ratio: float = 0.8,
        target_column: int = -1
    ) -> Tuple[DataLoader, DataLoader]:
        """
        Prepare data for training.
        
        Args:
            data: Input data of shape (num_samples, num_features)
            seq_length: Sequence length
            train_ratio: Ratio of training data
            target_column: Index of target column
            
        Returns:
            Tuple[DataLoader, DataLoader]: Training and validation data loaders
        """
        # Normalize data
        data_mean = data.mean(axis=0)
        data_std = data.std(axis=0)
        data_normalized = (data - data_mean) / data_std
        
        # Create sequences
        X, y = [], []
        
        for i in range(len(data_normalized) - seq_length):
            X.append(data_normalized[i:i+seq_length])
            y.append(data_normalized[i+seq_length, target_column])
        
        X = np.array(X)
        y = np.array(y)
        
        # Split data
        train_size = int(len(X) * train_ratio)
        
        X_train, X_val = X[:train_size], X[train_size:]
        y_train, y_val = y[:train_size], y[train_size:]
        
        # Convert to PyTorch tensors
        X_train = torch.tensor(X_train, dtype=torch.float32).to(self.device)
        y_train = torch.tensor(y_train, dtype=torch.float32).unsqueeze(1).to(self.device)
        
        X_val = torch.tensor(X_val, dtype=torch.float32).to(self.device)
        y_val = torch.tensor(y_val, dtype=torch.float32).unsqueeze(1).to(self.device)
        
        # Create datasets
        train_dataset = TensorDataset(X_train, y_train)
        val_dataset = TensorDataset(X_val, y_val)
        
        # Create data loaders
        train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=64, shuffle=False)
        
        return train_loader, val_loader, (data_mean, data_std)
    
    def train(
        self,
        model: LSTMPricePredictor,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 100,
        learning_rate: float = 0.001,
        patience: int = 10
    ) -> Dict:
        """
        Train the model.
        
        Args:
            model: LSTM model
            train_loader: Training data loader
            val_loader: Validation data loader
            epochs: Number of epochs
            learning_rate: Learning rate
            patience: Early stopping patience
            
        Returns:
            Dict: Training metrics
        """
        # Move model to device
        model = model.to(self.device)
        
        # Define loss function and optimizer
        criterion = nn.MSELoss()
        optimizer = optim.Adam(model.parameters(), lr=learning_rate)
        
        # Training metrics
        metrics = {
            "train_loss": [],
            "val_loss": [],
            "best_val_loss": float("inf"),
            "best_epoch": 0
        }
        
        # Early stopping counter
        counter = 0
        
        # Train model
        for epoch in range(epochs):
            # Training
            model.train()
            train_loss = 0.0
            
            for X_batch, y_batch in train_loader:
                # Forward pass
                outputs = model(X_batch)
                loss = criterion(outputs, y_batch)
                
                # Backward pass and optimize
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item() * X_batch.size(0)
            
            train_loss /= len(train_loader.dataset)
            metrics["train_loss"].append(train_loss)
            
            # Validation
            model.eval()
            val_loss = 0.0
            
            with torch.no_grad():
                for X_batch, y_batch in val_loader:
                    outputs = model(X_batch)
                    loss = criterion(outputs, y_batch)
                    
                    val_loss += loss.item() * X_batch.size(0)
            
            val_loss /= len(val_loader.dataset)
            metrics["val_loss"].append(val_loss)
            
            # Print progress
            logger.info(f"Epoch {epoch+1}/{epochs}, Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}")
            
            # Check if this is the best model
            if val_loss < metrics["best_val_loss"]:
                metrics["best_val_loss"] = val_loss
                metrics["best_epoch"] = epoch
                
                # Save best model
                best_model = model.state_dict().copy()
                
                # Reset counter
                counter = 0
            else:
                counter += 1
            
            # Early stopping
            if counter >= patience:
                logger.info(f"Early stopping at epoch {epoch+1}")
                break
        
        # Load best model
        model.load_state_dict(best_model)
        
        return metrics
    
    def predict(
        self,
        model: LSTMPricePredictor,
        data: np.ndarray,
        seq_length: int,
        normalization_params: Tuple[np.ndarray, np.ndarray],
        target_column: int = -1,
        num_predictions: int = 1
    ) -> np.ndarray:
        """
        Make predictions with the model.
        
        Args:
            model: LSTM model
            data: Input data
            seq_length: Sequence length
            normalization_params: Normalization parameters (mean, std)
            target_column: Index of target column
            num_predictions: Number of future predictions
            
        Returns:
            np.ndarray: Predictions
        """
        # Set model to evaluation mode
        model.eval()
        
        # Get normalization parameters
        data_mean, data_std = normalization_params
        
        # Normalize data
        data_normalized = (data - data_mean) / data_std
        
        # Make predictions
        predictions = []
        
        # Use the last seq_length points for the first prediction
        input_seq = data_normalized[-seq_length:].copy()
        
        for _ in range(num_predictions):
            # Convert to tensor
            input_tensor = torch.tensor(input_seq.reshape(1, seq_length, -1), dtype=torch.float32).to(self.device)
            
            # Make prediction
            with torch.no_grad():
                output = model(input_tensor)
            
            # Convert to numpy
            pred = output.cpu().numpy()[0, 0]
            
            # Append prediction
            predictions.append(pred)
            
            # Update input sequence for next prediction
            if num_predictions > 1:
                # Create a new data point with the predicted value
                new_point = input_seq[-1].copy()
                new_point[target_column] = pred
                
                # Remove the first point and add the new point
                input_seq = np.vstack([input_seq[1:], new_point])
        
        # Denormalize predictions
        predictions = np.array(predictions) * data_std[target_column] + data_mean[target_column]
        
        return predictions


def create_lstm_model(
    input_size: int,
    hidden_size: int = 64,
    num_layers: int = 2,
    output_size: int = 1,
    dropout: float = 0.2
) -> LSTMPricePredictor:
    """
    Create an LSTM price predictor model.
    
    Args:
        input_size: Number of input features
        hidden_size: Number of hidden units
        num_layers: Number of LSTM layers
        output_size: Number of output features
        dropout: Dropout probability
        
    Returns:
        LSTMPricePredictor: LSTM model
    """
    return LSTMPricePredictor(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        output_size=output_size,
        dropout=dropout
    )
