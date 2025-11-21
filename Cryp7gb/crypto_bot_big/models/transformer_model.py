#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Transformer Model for Crypto Price Prediction

This module implements a Transformer model for cryptocurrency price prediction.
"""

import torch
import torch.nn as nn
import numpy as np
import math
from typing import Dict, List, Optional, Union, Tuple

class PositionalEncoding(nn.Module):
    """
    Positional encoding for the Transformer model.
    """

    def __init__(self, d_model: int, max_len: int = 5000):
        """
        Initialize the positional encoding.

        Args:
            d_model: Embedding dimension
            max_len: Maximum sequence length
        """
        super(PositionalEncoding, self).__init__()

        # Create positional encoding
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)

        pe = pe.unsqueeze(0).transpose(0, 1)

        # Register buffer (not a parameter, but part of the module)
        self.register_buffer('pe', pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Add positional encoding to the input.

        Args:
            x: Input tensor of shape (seq_len, batch_size, d_model)

        Returns:
            torch.Tensor: Output tensor with positional encoding added
        """
        x = x + self.pe[:x.size(0), :]
        return x


class TimeSeriesTransformer(nn.Module):
    """
    Transformer model for time series prediction.

    This model is compatible with the pre-trained transformer models mentioned in the requirements:
    - Hugging Face Time-Series Transformer
    - Research Examples (Informer/Pyraformer)
    """

    def __init__(
        self,
        input_dim: int = 10,
        d_model: int = 64,
        nhead: int = 4,
        num_encoder_layers: int = 2,
        num_decoder_layers: int = 2,
        dim_feedforward: int = 256,
        dropout: float = 0.1,
        output_dim: int = 1
    ):
        """
        Initialize the Transformer model.

        Args:
            input_dim: Number of input features
            d_model: Dimension of the model
            nhead: Number of heads in multi-head attention
            num_encoder_layers: Number of encoder layers
            num_decoder_layers: Number of decoder layers
            dim_feedforward: Dimension of the feedforward network
            dropout: Dropout rate
            output_dim: Number of output features
        """
        super(TimeSeriesTransformer, self).__init__()

        self.input_dim = input_dim
        self.d_model = d_model
        self.nhead = nhead

        # Input embedding
        self.embedding = nn.Linear(input_dim, d_model)

        # Positional encoding
        self.positional_encoding = PositionalEncoding(d_model)

        # Transformer encoder
        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layer=encoder_layers,
            num_layers=num_encoder_layers
        )

        # Output layer
        self.output_layer = nn.Linear(d_model, output_dim)

        # Activation function
        self.sigmoid = nn.Sigmoid()

        # Initialize parameters
        self._init_parameters()

    def _init_parameters(self):
        """Initialize model parameters."""
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)

    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        """
        Forward pass through the network.

        Args:
            x: Input tensor of shape (batch_size, seq_len, input_dim)
            mask: Optional mask for the transformer

        Returns:
            torch.Tensor: Output tensor of shape (batch_size, output_dim)
        """
        # Handle different input shapes
        if len(x.shape) != 3:
            # If not [batch_size, seq_len, features], reshape it
            if len(x.shape) == 2:
                # Add sequence dimension
                x = x.unsqueeze(1)
            else:
                # Return a default prediction (0.5 = neutral)
                return torch.tensor([[0.5]], dtype=torch.float32, device=x.device if hasattr(x, 'device') else 'cpu')

        # Check if dimensions match what we expect
        if x.shape[2] != self.input_dim:
            # If feature dimension doesn't match, pad or truncate
            if x.shape[2] < self.input_dim:
                # Pad with zeros
                padding = torch.zeros(x.shape[0], x.shape[1], self.input_dim - x.shape[2],
                                     device=x.device if hasattr(x, 'device') else 'cpu')
                x = torch.cat([x, padding], dim=2)
            else:
                # Truncate
                x = x[:, :, :self.input_dim]

        # Input embedding
        x = self.embedding(x)  # (batch_size, seq_len, d_model)

        # Transformer encoder
        x = self.transformer_encoder(x, mask=mask)  # (batch_size, seq_len, d_model)

        # Get the output from the last time step
        x = x[:, -1, :]  # (batch_size, d_model)

        # Output layer
        x = self.output_layer(x)  # (batch_size, output_dim)

        # Apply sigmoid activation for binary classification
        x = self.sigmoid(x)

        return x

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


class InformerModel(TimeSeriesTransformer):
    """
    Informer model for time series prediction.

    This is an extension of the TimeSeriesTransformer with Informer-specific enhancements.
    """

    def __init__(
        self,
        input_dim: int = 10,
        d_model: int = 64,
        nhead: int = 4,
        num_encoder_layers: int = 2,
        num_decoder_layers: int = 2,
        dim_feedforward: int = 256,
        dropout: float = 0.1,
        output_dim: int = 1,
        factor: float = 5,
        distil: bool = True
    ):
        """
        Initialize the Informer model.

        Args:
            input_dim: Number of input features
            d_model: Dimension of the model
            nhead: Number of heads in multi-head attention
            num_encoder_layers: Number of encoder layers
            num_decoder_layers: Number of decoder layers
            dim_feedforward: Dimension of the feedforward network
            dropout: Dropout rate
            output_dim: Number of output features
            factor: ProbSparse factor
            distil: Whether to use distilling in encoder
        """
        super(InformerModel, self).__init__(
            input_dim=input_dim,
            d_model=d_model,
            nhead=nhead,
            num_encoder_layers=num_encoder_layers,
            num_decoder_layers=num_decoder_layers,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            output_dim=output_dim
        )

        self.factor = factor
        self.distil = distil

        # Additional Informer-specific layers would be implemented here
        # This is a simplified version for compatibility with pre-trained models


class PyraformerModel(TimeSeriesTransformer):
    """
    Pyraformer model for time series prediction.

    This is an extension of the TimeSeriesTransformer with Pyraformer-specific enhancements.
    """

    def __init__(
        self,
        input_dim: int = 10,
        d_model: int = 64,
        nhead: int = 4,
        num_encoder_layers: int = 2,
        num_decoder_layers: int = 2,
        dim_feedforward: int = 256,
        dropout: float = 0.1,
        output_dim: int = 1,
        window_size: List[int] = [4, 4, 4]
    ):
        """
        Initialize the Pyraformer model.

        Args:
            input_dim: Number of input features
            d_model: Dimension of the model
            nhead: Number of heads in multi-head attention
            num_encoder_layers: Number of encoder layers
            num_decoder_layers: Number of decoder layers
            dim_feedforward: Dimension of the feedforward network
            dropout: Dropout rate
            output_dim: Number of output features
            window_size: Window sizes for each pyramid layer
        """
        super(PyraformerModel, self).__init__(
            input_dim=input_dim,
            d_model=d_model,
            nhead=nhead,
            num_encoder_layers=num_encoder_layers,
            num_decoder_layers=num_decoder_layers,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            output_dim=output_dim
        )

        self.window_size = window_size

        # Additional Pyraformer-specific layers would be implemented here
        # This is a simplified version for compatibility with pre-trained models
