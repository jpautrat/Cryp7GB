"""
Model Validation for Institutional Crypto Trading System

This module implements validation for machine learning models to ensure they are
real, trained models and not dummy or random models.
"""

import logging
import os
import time
import json
import numpy as np
import torch
import pickle
from typing import Dict, List, Optional, Union, Any, Tuple
import hashlib

logger = logging.getLogger(__name__)

class ModelValidator:
    """
    Model validator for ensuring models are real and not dummy/random.
    """

    def __init__(
        self,
        validation_threshold: float = 0.6,
        random_seed: int = 42,
        sample_size: int = 100,
        enforce_real_models: bool = True,
        min_file_size_kb: int = 50,  # Increased from 10KB to 50KB
        min_param_count: int = 5000  # Increased from 1000 to 5000
    ):
        """
        Initialize the model validator for institutional-grade validation.

        Args:
            validation_threshold: Threshold for validation score
            random_seed: Random seed for reproducibility
            sample_size: Number of samples to use for validation
            enforce_real_models: Whether to enforce strict validation for real models
            min_file_size_kb: Minimum file size in KB for model files
            min_param_count: Minimum parameter count for neural network models
        """
        # For institutional-grade systems, we always enforce real models
        self.validation_threshold = validation_threshold
        self.random_seed = random_seed
        self.sample_size = sample_size
        self.enforce_real_models = True  # Always enforce real models for institutional-grade systems
        self.min_file_size_kb = min_file_size_kb
        self.min_param_count = min_param_count

        # Set random seed for reproducibility
        np.random.seed(random_seed)
        torch.manual_seed(random_seed)

        logger.info("Institutional-grade model validator initialized")
        logger.info(f"Minimum model file size: {self.min_file_size_kb}KB")
        logger.info(f"Minimum parameter count: {self.min_param_count}")
        logger.info(f"Validation threshold: {self.validation_threshold}")
        logger.info("STRICT VALIDATION ENABLED: Only real, trained models will be accepted")

    async def validate_model(
        self,
        model: Any,
        model_type: str,
        model_info: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a model to ensure it's a real, trained model.

        Args:
            model: Model to validate
            model_type: Type of model (pytorch, sklearn, etc.)
            model_info: Model information

        Returns:
            Tuple[bool, Dict[str, Any]]: (is_valid, validation_results)
        """
        logger.info(f"Validating model: {model_info.get('name', 'unknown')}")

        # Start validation
        start_time = time.time()

        # Check if model is None
        if model is None:
            logger.error("Model is None")
            return False, {"error": "Model is None"}

        # Validate based on model type
        if model_type.lower() == "pytorch":
            is_valid, results = await self._validate_pytorch_model(model, model_info)
        elif model_type.lower() in ["sklearn", "xgboost", "lightgbm"]:
            is_valid, results = await self._validate_sklearn_model(model, model_info)
        else:
            logger.warning(f"Unknown model type: {model_type}")
            is_valid, results = False, {"error": f"Unknown model type: {model_type}"}

        # Add validation time
        results["validation_time"] = time.time() - start_time

        if is_valid:
            logger.info(f"Model validation successful: {model_info.get('name', 'unknown')}")
        else:
            logger.error(f"Model validation failed: {model_info.get('name', 'unknown')}")

        return is_valid, results

    async def _validate_pytorch_model(
        self,
        model: torch.nn.Module,
        model_info: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a PyTorch model.

        Args:
            model: PyTorch model
            model_info: Model information

        Returns:
            Tuple[bool, Dict[str, Any]]: (is_valid, validation_results)
        """
        try:
            # Check if model is a PyTorch Module
            if not isinstance(model, torch.nn.Module):
                return False, {"error": "Model is not a PyTorch Module"}

            # Check if model has parameters
            param_count = sum(p.numel() for p in model.parameters())
            if param_count == 0:
                return False, {"error": "Model has no parameters"}

            # Check if model has enough parameters to be a real model
            if self.enforce_real_models and param_count < self.min_param_count:
                return False, {
                    "error": f"Model has too few parameters to be a real model: {param_count} (minimum: {self.min_param_count})",
                    "param_count": param_count
                }

            # Check for non-random weights
            is_random, randomness_score = await self._check_pytorch_weights_randomness(model)
            if is_random:
                return False, {
                    "error": "Model weights appear to be random",
                    "randomness_score": randomness_score
                }

            # Generate random input
            input_size = self._get_input_size_from_info(model_info)
            if not input_size:
                return False, {"error": "Could not determine input size"}

            # Create random input tensor
            if isinstance(input_size, int):
                # Single dimension input
                x = torch.rand(self.sample_size, input_size)
            elif isinstance(input_size, tuple) and len(input_size) == 2:
                # Sequence input (seq_len, features)
                seq_len, features = input_size
                x = torch.rand(self.sample_size, seq_len, features)
            else:
                return False, {"error": f"Unsupported input size: {input_size}"}

            # Set model to evaluation mode
            model.eval()

            # Forward pass
            with torch.no_grad():
                try:
                    output = model(x)

                    # Check output shape
                    if output is None or output.nelement() == 0:
                        return False, {"error": "Model output is empty"}

                    # Check for NaN or Inf values
                    if torch.isnan(output).any() or torch.isinf(output).any():
                        return False, {"error": "Model output contains NaN or Inf values"}

                    # Check for constant output
                    if torch.allclose(output, output[0].expand_as(output), rtol=1e-5, atol=1e-5):
                        return False, {"error": "Model output is constant"}

                    # Check for uniform distribution (random output)
                    output_np = output.cpu().numpy()
                    is_uniform = self._check_uniform_distribution(output_np)
                    if is_uniform:
                        return False, {"error": "Model output appears to be uniformly distributed (random)"}

                    # Calculate output statistics
                    output_mean = float(output.mean().item())
                    output_std = float(output.std().item())
                    output_min = float(output.min().item())
                    output_max = float(output.max().item())

                    # Validation successful
                    return True, {
                        "param_count": param_count,
                        "randomness_score": randomness_score,
                        "output_shape": list(output.shape),
                        "output_mean": output_mean,
                        "output_std": output_std,
                        "output_min": output_min,
                        "output_max": output_max
                    }

                except Exception as e:
                    return False, {"error": f"Error during forward pass: {str(e)}"}

        except Exception as e:
            logger.error(f"Error validating PyTorch model: {e}")
            return False, {"error": f"Error validating PyTorch model: {str(e)}"}

    async def _validate_sklearn_model(
        self,
        model: Any,
        model_info: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a scikit-learn model.

        Args:
            model: scikit-learn model
            model_info: Model information

        Returns:
            Tuple[bool, Dict[str, Any]]: (is_valid, validation_results)
        """
        try:
            # Check if model has predict method
            if not hasattr(model, "predict"):
                return False, {"error": "Model does not have predict method"}

            # Check if model has feature_importances_ attribute (for tree-based models)
            has_feature_importances = hasattr(model, "feature_importances_")

            # Check for non-random weights if it's a tree-based model
            is_random = False
            randomness_score = 0.0

            if has_feature_importances:
                is_random, randomness_score = self._check_sklearn_weights_randomness(model)
                if is_random:
                    return False, {
                        "error": "Model weights appear to be random",
                        "randomness_score": randomness_score
                    }

            # Generate random input
            input_size = self._get_input_size_from_info(model_info)
            if not input_size:
                return False, {"error": "Could not determine input size"}

            # Create random input array
            if isinstance(input_size, int):
                x = np.random.rand(self.sample_size, input_size)
            else:
                return False, {"error": f"Unsupported input size: {input_size}"}

            # Make prediction
            try:
                output = model.predict(x)

                # Check output shape
                if output is None or output.size == 0:
                    return False, {"error": "Model output is empty"}

                # Check for NaN or Inf values
                if np.isnan(output).any() or np.isinf(output).any():
                    return False, {"error": "Model output contains NaN or Inf values"}

                # Check for constant output
                if np.allclose(output, output[0] * np.ones_like(output), rtol=1e-5, atol=1e-5):
                    return False, {"error": "Model output is constant"}

                # Check for uniform distribution (random output)
                is_uniform = self._check_uniform_distribution(output)
                if is_uniform:
                    return False, {"error": "Model output appears to be uniformly distributed (random)"}

                # Calculate output statistics
                output_mean = float(np.mean(output))
                output_std = float(np.std(output))
                output_min = float(np.min(output))
                output_max = float(np.max(output))

                # Validation successful
                result = {
                    "has_feature_importances": has_feature_importances,
                    "output_shape": list(output.shape),
                    "output_mean": output_mean,
                    "output_std": output_std,
                    "output_min": output_min,
                    "output_max": output_max
                }

                if has_feature_importances:
                    result["randomness_score"] = randomness_score

                return True, result

            except Exception as e:
                return False, {"error": f"Error during prediction: {str(e)}"}

        except Exception as e:
            logger.error(f"Error validating scikit-learn model: {e}")
            return False, {"error": f"Error validating scikit-learn model: {str(e)}"}

    async def _check_pytorch_weights_randomness(
        self,
        model: torch.nn.Module
    ) -> Tuple[bool, float]:
        """
        Check if PyTorch model weights appear to be random.

        Args:
            model: PyTorch model

        Returns:
            Tuple[bool, float]: (is_random, randomness_score)
        """
        # Collect all weights
        weights = []
        for name, param in model.named_parameters():
            if 'weight' in name:
                weights.append(param.detach().cpu().numpy().flatten())

        if not weights:
            return True, 1.0

        # Concatenate all weights
        all_weights = np.concatenate(weights)

        # Check for randomness
        return self._check_weight_randomness(all_weights)

    def _check_sklearn_weights_randomness(
        self,
        model: Any
    ) -> Tuple[bool, float]:
        """
        Check if scikit-learn model weights appear to be random.

        Args:
            model: scikit-learn model

        Returns:
            Tuple[bool, float]: (is_random, randomness_score)
        """
        # Check feature importances for tree-based models
        if hasattr(model, "feature_importances_"):
            return self._check_weight_randomness(model.feature_importances_)

        # For other models, check coefficients if available
        if hasattr(model, "coef_"):
            return self._check_weight_randomness(model.coef_.flatten())

        # If no weights found, assume it's random
        return True, 1.0

    def _check_weight_randomness(
        self,
        weights: np.ndarray
    ) -> Tuple[bool, float]:
        """
        Check if weights appear to be random.

        Args:
            weights: Array of weights

        Returns:
            Tuple[bool, float]: (is_random, randomness_score)
        """
        # Check for uniform distribution
        is_uniform = self._check_uniform_distribution(weights)

        # Check for normal distribution with mean 0 and std 1
        is_normal = self._check_normal_distribution(weights)

        # Check for repeated patterns
        has_patterns = self._check_for_patterns(weights)

        # Calculate randomness score (higher means more random)
        randomness_score = (0.5 * float(is_uniform) + 0.3 * float(is_normal) + 0.2 * float(not has_patterns))

        # Consider weights random if score is above threshold
        is_random = randomness_score > self.validation_threshold

        return is_random, randomness_score

    def _check_uniform_distribution(
        self,
        values: np.ndarray
    ) -> bool:
        """
        Check if values follow a uniform distribution.

        Args:
            values: Array of values

        Returns:
            bool: True if values appear to be uniformly distributed
        """
        # Flatten array
        values = values.flatten()

        # Check if all values are the same
        if np.allclose(values, values[0] * np.ones_like(values), rtol=1e-5, atol=1e-5):
            return False

        # Check histogram uniformity
        hist, _ = np.histogram(values, bins=10, density=True)
        hist_mean = np.mean(hist)
        hist_std = np.std(hist)

        # If standard deviation is low relative to mean, distribution is uniform
        return hist_std / hist_mean < 0.5

    def _check_normal_distribution(
        self,
        values: np.ndarray
    ) -> bool:
        """
        Check if values follow a normal distribution with mean 0 and std 1.

        Args:
            values: Array of values

        Returns:
            bool: True if values appear to be normally distributed
        """
        # Flatten array
        values = values.flatten()

        # Calculate mean and std
        mean = np.mean(values)
        std = np.std(values)

        # Check if mean is close to 0 and std is close to 1
        return abs(mean) < 0.2 and abs(std - 1.0) < 0.5

    def _check_for_patterns(
        self,
        values: np.ndarray
    ) -> bool:
        """
        Check if values contain repeated patterns.

        Args:
            values: Array of values

        Returns:
            bool: True if values contain patterns
        """
        # Flatten array
        values = values.flatten()

        # Calculate autocorrelation
        n = len(values)
        if n < 10:
            return False

        # Use only a subset for performance
        max_lag = min(100, n // 2)

        # Calculate autocorrelation for different lags
        autocorr = np.zeros(max_lag)
        for lag in range(1, max_lag + 1):
            autocorr[lag - 1] = np.corrcoef(values[:-lag], values[lag:])[0, 1]

        # Check if any autocorrelation is significant
        return np.any(np.abs(autocorr) > 0.3)

    def _get_input_size_from_info(
        self,
        model_info: Dict[str, Any]
    ) -> Union[int, Tuple[int, int], None]:
        """
        Get input size from model info.

        Args:
            model_info: Model information

        Returns:
            Union[int, Tuple[int, int], None]: Input size
        """
        # Try to get input size from model info
        if "input_dim" in model_info:
            return model_info["input_dim"]

        if "input_size" in model_info:
            return model_info["input_size"]

        if "input_shape" in model_info:
            shape = model_info["input_shape"]
            if isinstance(shape, list) and len(shape) > 0:
                if len(shape) == 1:
                    return shape[0]
                elif len(shape) == 2:
                    return tuple(shape)

        # Check for sequence length and feature dimension
        seq_length = model_info.get("seq_length", model_info.get("sequence_length"))
        feature_dim = model_info.get("feature_dim", model_info.get("feature_dimension", model_info.get("input_dim")))

        if seq_length and feature_dim:
            return (seq_length, feature_dim)

        # Default to 10 features
        return 10

    async def validate_model_file(
        self,
        file_path: str,
        model_type: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a model file to ensure it's a real, trained model.

        Args:
            file_path: Path to model file
            model_type: Type of model (pytorch, sklearn, etc.)

        Returns:
            Tuple[bool, Dict[str, Any]]: (is_valid, validation_results)
        """
        try:
            logger.info(f"Validating model file: {file_path} (type: {model_type})")

            # Check if file exists
            if not os.path.exists(file_path):
                logger.error(f"Model file not found: {file_path}")
                return False, {"error": f"File not found: {file_path}"}

            # Check file size
            file_size = os.path.getsize(file_path)
            min_size_bytes = self.min_file_size_kb * 1024
            if file_size < min_size_bytes:
                logger.error(f"Model file too small: {file_size} bytes (minimum: {min_size_bytes} bytes)")
                return False, {
                    "error": f"File too small to be a real model: {file_size} bytes (minimum: {min_size_bytes} bytes)",
                    "file_size": file_size
                }

            # Calculate file hash
            file_hash = self._calculate_file_hash(file_path)
            logger.info(f"Model file hash: {file_hash}")

            # Check file extension
            _, ext = os.path.splitext(file_path)

            # Check file creation and modification times
            creation_time = os.path.getctime(file_path)
            modification_time = os.path.getmtime(file_path)

            # Check if file was created too recently (less than 1 minute ago)
            if time.time() - creation_time < 60:
                logger.warning(f"Model file was created very recently: {time.ctime(creation_time)}")

            # Validate based on model type
            if model_type.lower() == "pytorch":
                if ext.lower() not in [".pt", ".pth"]:
                    logger.error(f"Invalid file extension for PyTorch model: {ext}")
                    return False, {"error": f"Invalid file extension for PyTorch model: {ext}"}

                # Try to load model structure
                try:
                    logger.info("Loading PyTorch model for validation")
                    model_data = torch.load(file_path, map_location="cpu")

                    # Check if it's a state dict
                    is_state_dict = isinstance(model_data, dict) and all(isinstance(k, str) for k in model_data.keys())

                    # Check if it's a full model
                    is_full_model = isinstance(model_data, torch.nn.Module)

                    if not (is_state_dict or is_full_model):
                        logger.error("File is not a valid PyTorch model or state dict")
                        return False, {"error": "File is not a valid PyTorch model or state dict"}

                    # For state dict, check if it contains weights and biases
                    if is_state_dict:
                        # Check if state dict has weight and bias parameters
                        has_weights = any('weight' in k for k in model_data.keys())
                        has_biases = any('bias' in k for k in model_data.keys())

                        if not has_weights:
                            logger.error("PyTorch state dict does not contain weight parameters")
                            return False, {"error": "PyTorch state dict does not contain weight parameters"}

                        # Check for random weights
                        weight_tensors = [v for k, v in model_data.items() if 'weight' in k]
                        if weight_tensors:
                            # Concatenate all weight tensors
                            all_weights = torch.cat([w.flatten() for w in weight_tensors])

                            # Check for randomness
                            is_random, randomness_score = self._check_weight_randomness(all_weights.cpu().numpy())

                            if is_random:
                                logger.error(f"PyTorch model weights appear to be random (score: {randomness_score})")
                                return False, {
                                    "error": f"PyTorch model weights appear to be random (score: {randomness_score})",
                                    "randomness_score": randomness_score
                                }

                    # For full model, check architecture
                    if is_full_model:
                        # Check if model has parameters
                        param_count = sum(p.numel() for p in model_data.parameters())

                        if param_count < self.min_param_count:
                            logger.error(f"PyTorch model has too few parameters: {param_count} (minimum: {self.min_param_count})")
                            return False, {
                                "error": f"PyTorch model has too few parameters: {param_count} (minimum: {self.min_param_count})",
                                "param_count": param_count
                            }

                    logger.info(f"PyTorch model validation successful: {file_path}")
                    return True, {
                        "file_size": file_size,
                        "file_hash": file_hash,
                        "is_state_dict": is_state_dict,
                        "is_full_model": is_full_model,
                        "creation_time": creation_time,
                        "modification_time": modification_time
                    }

                except Exception as e:
                    logger.error(f"Error loading PyTorch model file: {e}")
                    return False, {"error": f"Error loading PyTorch model file: {str(e)}"}

            elif model_type.lower() in ["sklearn", "xgboost", "lightgbm"]:
                if ext.lower() not in [".pkl", ".joblib", ".model"]:
                    logger.error(f"Invalid file extension for ML model: {ext}")
                    return False, {"error": f"Invalid file extension for ML model: {ext}"}

                # Try to load model
                try:
                    logger.info(f"Loading {model_type} model for validation")
                    with open(file_path, "rb") as f:
                        model_data = pickle.load(f)

                    # Check if it has predict method
                    has_predict = hasattr(model_data, "predict")
                    if not has_predict:
                        logger.error("File is not a valid ML model (no predict method)")
                        return False, {"error": "File is not a valid ML model (no predict method)"}

                    # Check for feature importances (tree-based models)
                    has_feature_importances = hasattr(model_data, "feature_importances_")

                    # Check for coefficients (linear models)
                    has_coefficients = hasattr(model_data, "coef_")

                    # Check for random weights if it has feature importances or coefficients
                    if has_feature_importances:
                        # Check for randomness in feature importances
                        is_random, randomness_score = self._check_weight_randomness(model_data.feature_importances_)

                        if is_random:
                            logger.error(f"ML model feature importances appear to be random (score: {randomness_score})")
                            return False, {
                                "error": f"ML model feature importances appear to be random (score: {randomness_score})",
                                "randomness_score": randomness_score
                            }
                    elif has_coefficients:
                        # Check for randomness in coefficients
                        is_random, randomness_score = self._check_weight_randomness(model_data.coef_.flatten())

                        if is_random:
                            logger.error(f"ML model coefficients appear to be random (score: {randomness_score})")
                            return False, {
                                "error": f"ML model coefficients appear to be random (score: {randomness_score})",
                                "randomness_score": randomness_score
                            }

                    # Additional checks for specific model types
                    if model_type.lower() == "xgboost":
                        # Check if it's an XGBoost model
                        if not hasattr(model_data, "get_booster"):
                            logger.error("File is not a valid XGBoost model")
                            return False, {"error": "File is not a valid XGBoost model"}

                    elif model_type.lower() == "lightgbm":
                        # Check if it's a LightGBM model
                        if not hasattr(model_data, "booster_"):
                            logger.error("File is not a valid LightGBM model")
                            return False, {"error": "File is not a valid LightGBM model"}

                    logger.info(f"{model_type} model validation successful: {file_path}")
                    return True, {
                        "file_size": file_size,
                        "file_hash": file_hash,
                        "has_predict": has_predict,
                        "has_feature_importances": has_feature_importances,
                        "has_coefficients": has_coefficients,
                        "creation_time": creation_time,
                        "modification_time": modification_time
                    }

                except Exception as e:
                    logger.error(f"Error loading ML model file: {e}")
                    return False, {"error": f"Error loading ML model file: {str(e)}"}

            else:
                logger.error(f"Unsupported model type: {model_type}")
                return False, {"error": f"Unsupported model type: {model_type}"}

        except Exception as e:
            logger.error(f"Error validating model file: {e}")
            return False, {"error": f"Error validating model file: {str(e)}"}

    async def validate_model_with_real_data(
        self,
        model: Any,
        model_type: str,
        real_data: np.ndarray,
        expected_range: Optional[Tuple[float, float]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate a model with real market data.

        Args:
            model: Model to validate
            model_type: Type of model (pytorch, sklearn, etc.)
            real_data: Real market data for validation
            expected_range: Expected range of predictions (min, max)

        Returns:
            Tuple[bool, Dict[str, Any]]: (is_valid, validation_results)
        """
        try:
            # Prepare input data
            if model_type.lower() == "pytorch":
                # Convert to tensor
                if len(real_data.shape) == 2:
                    # Add batch dimension
                    input_data = torch.tensor(real_data).unsqueeze(0).float()
                else:
                    input_data = torch.tensor(real_data).float()

                # Set model to evaluation mode
                model.eval()

                # Make prediction
                with torch.no_grad():
                    output = model(input_data)

                    # Convert to numpy
                    prediction = output.cpu().numpy()

            elif model_type.lower() in ["sklearn", "xgboost", "lightgbm"]:
                # Make prediction
                prediction = model.predict(real_data)

            else:
                return False, {"error": f"Unsupported model type: {model_type}"}

            # Check prediction shape
            if prediction is None or prediction.size == 0:
                return False, {"error": "Model prediction is empty"}

            # Check for NaN or Inf values
            if np.isnan(prediction).any() or np.isinf(prediction).any():
                return False, {"error": "Model prediction contains NaN or Inf values"}

            # Check for constant prediction
            if np.allclose(prediction, prediction.flat[0] * np.ones_like(prediction), rtol=1e-5, atol=1e-5):
                return False, {"error": "Model prediction is constant"}

            # Check prediction range if expected range is provided
            if expected_range:
                min_val, max_val = expected_range
                pred_min = np.min(prediction)
                pred_max = np.max(prediction)

                if pred_min < min_val or pred_max > max_val:
                    return False, {
                        "error": f"Model prediction out of expected range: [{pred_min}, {pred_max}] (expected: [{min_val}, {max_val}])",
                        "prediction_range": [float(pred_min), float(pred_max)],
                        "expected_range": [float(min_val), float(max_val)]
                    }

            # Calculate prediction statistics
            pred_mean = float(np.mean(prediction))
            pred_std = float(np.std(prediction))
            pred_min = float(np.min(prediction))
            pred_max = float(np.max(prediction))

            return True, {
                "prediction_shape": list(prediction.shape),
                "prediction_mean": pred_mean,
                "prediction_std": pred_std,
                "prediction_min": pred_min,
                "prediction_max": pred_max
            }

        except Exception as e:
            logger.error(f"Error validating model with real data: {e}")
            return False, {"error": f"Error validating model with real data: {str(e)}"}

    def _calculate_file_hash(self, file_path: str) -> str:
        """
        Calculate SHA-256 hash of a file.

        Args:
            file_path: Path to file

        Returns:
            str: File hash
        """
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Read and update hash in chunks
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)

        return sha256_hash.hexdigest()
