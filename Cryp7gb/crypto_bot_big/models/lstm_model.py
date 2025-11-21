#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
LSTM Model for Crypto Price Prediction

This module implements an LSTM model for cryptocurrency price prediction.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Tuple, Dict, List, Optional, Union

class LSTMModel(nn.Module):
    """
    LSTM Model for time series prediction.

    This model is compatible with the pre-trained LSTM models mentioned in the requirements:
    - Hugging Face Keras LSTM (BTC-USD)
    - GitHub LSTM (Order Book Data)
    """

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        num_layers: int = 2,
        output_dim: int = 1,
        dropout: float = 0.2
    ):
        """
        Initialize the LSTM model.

        Args:
            input_dim: Number of input features
            hidden_dim: Number of hidden units
            num_layers: Number of LSTM layers
            output_dim: Number of output features
            dropout: Dropout rate
        """
        super(LSTMModel, self).__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.output_dim = output_dim

        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        # Fully connected output layer
        self.fc = nn.Linear(hidden_dim, output_dim)

        # Activation function
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through the network.

        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)

        Returns:
            torch.Tensor: Output tensor of shape (batch_size, output_dim)
        """
        # Initialize hidden state with zeros
        batch_size = x.size(0)
        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(x.device)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(x.device)

        # Forward propagate LSTM
        out, _ = self.lstm(x, (h0, c0))  # out: tensor of shape (batch_size, seq_length, hidden_dim)

        # Get the output from the last time step
        out = out[:, -1, :]

        # Apply fully connected layer
        out = self.fc(out)

        # Apply sigmoid activation for binary classification
        out = self.sigmoid(out)

        return out

    def predict(self, x: np.ndarray) -> np.ndarray:
        """
        Make predictions using the model.

        Args:
            x: Input features as numpy array

        Returns:
            np.ndarray: Predictions
        """
        # Convert to tensor
        x_tensor = torch.tensor(x, dtype=torch.float32)

        # Make sure the model is in evaluation mode
        self.eval()

        # Make prediction
        with torch.no_grad():
            y_pred = self.forward(x_tensor)

        # Convert to numpy
        return y_pred.cpu().numpy()


class LSTMPricePredictor(nn.Module):
    """
    LSTM Price Predictor for cryptocurrency price prediction.

    This model is designed for predicting cryptocurrency prices using LSTM architecture.
    """

    def __init__(
        self,
        input_size: int = 9,
        hidden_size: int = 64,
        num_layers: int = 2,
        output_size: int = 1,
        dropout: float = 0.2
    ):
        """
        Initialize the LSTM Price Predictor.

        Args:
            input_size: Number of input features
            hidden_size: Number of hidden units
            num_layers: Number of LSTM layers
            output_size: Number of output features
            dropout: Dropout rate
        """
        super(LSTMPricePredictor, self).__init__()

        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.output_size = output_size

        # LSTM layers
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        # Fully connected output layer
        self.fc = nn.Linear(hidden_size, output_size)

        # Activation function
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through the network.

        Args:
            x: Input tensor of shape (batch_size, seq_len, input_size)

        Returns:
            torch.Tensor: Output tensor of shape (batch_size, output_size)
        """
        # Initialize hidden state with zeros
        batch_size = x.size(0)
        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_size).to(x.device)

        # Forward propagate LSTM
        out, _ = self.lstm(x, (h0, c0))  # out: tensor of shape (batch_size, seq_length, hidden_size)

        # Get the output from the last time step
        out = out[:, -1, :]

        # Apply fully connected layer
        out = self.fc(out)

        # Apply sigmoid activation for binary classification
        out = self.sigmoid(out)

        return out

    def predict(self, x: np.ndarray) -> np.ndarray:
        """
        Make predictions using the model.

        Args:
            x: Input features as numpy array

        Returns:
            np.ndarray: Predictions
        """
        # Convert to tensor
        x_tensor = torch.tensor(x, dtype=torch.float32)

        # Make sure the model is in evaluation mode
        self.eval()

        # Make prediction
        with torch.no_grad():
            y_pred = self.forward(x_tensor)

        # Convert to numpy
        return y_pred.cpu().numpy()


class LSTMAutoencoder(nn.Module):
    """
    LSTM Autoencoder for anomaly detection.

    This model is compatible with the pre-trained autoencoder models mentioned in the requirements:
    - LSTM Autoencoder for Anomaly Detection
    - OneSafe Autoencoder Framework
    """

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2
    ):
        """
        Initialize the LSTM Autoencoder.

        Args:
            input_dim: Number of input features
            hidden_dim: Number of hidden units
            num_layers: Number of LSTM layers
            dropout: Dropout rate
        """
        super(LSTMAutoencoder, self).__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # Encoder
        self.encoder = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        # Decoder
        self.decoder = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=input_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        # Fully connected output layer
        self.fc = nn.Linear(hidden_dim, input_dim)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Forward pass through the network.

        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)

        Returns:
            Tuple[torch.Tensor, torch.Tensor]: (reconstructed output, encoded representation)
        """
        # Initialize hidden state with zeros
        batch_size = x.size(0)
        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(x.device)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_dim).to(x.device)

        # Forward propagate encoder
        encoded, (h_n, c_n) = self.encoder(x, (h0, c0))

        # Get the encoded representation (last hidden state)
        encoded_repr = encoded[:, -1, :].unsqueeze(1).repeat(1, x.size(1), 1)

        # Forward propagate decoder
        decoded, _ = self.decoder(encoded_repr)

        # Apply fully connected layer
        reconstructed = self.fc(decoded)

        return reconstructed, encoded[:, -1, :]

    def detect_anomalies(self, x: np.ndarray, threshold: float = 0.1) -> Dict:
        """
        Detect anomalies using reconstruction error.

        Args:
            x: Input features as numpy array
            threshold: Threshold for anomaly detection

        Returns:
            Dict: Anomaly detection results
        """
        # Convert to tensor
        x_tensor = torch.tensor(x, dtype=torch.float32)

        # Make sure the model is in evaluation mode
        self.eval()

        # Make prediction
        with torch.no_grad():
            reconstructed, encoded = self.forward(x_tensor)

        # Calculate reconstruction error
        reconstruction_error = torch.mean(torch.abs(x_tensor - reconstructed), dim=2)

        # Convert to numpy
        reconstruction_error = reconstruction_error.cpu().numpy()

        # Detect anomalies
        anomalies = reconstruction_error > threshold

        return {
            "reconstruction_error": reconstruction_error,
            "anomalies": anomalies,
            "encoded": encoded.cpu().numpy()
        }
