#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Base Model for Crypto Price Prediction

This module implements a base model class for cryptocurrency price prediction.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Optional, Union, Any

class BaseModel(nn.Module):
    """
    Base model class for all PyTorch models.
    """
    
    def __init__(self):
        """Initialize the base model."""
        super(BaseModel, self).__init__()
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through the network.
        
        Args:
            x: Input tensor
            
        Returns:
            torch.Tensor: Output tensor
        """
        raise NotImplementedError("Subclasses must implement forward method")
    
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
    
    def get_params(self) -> Dict:
        """
        Get model parameters.
        
        Returns:
            Dict: Model parameters
        """
        return {
            "name": self.__class__.__name__,
            "num_parameters": sum(p.numel() for p in self.parameters())
        }


class SklearnModelWrapper:
    """
    Wrapper for scikit-learn models.
    
    This wrapper provides a consistent interface for scikit-learn models.
    """
    
    def __init__(self, model: Any):
        """
        Initialize the wrapper.
        
        Args:
            model: Scikit-learn model
        """
        self.model = model
    
    def predict(self, x: np.ndarray) -> np.ndarray:
        """
        Make predictions using the model.
        
        Args:
            x: Input features as numpy array
            
        Returns:
            np.ndarray: Predictions
        """
        return self.model.predict(x)
    
    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        """
        Make probability predictions using the model.
        
        Args:
            x: Input features as numpy array
            
        Returns:
            np.ndarray: Probability predictions
        """
        if hasattr(self.model, "predict_proba"):
            return self.model.predict_proba(x)
        else:
            # If model doesn't have predict_proba, return predictions as probabilities
            preds = self.model.predict(x)
            return np.array([[1-p, p] for p in preds])
    
    def get_params(self) -> Dict:
        """
        Get model parameters.
        
        Returns:
            Dict: Model parameters
        """
        if hasattr(self.model, "get_params"):
            return self.model.get_params()
        else:
            return {
                "name": self.model.__class__.__name__
            }


class RandomForestWrapper(SklearnModelWrapper):
    """
    Wrapper for Random Forest models.
    
    This wrapper provides additional functionality specific to Random Forest models.
    """
    
    def get_feature_importance(self) -> Dict:
        """
        Get feature importance.
        
        Returns:
            Dict: Feature importance
        """
        if hasattr(self.model, "feature_importances_"):
            return {
                "feature_importances": self.model.feature_importances_.tolist()
            }
        else:
            return {}


class XGBoostWrapper(SklearnModelWrapper):
    """
    Wrapper for XGBoost models.
    
    This wrapper provides additional functionality specific to XGBoost models.
    """
    
    def get_feature_importance(self) -> Dict:
        """
        Get feature importance.
        
        Returns:
            Dict: Feature importance
        """
        if hasattr(self.model, "feature_importances_"):
            return {
                "feature_importances": self.model.feature_importances_.tolist()
            }
        else:
            return {}
