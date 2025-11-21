#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Model Manager for Institutional-Grade Crypto Trading Bot

This module manages the loading, selection, and prediction of multiple ML models.
"""

import os
import time
import json
import pickle
import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Union, Optional, Tuple, Any

# Try to import torch, but provide fallback if not available
try:
    import torch
    from torch.cuda import is_available as cuda_available
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    cuda_available = lambda: False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelManager:
    """
    Model Manager for loading, selecting, and using multiple ML models.
    """

    def __init__(self, config_path: str = "config.json", use_gpu: bool = True):
        """
        Initialize the model manager.

        Args:
            config_path: Path to configuration file
            use_gpu: Whether to use GPU acceleration if available
        """
        self.config_path = config_path

        # Check if PyTorch is available
        if HAS_TORCH:
            self.use_gpu = use_gpu and cuda_available()
            self.device = torch.device("cuda" if self.use_gpu else "cpu")
        else:
            self.use_gpu = False
            self.device = "cpu"

        # Load configuration
        self.config = self._load_config()

        # Initialize model containers
        self.models = {}
        self.model_metrics = {}
        self.model_weights = {}
        self.active_models = []

        # Track performance
        self.prediction_count = 0
        self.prediction_time = 0
        self.accuracy_metrics = {}

        # Store recent predictions for performance tracking
        self.recent_predictions = {}

        # Track model performance history
        self.performance_history = {}

        # Load models
        self._load_models()

        logger.info(f"Model Manager initialized with {len(self.models)} models")
        logger.info(f"Using device: {self.device}")

    def _load_config(self) -> Dict:
        """
        Load configuration from file.

        Returns:
            Dict: Configuration dictionary
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                logger.info(f"Configuration loaded from {self.config_path}")
                return config
            else:
                logger.warning(f"Configuration file {self.config_path} not found. Using defaults.")
                return {
                    "models": {
                        "lstm": {
                            "enabled": True,
                            "path": "models/lstm_btc_usd.h5",
                            "type": "keras",
                            "weight": 0.3
                        },
                        "transformer": {
                            "enabled": True,
                            "path": "models/transformer_crypto.safetensors",
                            "type": "pytorch",
                            "weight": 0.3
                        },
                        "autoencoder": {
                            "enabled": True,
                            "path": "models/lstm_autoencoder.h5",
                            "type": "keras",
                            "weight": 0.1
                        },
                        "random_forest": {
                            "enabled": True,
                            "path": "models/rf_model.pkl",
                            "type": "sklearn",
                            "weight": 0.15
                        },
                        "xgboost": {
                            "enabled": True,
                            "path": "models/final_xgboost_model.pkl",
                            "type": "sklearn",
                            "weight": 0.15
                        }
                    },
                    "model_selection": {
                        "method": "ensemble",  # Options: single, ensemble, adaptive
                        "update_interval": 3600,  # Update model weights every hour
                        "performance_window": 24  # Hours to consider for performance
                    },
                    "prediction": {
                        "threshold": 0.6,  # Confidence threshold for trading signals
                        "horizon": 12,  # Prediction horizon in candles
                        "min_models": 2  # Minimum number of models for ensemble
                    }
                }
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return {}

    def _load_models(self):
        """Load all enabled models from configuration."""
        if "models" not in self.config:
            logger.error("No models defined in configuration")
            return

        for model_name, model_config in self.config["models"].items():
            if model_config.get("enabled", True):
                try:
                    self._load_model(model_name, model_config)
                except Exception as e:
                    logger.error(f"Error loading model {model_name}: {e}")

    def _load_model(self, model_name: str, model_config: Dict):
        """
        Load a specific model.

        Args:
            model_name: Name of the model
            model_config: Model configuration
        """
        model_path = model_config.get("path")
        model_type = model_config.get("type", "sklearn")
        model_weight = model_config.get("weight", 0.2)

        if not os.path.exists(model_path):
            logger.warning(f"Model file {model_path} not found. Skipping.")
            return

        try:
            # Load model based on type
            if model_type == "sklearn":
                with open(model_path, 'rb') as f:
                    model = pickle.load(f)
                logger.info(f"Loaded sklearn model: {model_name}")

            elif model_type == "keras":
                # Import here to avoid dependency if not used
                from tensorflow import keras
                model = keras.models.load_model(model_path)
                logger.info(f"Loaded Keras model: {model_name}")

            elif model_type == "pytorch":
                # Check if PyTorch is available
                if not HAS_TORCH:
                    logger.error(f"PyTorch is not available. Cannot load model {model_name}")
                    return

                # Check if it's a Python file that needs to be imported
                if model_path.endswith(".py"):
                    try:
                        # Import the module dynamically
                        import importlib.util
                        import sys

                        # Get the module name from the path
                        module_name = os.path.basename(model_path).replace(".py", "")
                        module_path = os.path.abspath(model_path)

                        # Load the module
                        spec = importlib.util.spec_from_file_location(module_name, module_path)
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[module_name] = module
                        spec.loader.exec_module(module)

                        # Get the class and instantiate it
                        class_name = model_config.get("class_name", "TimeSeriesTransformer")
                        model_class = getattr(module, class_name)
                        model_params = model_config.get("params", {})

                        # Set input_dim to 9 to match our feature set
                        if "input_dim" not in model_params:
                            model_params["input_dim"] = 9

                        model = model_class(**model_params)

                        logger.info(f"Instantiated {class_name} from {module_name}")
                    except Exception as e:
                        logger.error(f"Error instantiating model from {model_path}: {e}")
                        return
                else:
                    # Try to load a saved model
                    try:
                        # First try to directly import the model class
                        if "transformer" in model_name.lower():
                            from models.transformer_model import TimeSeriesTransformer
                            model_class = TimeSeriesTransformer
                        elif "lstm" in model_name.lower():
                            from models.lstm_model import LSTMModel
                            model_class = LSTMModel
                        else:
                            from models.base_model import BaseModel
                            model_class = BaseModel

                        # Create model instance with input_dim=9
                        model = model_class(input_dim=9)

                        # Try to load the model weights
                        try:
                            # Try to load using torch.load with weights_only=False
                            # This is safe because we're loading our own models
                            model_data = torch.load(model_path, map_location=self.device, weights_only=False)

                            # Check if it's a state dict or full model
                            if isinstance(model_data, dict) and 'state_dict' in model_data:
                                model.load_state_dict(model_data['state_dict'])
                            elif isinstance(model_data, dict):
                                model.load_state_dict(model_data)
                            elif hasattr(model_data, 'state_dict'):
                                model.load_state_dict(model_data.state_dict())
                            else:
                                # Just use the loaded model
                                model = model_data

                            logger.info(f"Successfully loaded model weights from {model_path}")
                        except Exception as e:
                            logger.warning(f"Could not load model weights, using initialized model: {e}")
                    except Exception as e:
                        logger.error(f"Error loading PyTorch model: {e}")
                        return

                # Move to GPU if available
                if self.use_gpu and hasattr(model, "to"):
                    model = model.to(self.device)

                # Set to evaluation mode if it's a Module
                if isinstance(model, torch.nn.Module):
                    model.eval()

                logger.info(f"Loaded PyTorch model: {model_name}")

            else:
                logger.warning(f"Unknown model type: {model_type}")
                return

            # Store model and metadata
            self.models[model_name] = {
                "model": model,
                "type": model_type,
                "config": model_config
            }

            self.model_weights[model_name] = model_weight
            self.model_metrics[model_name] = {
                "accuracy": 0.0,
                "predictions": 0,
                "correct": 0,
                "last_updated": time.time()
            }

            # Add to active models
            self.active_models.append(model_name)

        except Exception as e:
            logger.error(f"Error loading model {model_name}: {e}")

    def select_models(self, market_data: pd.DataFrame) -> List[str]:
        """
        Select appropriate models based on market conditions.

        Args:
            market_data: Market data DataFrame

        Returns:
            List[str]: List of selected model names
        """
        selection_method = self.config.get("model_selection", {}).get("method", "ensemble")

        if selection_method == "single":
            # Select the best performing model
            if self.model_metrics:
                best_model = max(self.model_metrics.items(),
                                key=lambda x: x[1].get("accuracy", 0))
                return [best_model[0]]
            else:
                # If no metrics, use the first active model
                return [self.active_models[0]] if self.active_models else []

        elif selection_method == "adaptive":
            # Select models based on market conditions
            # This is a simplified version - in production, this would be more sophisticated
            volatility = market_data['Close'].pct_change().std() * np.sqrt(252)

            if volatility > 0.5:  # High volatility
                # Prefer ensemble of tree-based models and LSTM
                return [m for m in self.active_models if
                        'random_forest' in m or 'xgboost' in m or 'lstm' in m]
            elif volatility < 0.2:  # Low volatility
                # Prefer transformer and autoencoder
                return [m for m in self.active_models if
                        'transformer' in m or 'autoencoder' in m]
            else:
                # Use all models
                return self.active_models

        else:  # Default to ensemble
            return self.active_models

    def predict(self, features: Dict[str, np.ndarray],
                model_names: Optional[List[str]] = None) -> Dict:
        """
        Make predictions using selected models.

        Args:
            features: Dictionary of feature arrays for different model types
            model_names: List of model names to use (if None, use active models)

        Returns:
            Dict: Prediction results
        """
        start_time = time.time()

        if model_names is None:
            model_names = self.active_models

        # Check if we have the minimum number of models required
        min_models = self.config.get("prediction", {}).get("min_models", 2)
        if len(model_names) < min_models:
            logger.warning(f"Not enough models selected for prediction. Need at least {min_models}, got {len(model_names)}")
            # If we have at least one model, use it anyway
            if not model_names:
                logger.warning("No models selected for prediction")
                return {"signal": 0, "confidence": 0, "models_used": 0}

        predictions = {}
        confidences = {}
        raw_outputs = {}

        for model_name in model_names:
            if model_name not in self.models:
                logger.warning(f"Model {model_name} not found")
                continue

            model_info = self.models[model_name]
            model = model_info["model"]
            model_type = model_info["type"]

            try:
                # Get appropriate features for this model
                if model_type == "sklearn":
                    X = features.get("sklearn")
                    if X is None:
                        logger.warning(f"No sklearn features provided for {model_name}")
                        continue

                    # Make prediction
                    if hasattr(model, "predict_proba"):
                        proba = model.predict_proba(X)
                        pred = 1 if proba[0][1] > 0.5 else 0
                        conf = proba[0][1] if pred == 1 else 1 - proba[0][1]
                        raw_output = proba[0].tolist() if proba.ndim > 1 else [1-proba[0], proba[0]]
                    else:
                        pred_raw = model.predict(X)
                        pred = 1 if pred_raw[0] > 0.5 else 0
                        conf = 0.8  # Default confidence if not available
                        raw_output = [1-pred_raw[0], pred_raw[0]] if isinstance(pred_raw[0], (float, np.float32, np.float64)) else [0, 1] if pred == 1 else [1, 0]

                elif model_type == "keras":
                    X = features.get("keras")
                    if X is None:
                        logger.warning(f"No keras features provided for {model_name}")
                        continue

                    # Make prediction
                    pred_raw = model.predict(X)
                    if pred_raw.ndim > 1 and pred_raw.shape[1] > 1:
                        # Multi-class output
                        pred_idx = np.argmax(pred_raw, axis=1)[0]
                        pred = 1 if pred_idx == 1 else 0
                        conf = pred_raw[0, pred_idx]
                        raw_output = pred_raw[0].tolist()
                    else:
                        # Binary output
                        pred = 1 if pred_raw[0][0] > 0.5 else 0
                        conf = float(pred_raw[0][0]) if pred == 1 else 1 - float(pred_raw[0][0])
                        raw_output = [1-float(pred_raw[0][0]), float(pred_raw[0][0])]

                elif model_type == "pytorch":
                    # Check if PyTorch is available
                    if not HAS_TORCH:
                        logger.warning(f"PyTorch is not available. Cannot use model {model_name}")
                        continue

                    X = features.get("pytorch")
                    if X is None:
                        logger.warning(f"No pytorch features provided for {model_name}")
                        continue

                    try:
                        # Check if we have data
                        if X.size == 0 or X.shape[0] == 0:
                            logger.warning(f"Empty input data for model {model_name}")
                            continue

                        # Log the shape for debugging
                        logger.debug(f"Input shape for {model_name}: {X.shape}")

                        # Convert to tensor and move to device
                        X_tensor = torch.tensor(X, dtype=torch.float32)
                        if self.use_gpu:
                            X_tensor = X_tensor.to(self.device)

                        # Make prediction
                        with torch.no_grad():
                            # Handle different model input requirements
                            if hasattr(model, 'forward') and callable(getattr(model, 'forward')):
                                # For TimeSeriesTransformer, we need to ensure the input has the right shape
                                if 'transformer' in model_name.lower():
                                    # Reshape if needed - TimeSeriesTransformer expects [batch_size, seq_len, features]
                                    if len(X_tensor.shape) == 3:
                                        # Already in the right shape
                                        pass
                                    elif len(X_tensor.shape) == 2:
                                        # Add sequence dimension
                                        X_tensor = X_tensor.unsqueeze(1)

                                    # Log the tensor shape for debugging
                                    logger.debug(f"Tensor shape for {model_name}: {X_tensor.shape}")

                                    # Make prediction
                                    pred_raw = model(X_tensor)
                                else:
                                    # For other models
                                    pred_raw = model(X_tensor)
                            else:
                                # For models without a forward method
                                pred_raw = model(X_tensor)

                            # Convert to numpy
                            pred_raw = pred_raw.cpu().numpy()

                        # Process prediction
                        if pred_raw.size > 0:
                            # Get the first prediction
                            if len(pred_raw.shape) > 1 and pred_raw.shape[1] > 1:
                                first_pred = pred_raw[0][0]
                                raw_output = pred_raw[0].tolist()
                            else:
                                first_pred = pred_raw[0]
                                raw_output = [1-float(first_pred), float(first_pred)]

                            pred = 1 if first_pred > 0.5 else 0
                            conf = float(first_pred) if pred == 1 else 1 - float(first_pred)
                        else:
                            logger.warning(f"Empty prediction from model {model_name}")
                            continue
                    except Exception as e:
                        logger.error(f"Error making prediction with PyTorch model {model_name}: {e}")
                        continue

                else:
                    logger.warning(f"Unknown model type: {model_type}")
                    continue

                # Store prediction and confidence
                predictions[model_name] = pred
                confidences[model_name] = conf
                raw_outputs[model_name] = raw_output

                # Log prediction
                logger.debug(f"Model {model_name} prediction: {pred} with confidence {conf:.4f}")

            except Exception as e:
                logger.error(f"Error making prediction with {model_name}: {e}")
                continue

        # Calculate ensemble prediction
        if not predictions:
            logger.warning("No valid predictions made")
            return {"signal": 0, "confidence": 0, "models_used": 0}

        # Get ensemble method
        ensemble_method = self.config.get("model_selection", {}).get("method", "ensemble")

        # Calculate ensemble prediction based on method
        if ensemble_method == "voting":
            # Simple majority voting
            votes = sum(predictions.values())
            ensemble_signal = 1 if votes > len(predictions) / 2 else 0
            ensemble_confidence = votes / len(predictions) if ensemble_signal == 1 else 1 - (votes / len(predictions))
            ensemble_pred_raw = votes / len(predictions)
        else:
            # Weighted ensemble (default)
            weighted_preds = []
            for model_name, pred in predictions.items():
                weight = self.model_weights.get(model_name, 0.2)
                conf = confidences.get(model_name, 0.5)
                weighted_preds.append(pred * weight * conf)

            total_weight = sum(self.model_weights.get(m, 0.2) * confidences.get(m, 0.5)
                              for m in predictions.keys())

            if total_weight > 0:
                ensemble_pred_raw = sum(weighted_preds) / total_weight
            else:
                ensemble_pred_raw = 0.5

            # Convert to binary signal with threshold
            threshold = self.config.get("prediction", {}).get("threshold", 0.6)
            ensemble_signal = 1 if ensemble_pred_raw > threshold else 0

            # Calculate overall confidence
            if ensemble_signal == 1:
                ensemble_confidence = ensemble_pred_raw
            else:
                ensemble_confidence = 1 - ensemble_pred_raw

        # Update metrics
        self.prediction_count += 1
        self.prediction_time += time.time() - start_time

        # Store prediction for later performance tracking
        import uuid
        prediction_id = str(uuid.uuid4())
        self.recent_predictions[prediction_id] = {
            "timestamp": time.time(),
            "signal": ensemble_signal,
            "confidence": ensemble_confidence,
            "model_predictions": predictions,
            "model_confidences": confidences
        }

        # Clean up old predictions
        current_time = time.time()
        self.recent_predictions = {k: v for k, v in self.recent_predictions.items()
                                  if current_time - v["timestamp"] < 3600}  # Keep last hour

        return {
            "prediction_id": prediction_id,
            "signal": ensemble_signal,
            "confidence": float(ensemble_confidence),
            "raw_score": float(ensemble_pred_raw),
            "threshold": self.config.get("prediction", {}).get("threshold", 0.6),
            "models_used": len(predictions),
            "model_predictions": predictions,
            "model_confidences": confidences,
            "model_raw_outputs": raw_outputs,
            "prediction_time_ms": (time.time() - start_time) * 1000
        }

    def update_model_performance(self, model_name: str, correct: bool, prediction_id: Optional[str] = None):
        """
        Update performance metrics for a model.

        Args:
            model_name: Name of the model
            correct: Whether the prediction was correct
            prediction_id: Optional ID of the prediction to update
        """
        if model_name not in self.model_metrics:
            return

        metrics = self.model_metrics[model_name]
        metrics["predictions"] += 1
        if correct:
            metrics["correct"] += 1

        # Update accuracy
        if metrics["predictions"] > 0:
            metrics["accuracy"] = metrics["correct"] / metrics["predictions"]

        metrics["last_updated"] = time.time()

        # Update performance history
        if model_name not in self.performance_history:
            self.performance_history[model_name] = []

        # Add to performance history
        self.performance_history[model_name].append({
            "timestamp": time.time(),
            "correct": correct,
            "accuracy": metrics["accuracy"],
            "prediction_id": prediction_id
        })

        # Limit history size
        max_history = 1000
        if len(self.performance_history[model_name]) > max_history:
            self.performance_history[model_name] = self.performance_history[model_name][-max_history:]

        # If prediction_id is provided, update the recent prediction
        if prediction_id and prediction_id in self.recent_predictions:
            prediction = self.recent_predictions[prediction_id]
            if "model_results" not in prediction:
                prediction["model_results"] = {}

            prediction["model_results"][model_name] = {
                "correct": correct,
                "accuracy": metrics["accuracy"]
            }

    def update_model_weights(self, window_hours: Optional[int] = None):
        """
        Update model weights based on performance.

        Args:
            window_hours: Optional time window in hours to consider for performance metrics
        """
        # Skip if no metrics available
        if not self.model_metrics:
            return

        # Get window hours from config if not provided
        if window_hours is None:
            window_hours = self.config.get("model_selection", {}).get("performance_window", 24)

        # Calculate new weights based on recent accuracy if we have performance history
        if self.performance_history and window_hours > 0:
            # Calculate time threshold
            current_time = time.time()
            time_threshold = current_time - (window_hours * 3600)

            # Calculate recent accuracy for each model
            recent_accuracies = {}
            for model_name, history in self.performance_history.items():
                # Filter recent history
                recent_history = [entry for entry in history if entry["timestamp"] >= time_threshold]

                if recent_history:
                    # Calculate accuracy from recent history
                    correct_count = sum(1 for entry in recent_history if entry["correct"])
                    total_count = len(recent_history)
                    recent_accuracies[model_name] = correct_count / total_count if total_count > 0 else 0
                else:
                    # Use overall accuracy if no recent history
                    recent_accuracies[model_name] = self.model_metrics[model_name].get("accuracy", 0)

            # Calculate total accuracy
            total_accuracy = sum(recent_accuracies.values())

            if total_accuracy > 0:
                for model_name, accuracy in recent_accuracies.items():
                    # Ensure minimum weight of 0.05
                    new_weight = max(0.05, accuracy / total_accuracy)
                    self.model_weights[model_name] = new_weight

                # Normalize weights to sum to 1
                weight_sum = sum(self.model_weights.values())
                if weight_sum > 0:
                    for model_name in self.model_weights:
                        self.model_weights[model_name] /= weight_sum

                logger.info(f"Updated model weights based on {window_hours}h performance: {self.model_weights}")
                return

        # Fall back to overall accuracy if no history or window_hours is 0
        total_accuracy = sum(m.get("accuracy", 0) for m in self.model_metrics.values())

        if total_accuracy > 0:
            for model_name, metrics in self.model_metrics.items():
                accuracy = metrics.get("accuracy", 0)
                # Ensure minimum weight of 0.05
                new_weight = max(0.05, accuracy / total_accuracy)
                self.model_weights[model_name] = new_weight

            # Normalize weights to sum to 1
            weight_sum = sum(self.model_weights.values())
            if weight_sum > 0:
                for model_name in self.model_weights:
                    self.model_weights[model_name] /= weight_sum

        logger.info(f"Updated model weights based on overall accuracy: {self.model_weights}")

    def get_metrics(self, include_history: bool = False, window_hours: Optional[int] = None) -> Dict:
        """
        Get performance metrics.

        Args:
            include_history: Whether to include performance history
            window_hours: Optional time window in hours for recent metrics

        Returns:
            Dict: Performance metrics
        """
        avg_prediction_time = 0
        if self.prediction_count > 0:
            avg_prediction_time = self.prediction_time / self.prediction_count

        # Calculate recent metrics if window_hours is provided
        recent_metrics = {}
        if window_hours is not None and self.performance_history:
            # Calculate time threshold
            current_time = time.time()
            time_threshold = current_time - (window_hours * 3600)

            # Calculate recent metrics for each model
            for model_name, history in self.performance_history.items():
                # Filter recent history
                recent_history = [entry for entry in history if entry["timestamp"] >= time_threshold]

                if recent_history:
                    # Calculate metrics from recent history
                    correct_count = sum(1 for entry in recent_history if entry["correct"])
                    total_count = len(recent_history)
                    accuracy = correct_count / total_count if total_count > 0 else 0

                    recent_metrics[model_name] = {
                        "predictions": total_count,
                        "correct": correct_count,
                        "accuracy": accuracy,
                        "window_hours": window_hours
                    }

        metrics = {
            "models_loaded": len(self.models),
            "active_models": len(self.active_models),
            "prediction_count": self.prediction_count,
            "avg_prediction_time": avg_prediction_time,
            "model_weights": self.model_weights,
            "model_metrics": self.model_metrics,
            "device": str(self.device),
            "gpu_enabled": self.use_gpu
        }

        # Add recent metrics if calculated
        if recent_metrics:
            metrics["recent_metrics"] = recent_metrics

        # Add performance history if requested
        if include_history and self.performance_history:
            # Only include the last 100 entries for each model to keep the response size reasonable
            history_summary = {}
            for model_name, history in self.performance_history.items():
                history_summary[model_name] = history[-100:]

            metrics["performance_history"] = history_summary

        return metrics
