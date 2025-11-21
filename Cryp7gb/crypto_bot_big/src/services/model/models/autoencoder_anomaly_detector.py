"""
Autoencoder Anomaly Detector for Institutional Crypto Trading System

This module implements an autoencoder model for anomaly detection in cryptocurrency markets.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from typing import Dict, List, Tuple, Optional
import matplotlib.pyplot as plt

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AutoencoderAnomalyDetector(nn.Module):
    """
    Autoencoder model for anomaly detection.
    """
    
    def __init__(
        self,
        input_size: int,
        hidden_sizes: List[int] = None,
        latent_size: int = 8,
        dropout: float = 0.2
    ):
        """
        Initialize the autoencoder model.
        
        Args:
            input_size: Number of input features
            hidden_sizes: List of hidden layer sizes for encoder
            latent_size: Size of latent space
            dropout: Dropout probability
        """
        super(AutoencoderAnomalyDetector, self).__init__()
        
        # Default hidden sizes
        if hidden_sizes is None:
            hidden_sizes = [64, 32]
        
        # Encoder layers
        encoder_layers = []
        
        # Input layer
        encoder_layers.append(nn.Linear(input_size, hidden_sizes[0]))
        encoder_layers.append(nn.ReLU())
        encoder_layers.append(nn.Dropout(dropout))
        
        # Hidden layers
        for i in range(len(hidden_sizes) - 1):
            encoder_layers.append(nn.Linear(hidden_sizes[i], hidden_sizes[i+1]))
            encoder_layers.append(nn.ReLU())
            encoder_layers.append(nn.Dropout(dropout))
        
        # Latent layer
        encoder_layers.append(nn.Linear(hidden_sizes[-1], latent_size))
        
        # Decoder layers
        decoder_layers = []
        
        # Latent to hidden
        decoder_layers.append(nn.Linear(latent_size, hidden_sizes[-1]))
        decoder_layers.append(nn.ReLU())
        decoder_layers.append(nn.Dropout(dropout))
        
        # Hidden layers
        for i in range(len(hidden_sizes) - 1, 0, -1):
            decoder_layers.append(nn.Linear(hidden_sizes[i], hidden_sizes[i-1]))
            decoder_layers.append(nn.ReLU())
            decoder_layers.append(nn.Dropout(dropout))
        
        # Output layer
        decoder_layers.append(nn.Linear(hidden_sizes[0], input_size))
        
        # Create encoder and decoder
        self.encoder = nn.Sequential(*encoder_layers)
        self.decoder = nn.Sequential(*decoder_layers)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        
        Args:
            x: Input tensor
            
        Returns:
            torch.Tensor: Reconstructed input
        """
        # Encode
        encoded = self.encoder(x)
        
        # Decode
        decoded = self.decoder(encoded)
        
        return decoded
    
    def encode(self, x: torch.Tensor) -> torch.Tensor:
        """
        Encode input.
        
        Args:
            x: Input tensor
            
        Returns:
            torch.Tensor: Encoded input
        """
        return self.encoder(x)


class AutoencoderAnomalyDetectorTrainer:
    """
    Trainer for autoencoder anomaly detector model.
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
        self.threshold = None
    
    def prepare_data(
        self,
        data: np.ndarray,
        train_ratio: float = 0.8
    ) -> Tuple[DataLoader, DataLoader, Tuple[np.ndarray, np.ndarray]]:
        """
        Prepare data for training.
        
        Args:
            data: Input data of shape (num_samples, num_features)
            train_ratio: Ratio of training data
            
        Returns:
            Tuple: Training and validation data loaders, normalization parameters
        """
        # Normalize data
        data_mean = data.mean(axis=0)
        data_std = data.std(axis=0)
        data_normalized = (data - data_mean) / data_std
        
        # Split data
        train_size = int(len(data_normalized) * train_ratio)
        
        train_data = data_normalized[:train_size]
        val_data = data_normalized[train_size:]
        
        # Convert to PyTorch tensors
        train_tensor = torch.tensor(train_data, dtype=torch.float32).to(self.device)
        val_tensor = torch.tensor(val_data, dtype=torch.float32).to(self.device)
        
        # Create datasets
        train_dataset = TensorDataset(train_tensor, train_tensor)  # Input = Target for autoencoder
        val_dataset = TensorDataset(val_tensor, val_tensor)
        
        # Create data loaders
        train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=64, shuffle=False)
        
        return train_loader, val_loader, (data_mean, data_std)
    
    def train(
        self,
        model: AutoencoderAnomalyDetector,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 100,
        learning_rate: float = 0.001,
        patience: int = 10
    ) -> Dict:
        """
        Train the model.
        
        Args:
            model: Autoencoder model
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
            
            for X_batch, _ in train_loader:
                # Forward pass
                outputs = model(X_batch)
                loss = criterion(outputs, X_batch)
                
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
                for X_batch, _ in val_loader:
                    outputs = model(X_batch)
                    loss = criterion(outputs, X_batch)
                    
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
        
        # Calculate reconstruction errors on training data
        reconstruction_errors = self._calculate_reconstruction_errors(model, train_loader)
        
        # Set threshold for anomaly detection (e.g., 95th percentile)
        self.threshold = np.percentile(reconstruction_errors, 95)
        
        logger.info(f"Anomaly threshold set to: {self.threshold:.6f}")
        
        # Add threshold to metrics
        metrics["threshold"] = self.threshold
        
        return metrics
    
    def _calculate_reconstruction_errors(
        self,
        model: AutoencoderAnomalyDetector,
        data_loader: DataLoader
    ) -> np.ndarray:
        """
        Calculate reconstruction errors.
        
        Args:
            model: Autoencoder model
            data_loader: Data loader
            
        Returns:
            np.ndarray: Reconstruction errors
        """
        model.eval()
        errors = []
        
        with torch.no_grad():
            for X_batch, _ in data_loader:
                # Forward pass
                outputs = model(X_batch)
                
                # Calculate reconstruction error (MSE)
                batch_errors = torch.mean((outputs - X_batch) ** 2, dim=1)
                
                errors.extend(batch_errors.cpu().numpy())
        
        return np.array(errors)
    
    def detect_anomalies(
        self,
        model: AutoencoderAnomalyDetector,
        data: np.ndarray,
        normalization_params: Tuple[np.ndarray, np.ndarray],
        threshold: Optional[float] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Detect anomalies in data.
        
        Args:
            model: Autoencoder model
            data: Input data
            normalization_params: Normalization parameters (mean, std)
            threshold: Anomaly threshold (if None, use the one from training)
            
        Returns:
            Tuple[np.ndarray, np.ndarray]: Anomaly scores and binary anomaly flags
        """
        # Set model to evaluation mode
        model.eval()
        
        # Get normalization parameters
        data_mean, data_std = normalization_params
        
        # Normalize data
        data_normalized = (data - data_mean) / data_std
        
        # Convert to tensor
        data_tensor = torch.tensor(data_normalized, dtype=torch.float32).to(self.device)
        
        # Calculate reconstruction errors
        with torch.no_grad():
            reconstructed = model(data_tensor)
            errors = torch.mean((reconstructed - data_tensor) ** 2, dim=1)
        
        # Convert to numpy
        anomaly_scores = errors.cpu().numpy()
        
        # Use threshold from training if not provided
        if threshold is None:
            threshold = self.threshold
        
        # Detect anomalies
        anomalies = anomaly_scores > threshold
        
        return anomaly_scores, anomalies
    
    def visualize_anomalies(
        self,
        data: np.ndarray,
        anomaly_scores: np.ndarray,
        anomalies: np.ndarray,
        timestamps: Optional[np.ndarray] = None,
        feature_names: Optional[List[str]] = None,
        save_path: Optional[str] = None
    ):
        """
        Visualize anomalies.
        
        Args:
            data: Input data
            anomaly_scores: Anomaly scores
            anomalies: Binary anomaly flags
            timestamps: Timestamps for x-axis
            feature_names: Feature names
            save_path: Path to save the visualization
        """
        # Create figure
        fig, axes = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
        
        # Plot data
        if timestamps is None:
            timestamps = np.arange(len(data))
        
        if feature_names is None:
            feature_names = [f"Feature {i+1}" for i in range(data.shape[1])]
        
        # Plot features
        for i in range(min(5, data.shape[1])):  # Plot up to 5 features
            axes[0].plot(timestamps, data[:, i], label=feature_names[i])
        
        axes[0].set_title("Feature Values")
        axes[0].set_ylabel("Value")
        axes[0].legend()
        axes[0].grid(True)
        
        # Plot anomaly scores
        axes[1].plot(timestamps, anomaly_scores, label="Anomaly Score")
        axes[1].axhline(y=self.threshold, color='r', linestyle='--', label=f"Threshold ({self.threshold:.4f})")
        
        # Highlight anomalies
        if np.any(anomalies):
            anomaly_indices = np.where(anomalies)[0]
            axes[1].scatter(timestamps[anomaly_indices], anomaly_scores[anomaly_indices], 
                           color='red', s=50, label="Anomalies")
            
            # Also highlight in the feature plot
            for i in anomaly_indices:
                axes[0].axvline(x=timestamps[i], color='r', alpha=0.3)
        
        axes[1].set_title("Anomaly Detection")
        axes[1].set_xlabel("Time")
        axes[1].set_ylabel("Anomaly Score")
        axes[1].legend()
        axes[1].grid(True)
        
        plt.tight_layout()
        
        # Save or show
        if save_path:
            plt.savefig(save_path)
        else:
            plt.show()


def create_autoencoder_model(
    input_size: int,
    hidden_sizes: List[int] = None,
    latent_size: int = 8,
    dropout: float = 0.2
) -> AutoencoderAnomalyDetector:
    """
    Create an autoencoder anomaly detector model.
    
    Args:
        input_size: Number of input features
        hidden_sizes: List of hidden layer sizes for encoder
        latent_size: Size of latent space
        dropout: Dropout probability
        
    Returns:
        AutoencoderAnomalyDetector: Autoencoder model
    """
    return AutoencoderAnomalyDetector(
        input_size=input_size,
        hidden_sizes=hidden_sizes,
        latent_size=latent_size,
        dropout=dropout
    )
