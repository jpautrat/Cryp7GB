"""
Model Loader for Institutional Crypto Trading System

This module implements functionality for loading and using machine learning models
from various frameworks (PyTorch, TensorFlow, scikit-learn, etc.).
"""

import asyncio
import io
import json
import logging
import os
import pickle
import tempfile
from typing import Any, Dict, List, Optional, Union

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import tensorflow as tf
from tensorflow import keras

from src.services.model.model_registry import ModelRegistry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelLoader:
    """
    Loader for machine learning models from various frameworks.
    Handles loading, inference, and conversion between formats.
    """
    
    def __init__(self, device: torch.device = None):
        """
        Initialize the model loader.
        
        Args:
            device: PyTorch device to use for inference
        """
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize TensorFlow
        self._init_tensorflow()
    
    def _init_tensorflow(self):
        """Initialize TensorFlow with appropriate settings."""
        # Set TensorFlow logging level
        tf.get_logger().setLevel('ERROR')
        
        # Configure TensorFlow to use GPU if available
        gpus = tf.config.list_physical_devices('GPU')
        if gpus:
            try:
                # Set memory growth to avoid allocating all GPU memory
                for gpu in gpus:
                    tf.config.experimental.set_memory_growth(gpu, True)
                logger.info(f"TensorFlow using {len(gpus)} GPU(s)")
            except RuntimeError as e:
                logger.error(f"Error configuring TensorFlow GPU: {e}")
        else:
            logger.info("TensorFlow using CPU")
    
    async def load_model(
        self,
        model_id: str,
        model_type: str,
        model_registry: ModelRegistry
    ) -> Any:
        """
        Load a model from the registry.
        
        Args:
            model_id: Model ID
            model_type: Model type (e.g., pytorch, tensorflow, sklearn)
            model_registry: Model registry instance
            
        Returns:
            Loaded model
        """
        # Get model data
        model_data = await model_registry.get_model_data(model_id)
        if not model_data:
            raise ValueError(f"Model not found: {model_id}")
        
        # Load model based on type
        if model_type.lower() == "pytorch":
            return await self._load_pytorch_model(model_data)
        elif model_type.lower() in ["tensorflow", "keras"]:
            return await self._load_tensorflow_model(model_data)
        elif model_type.lower() in ["sklearn", "scikit-learn"]:
            return await self._load_sklearn_model(model_data)
        elif model_type.lower() == "xgboost":
            return await self._load_xgboost_model(model_data)
        elif model_type.lower() == "lightgbm":
            return await self._load_lightgbm_model(model_data)
        else:
            raise ValueError(f"Unsupported model type: {model_type}")
    
    async def _load_pytorch_model(self, model_data: bytes) -> nn.Module:
        """
        Load a PyTorch model.
        
        Args:
            model_data: Model data as bytes
            
        Returns:
            nn.Module: PyTorch model
        """
        # Load model in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        model = await loop.run_in_executor(
            None,
            lambda: torch.load(io.BytesIO(model_data), map_location=self.device)
        )
        
        # Set model to evaluation mode
        model.eval()
        
        return model
    
    async def _load_tensorflow_model(self, model_data: bytes) -> keras.Model:
        """
        Load a TensorFlow/Keras model.
        
        Args:
            model_data: Model data as bytes
            
        Returns:
            keras.Model: TensorFlow/Keras model
        """
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(model_data)
            temp_path = temp_file.name
        
        try:
            # Load model in a separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            model = await loop.run_in_executor(
                None,
                lambda: keras.models.load_model(temp_path)
            )
            
            return model
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
    
    async def _load_sklearn_model(self, model_data: bytes) -> Any:
        """
        Load a scikit-learn model.
        
        Args:
            model_data: Model data as bytes
            
        Returns:
            Any: scikit-learn model
        """
        # Load model in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        model = await loop.run_in_executor(
            None,
            lambda: pickle.loads(model_data)
        )
        
        return model
    
    async def _load_xgboost_model(self, model_data: bytes) -> Any:
        """
        Load an XGBoost model.
        
        Args:
            model_data: Model data as bytes
            
        Returns:
            Any: XGBoost model
        """
        # Import XGBoost here to avoid dependency issues
        import xgboost as xgb
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(model_data)
            temp_path = temp_file.name
        
        try:
            # Load model in a separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            model = await loop.run_in_executor(
                None,
                lambda: xgb.Booster(model_file=temp_path)
            )
            
            return model
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
    
    async def _load_lightgbm_model(self, model_data: bytes) -> Any:
        """
        Load a LightGBM model.
        
        Args:
            model_data: Model data as bytes
            
        Returns:
            Any: LightGBM model
        """
        # Import LightGBM here to avoid dependency issues
        import lightgbm as lgb
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_file.write(model_data)
            temp_path = temp_file.name
        
        try:
            # Load model in a separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            model = await loop.run_in_executor(
                None,
                lambda: lgb.Booster(model_file=temp_path)
            )
            
            return model
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
    
    async def predict(
        self,
        model: Any,
        model_type: str,
        features: Union[Dict, List[Dict]],
        batch: bool = False
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a model.
        
        Args:
            model: Loaded model
            model_type: Model type (e.g., pytorch, tensorflow, sklearn)
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Convert features to appropriate format
        if model_type.lower() == "pytorch":
            return await self._predict_pytorch(model, features, batch)
        elif model_type.lower() in ["tensorflow", "keras"]:
            return await self._predict_tensorflow(model, features, batch)
        elif model_type.lower() in ["sklearn", "scikit-learn"]:
            return await self._predict_sklearn(model, features, batch)
        elif model_type.lower() == "xgboost":
            return await self._predict_xgboost(model, features, batch)
        elif model_type.lower() == "lightgbm":
            return await self._predict_lightgbm(model, features, batch)
        else:
            raise ValueError(f"Unsupported model type: {model_type}")
    
    async def _predict_pytorch(
        self,
        model: nn.Module,
        features: Union[Dict, List[Dict]],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a PyTorch model.
        
        Args:
            model: PyTorch model
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Convert features to tensor
        if batch:
            # Process as batch
            if isinstance(features, list):
                # Convert list of dictionaries to tensor
                features_array = np.array([list(f.values()) for f in features], dtype=np.float32)
                features_tensor = torch.tensor(features_array, device=self.device)
            else:
                raise ValueError("Batch prediction requires a list of feature dictionaries")
        else:
            # Process single sample
            if isinstance(features, dict):
                # Convert dictionary to tensor
                features_array = np.array(list(features.values()), dtype=np.float32)
                features_tensor = torch.tensor(features_array, device=self.device).unsqueeze(0)
            else:
                raise ValueError("Single prediction requires a feature dictionary")
        
        # Make prediction
        with torch.no_grad():
            output = model(features_tensor)
        
        # Convert output to numpy
        if isinstance(output, torch.Tensor):
            output_np = output.cpu().numpy()
        else:
            # Handle case where model returns a tuple or list
            output_np = [o.cpu().numpy() if isinstance(o, torch.Tensor) else o for o in output]
        
        # Format result
        if batch:
            # Return list of predictions
            if isinstance(output_np, np.ndarray):
                return [{"prediction": float(pred)} for pred in output_np]
            else:
                # Handle multiple outputs
                return [{"prediction": [float(o[i]) for o in output_np]} for i in range(len(features))]
        else:
            # Return single prediction
            if isinstance(output_np, np.ndarray):
                return {"prediction": float(output_np[0])}
            else:
                # Handle multiple outputs
                return {"prediction": [float(o[0]) for o in output_np]}
    
    async def _predict_tensorflow(
        self,
        model: keras.Model,
        features: Union[Dict, List[Dict]],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a TensorFlow/Keras model.
        
        Args:
            model: TensorFlow/Keras model
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Convert features to numpy array
        if batch:
            # Process as batch
            if isinstance(features, list):
                # Convert list of dictionaries to numpy array
                features_array = np.array([list(f.values()) for f in features], dtype=np.float32)
            else:
                raise ValueError("Batch prediction requires a list of feature dictionaries")
        else:
            # Process single sample
            if isinstance(features, dict):
                # Convert dictionary to numpy array
                features_array = np.array([list(features.values())], dtype=np.float32)
            else:
                raise ValueError("Single prediction requires a feature dictionary")
        
        # Make prediction in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        output = await loop.run_in_executor(
            None,
            lambda: model.predict(features_array)
        )
        
        # Format result
        if batch:
            # Return list of predictions
            return [{"prediction": float(pred[0])} for pred in output]
        else:
            # Return single prediction
            return {"prediction": float(output[0][0])}
    
    async def _predict_sklearn(
        self,
        model: Any,
        features: Union[Dict, List[Dict]],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a scikit-learn model.
        
        Args:
            model: scikit-learn model
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Convert features to numpy array
        if batch:
            # Process as batch
            if isinstance(features, list):
                # Convert list of dictionaries to numpy array
                features_array = np.array([list(f.values()) for f in features], dtype=np.float32)
            else:
                raise ValueError("Batch prediction requires a list of feature dictionaries")
        else:
            # Process single sample
            if isinstance(features, dict):
                # Convert dictionary to numpy array
                features_array = np.array([list(features.values())], dtype=np.float32)
            else:
                raise ValueError("Single prediction requires a feature dictionary")
        
        # Make prediction in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        
        # Check if model has predict_proba method
        if hasattr(model, 'predict_proba'):
            output = await loop.run_in_executor(
                None,
                lambda: model.predict_proba(features_array)
            )
            
            # Format result
            if batch:
                # Return list of predictions with probabilities
                return [{"prediction": int(np.argmax(prob)), "probabilities": prob.tolist()} for prob in output]
            else:
                # Return single prediction with probabilities
                return {"prediction": int(np.argmax(output[0])), "probabilities": output[0].tolist()}
        else:
            # Use regular predict method
            output = await loop.run_in_executor(
                None,
                lambda: model.predict(features_array)
            )
            
            # Format result
            if batch:
                # Return list of predictions
                return [{"prediction": float(pred)} for pred in output]
            else:
                # Return single prediction
                return {"prediction": float(output[0])}
    
    async def _predict_xgboost(
        self,
        model: Any,
        features: Union[Dict, List[Dict]],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with an XGBoost model.
        
        Args:
            model: XGBoost model
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Import XGBoost here to avoid dependency issues
        import xgboost as xgb
        
        # Convert features to DMatrix
        if batch:
            # Process as batch
            if isinstance(features, list):
                # Convert list of dictionaries to numpy array
                features_array = np.array([list(f.values()) for f in features], dtype=np.float32)
            else:
                raise ValueError("Batch prediction requires a list of feature dictionaries")
        else:
            # Process single sample
            if isinstance(features, dict):
                # Convert dictionary to numpy array
                features_array = np.array([list(features.values())], dtype=np.float32)
            else:
                raise ValueError("Single prediction requires a feature dictionary")
        
        # Create DMatrix
        dmatrix = xgb.DMatrix(features_array)
        
        # Make prediction in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        output = await loop.run_in_executor(
            None,
            lambda: model.predict(dmatrix)
        )
        
        # Format result
        if batch:
            # Return list of predictions
            return [{"prediction": float(pred)} for pred in output]
        else:
            # Return single prediction
            return {"prediction": float(output[0])}
    
    async def _predict_lightgbm(
        self,
        model: Any,
        features: Union[Dict, List[Dict]],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a LightGBM model.
        
        Args:
            model: LightGBM model
            features: Features for prediction
            batch: Whether to process as a batch
            
        Returns:
            Prediction result
        """
        # Convert features to numpy array
        if batch:
            # Process as batch
            if isinstance(features, list):
                # Convert list of dictionaries to numpy array
                features_array = np.array([list(f.values()) for f in features], dtype=np.float32)
            else:
                raise ValueError("Batch prediction requires a list of feature dictionaries")
        else:
            # Process single sample
            if isinstance(features, dict):
                # Convert dictionary to numpy array
                features_array = np.array([list(features.values())], dtype=np.float32)
            else:
                raise ValueError("Single prediction requires a feature dictionary")
        
        # Make prediction in a separate thread to avoid blocking
        loop = asyncio.get_event_loop()
        output = await loop.run_in_executor(
            None,
            lambda: model.predict(features_array)
        )
        
        # Format result
        if batch:
            # Return list of predictions
            return [{"prediction": float(pred)} for pred in output]
        else:
            # Return single prediction
            return {"prediction": float(output[0])}
