"""
Model Explainability for Institutional Crypto Trading System

This module implements model explainability functionality.
"""

import asyncio
import json
import logging
import time
import os
from typing import Dict, List, Optional, Union, Any
import numpy as np
import pandas as pd
import torch
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelExplainability:
    """
    Model explainability functionality.
    Provides methods for explaining model predictions.
    """
    
    def __init__(
        self,
        model_registry,
        model_loader,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model explainability.
        
        Args:
            model_registry: Model registry instance
            model_loader: Model loader instance
            config: Configuration dictionary
        """
        self.model_registry = model_registry
        self.model_loader = model_loader
        self.config = config or {}
        
        # Explainability state
        self.explanation_cache = {}
        self.supported_methods = {}
        
        # Register explainability methods
        self._register_explainability_methods()
    
    def _register_explainability_methods(self):
        """Register supported explainability methods."""
        # Register feature importance method
        self.supported_methods["feature_importance"] = self.explain_feature_importance
        
        # Register SHAP method if available
        try:
            import shap
            self.supported_methods["shap"] = self.explain_shap
            logger.info("SHAP explainability method registered")
        except ImportError:
            logger.warning("SHAP not installed, SHAP explainability method not available")
        
        # Register LIME method if available
        try:
            import lime
            self.supported_methods["lime"] = self.explain_lime
            logger.info("LIME explainability method registered")
        except ImportError:
            logger.warning("LIME not installed, LIME explainability method not available")
        
        # Register Integrated Gradients method if available
        try:
            from captum.attr import IntegratedGradients
            self.supported_methods["integrated_gradients"] = self.explain_integrated_gradients
            logger.info("Integrated Gradients explainability method registered")
        except ImportError:
            logger.warning("Captum not installed, Integrated Gradients explainability method not available")
    
    async def get_supported_methods(self, model_id: str) -> List[str]:
        """
        Get supported explainability methods for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            List[str]: List of supported explainability methods
        """
        # Get model info
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        model_type = model_info.get("model_type", "unknown")
        
        # Determine supported methods based on model type
        supported_methods = []
        
        if model_type in ["pytorch", "tensorflow", "keras"]:
            # Deep learning models support all methods
            supported_methods = list(self.supported_methods.keys())
        elif model_type in ["sklearn", "xgboost", "lightgbm"]:
            # Traditional ML models support feature importance and SHAP
            supported_methods = ["feature_importance"]
            if "shap" in self.supported_methods:
                supported_methods.append("shap")
            if "lime" in self.supported_methods:
                supported_methods.append("lime")
        
        return supported_methods
    
    async def explain(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        method: str = "feature_importance",
        params: Optional[Dict] = None
    ) -> Dict:
        """
        Explain a model prediction.
        
        Args:
            model_id: Model ID
            features: Features for prediction
            method: Explainability method
            params: Additional parameters for the explainability method
            
        Returns:
            Dict: Explanation result
        """
        # Check if method is supported
        if method not in self.supported_methods:
            raise ValueError(f"Unsupported explainability method: {method}")
        
        # Get model info
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Load model
        model = await self.model_loader.load_model(
            model_id=model_id,
            model_type=model_info.get("model_type", "pytorch"),
            model_registry=self.model_registry
        )
        
        # Call the appropriate explainability method
        explanation = await self.supported_methods[method](
            model=model,
            model_info=model_info,
            features=features,
            params=params or {}
        )
        
        return explanation
    
    async def explain_feature_importance(
        self,
        model,
        model_info: Dict,
        features: Union[Dict, List[Dict]],
        params: Dict
    ) -> Dict:
        """
        Explain model prediction using feature importance.
        
        Args:
            model: Model instance
            model_info: Model information
            features: Features for prediction
            params: Additional parameters
            
        Returns:
            Dict: Explanation result
        """
        model_type = model_info.get("model_type", "unknown")
        
        # Convert features to appropriate format
        if isinstance(features, Dict):
            # Single instance
            feature_names = list(features.keys())
            feature_values = list(features.values())
            X = np.array([feature_values])
        else:
            # Multiple instances
            feature_names = list(features[0].keys())
            X = np.array([[f[name] for name in feature_names] for f in features])
        
        # Get feature importance based on model type
        if model_type == "sklearn":
            # scikit-learn model
            if hasattr(model, "feature_importances_"):
                importances = model.feature_importances_
            elif hasattr(model, "coef_"):
                importances = np.abs(model.coef_[0]) if len(model.coef_.shape) > 1 else np.abs(model.coef_)
            else:
                raise ValueError(f"Model does not support feature importance: {model_type}")
        
        elif model_type in ["xgboost", "lightgbm"]:
            # XGBoost or LightGBM model
            if hasattr(model, "feature_importances_"):
                importances = model.feature_importances_
            else:
                raise ValueError(f"Model does not support feature importance: {model_type}")
        
        elif model_type in ["pytorch", "tensorflow", "keras"]:
            # Deep learning model - use permutation importance
            importances = self._calculate_permutation_importance(model, X, feature_names, model_type)
        
        else:
            raise ValueError(f"Unsupported model type for feature importance: {model_type}")
        
        # Normalize importances
        if np.sum(importances) > 0:
            importances = importances / np.sum(importances)
        
        # Create explanation result
        explanation = {
            "method": "feature_importance",
            "feature_importance": {
                feature_names[i]: float(importances[i]) for i in range(len(feature_names))
            },
            "model_id": model_info.get("model_id"),
            "model_type": model_type,
            "timestamp": time.time()
        }
        
        return explanation
    
    def _calculate_permutation_importance(
        self,
        model,
        X: np.ndarray,
        feature_names: List[str],
        model_type: str
    ) -> np.ndarray:
        """
        Calculate permutation importance for a model.
        
        Args:
            model: Model instance
            X: Input features
            feature_names: Feature names
            model_type: Model type
            
        Returns:
            np.ndarray: Feature importances
        """
        # Make baseline prediction
        if model_type == "pytorch":
            # PyTorch model
            X_tensor = torch.tensor(X, dtype=torch.float32)
            with torch.no_grad():
                baseline_pred = model(X_tensor).numpy()
        else:
            # Other model types
            baseline_pred = model.predict(X)
        
        # Calculate permutation importance
        importances = np.zeros(len(feature_names))
        
        for i in range(len(feature_names)):
            # Create permuted data
            X_permuted = X.copy()
            X_permuted[:, i] = np.random.permutation(X_permuted[:, i])
            
            # Make prediction with permuted data
            if model_type == "pytorch":
                # PyTorch model
                X_permuted_tensor = torch.tensor(X_permuted, dtype=torch.float32)
                with torch.no_grad():
                    permuted_pred = model(X_permuted_tensor).numpy()
            else:
                # Other model types
                permuted_pred = model.predict(X_permuted)
            
            # Calculate importance as decrease in performance
            importances[i] = np.mean(np.abs(baseline_pred - permuted_pred))
        
        return importances
    
    async def explain_shap(
        self,
        model,
        model_info: Dict,
        features: Union[Dict, List[Dict]],
        params: Dict
    ) -> Dict:
        """
        Explain model prediction using SHAP.
        
        Args:
            model: Model instance
            model_info: Model information
            features: Features for prediction
            params: Additional parameters
            
        Returns:
            Dict: Explanation result
        """
        try:
            import shap
        except ImportError:
            raise ValueError("SHAP not installed, please install it with 'pip install shap'")
        
        model_type = model_info.get("model_type", "unknown")
        
        # Convert features to appropriate format
        if isinstance(features, Dict):
            # Single instance
            feature_names = list(features.keys())
            feature_values = list(features.values())
            X = np.array([feature_values])
        else:
            # Multiple instances
            feature_names = list(features[0].keys())
            X = np.array([[f[name] for name in feature_names] for f in features])
        
        # Create explainer based on model type
        if model_type == "sklearn":
            # scikit-learn model
            explainer = shap.Explainer(model, X)
        elif model_type == "xgboost":
            # XGBoost model
            explainer = shap.TreeExplainer(model)
        elif model_type == "lightgbm":
            # LightGBM model
            explainer = shap.TreeExplainer(model)
        elif model_type in ["pytorch", "tensorflow", "keras"]:
            # Deep learning model
            
            # Create a wrapper function for the model
            def model_predict(x):
                if model_type == "pytorch":
                    x_tensor = torch.tensor(x, dtype=torch.float32)
                    with torch.no_grad():
                        return model(x_tensor).numpy()
                else:
                    return model.predict(x)
            
            # Create a KernelExplainer
            background = shap.sample(X, min(len(X), 100))
            explainer = shap.KernelExplainer(model_predict, background)
        else:
            raise ValueError(f"Unsupported model type for SHAP: {model_type}")
        
        # Calculate SHAP values
        shap_values = explainer.shap_values(X)
        
        # Process SHAP values based on model output
        if isinstance(shap_values, list):
            # Multi-output model
            shap_values = np.array(shap_values)
            if len(shap_values.shape) == 3:
                # Average over outputs
                shap_values = np.mean(shap_values, axis=0)
        
        # Create explanation result
        explanation = {
            "method": "shap",
            "shap_values": shap_values.tolist() if isinstance(shap_values, np.ndarray) else shap_values,
            "feature_names": feature_names,
            "model_id": model_info.get("model_id"),
            "model_type": model_type,
            "timestamp": time.time()
        }
        
        # Add expected value if available
        if hasattr(explainer, "expected_value"):
            expected_value = explainer.expected_value
            if isinstance(expected_value, np.ndarray):
                expected_value = expected_value.tolist()
            elif isinstance(expected_value, list):
                expected_value = [float(v) for v in expected_value]
            else:
                expected_value = float(expected_value)
            
            explanation["expected_value"] = expected_value
        
        return explanation
    
    async def explain_lime(
        self,
        model,
        model_info: Dict,
        features: Union[Dict, List[Dict]],
        params: Dict
    ) -> Dict:
        """
        Explain model prediction using LIME.
        
        Args:
            model: Model instance
            model_info: Model information
            features: Features for prediction
            params: Additional parameters
            
        Returns:
            Dict: Explanation result
        """
        try:
            import lime
            import lime.lime_tabular
        except ImportError:
            raise ValueError("LIME not installed, please install it with 'pip install lime'")
        
        model_type = model_info.get("model_type", "unknown")
        
        # Convert features to appropriate format
        if isinstance(features, Dict):
            # Single instance
            feature_names = list(features.keys())
            feature_values = list(features.values())
            X = np.array([feature_values])
        else:
            # Multiple instances
            feature_names = list(features[0].keys())
            X = np.array([[f[name] for name in feature_names] for f in features])
        
        # Create a wrapper function for the model
        def model_predict(x):
            if model_type == "pytorch":
                x_tensor = torch.tensor(x, dtype=torch.float32)
                with torch.no_grad():
                    return model(x_tensor).numpy()
            else:
                return model.predict(x)
        
        # Create LIME explainer
        explainer = lime.lime_tabular.LimeTabularExplainer(
            X,
            feature_names=feature_names,
            mode="regression" if model_info.get("task") == "regression" else "classification"
        )
        
        # Get explanation for each instance
        explanations = []
        
        for i in range(len(X)):
            exp = explainer.explain_instance(
                X[i],
                model_predict,
                num_features=len(feature_names),
                num_samples=params.get("num_samples", 1000)
            )
            
            # Get feature importance
            feature_importance = dict(exp.as_list())
            
            explanations.append({
                "instance": i,
                "feature_importance": feature_importance,
                "intercept": exp.intercept,
                "score": exp.score
            })
        
        # Create explanation result
        explanation = {
            "method": "lime",
            "explanations": explanations,
            "feature_names": feature_names,
            "model_id": model_info.get("model_id"),
            "model_type": model_type,
            "timestamp": time.time()
        }
        
        return explanation
    
    async def explain_integrated_gradients(
        self,
        model,
        model_info: Dict,
        features: Union[Dict, List[Dict]],
        params: Dict
    ) -> Dict:
        """
        Explain model prediction using Integrated Gradients.
        
        Args:
            model: Model instance
            model_info: Model information
            features: Features for prediction
            params: Additional parameters
            
        Returns:
            Dict: Explanation result
        """
        try:
            from captum.attr import IntegratedGradients
        except ImportError:
            raise ValueError("Captum not installed, please install it with 'pip install captum'")
        
        model_type = model_info.get("model_type", "unknown")
        
        # Check if model is a PyTorch model
        if model_type != "pytorch":
            raise ValueError("Integrated Gradients only supports PyTorch models")
        
        # Convert features to appropriate format
        if isinstance(features, Dict):
            # Single instance
            feature_names = list(features.keys())
            feature_values = list(features.values())
            X = np.array([feature_values])
        else:
            # Multiple instances
            feature_names = list(features[0].keys())
            X = np.array([[f[name] for name in feature_names] for f in features])
        
        # Convert to PyTorch tensor
        X_tensor = torch.tensor(X, dtype=torch.float32, requires_grad=True)
        
        # Create Integrated Gradients explainer
        ig = IntegratedGradients(model)
        
        # Calculate attributions
        attributions = ig.attribute(X_tensor, n_steps=params.get("n_steps", 50))
        
        # Convert attributions to numpy
        attributions_np = attributions.detach().numpy()
        
        # Create explanation result
        explanation = {
            "method": "integrated_gradients",
            "attributions": attributions_np.tolist(),
            "feature_names": feature_names,
            "model_id": model_info.get("model_id"),
            "model_type": model_type,
            "timestamp": time.time()
        }
        
        return explanation
    
    async def generate_explanation_report(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        methods: Optional[List[str]] = None,
        params: Optional[Dict] = None
    ) -> Dict:
        """
        Generate a comprehensive explanation report using multiple methods.
        
        Args:
            model_id: Model ID
            features: Features for prediction
            methods: List of explainability methods to use
            params: Additional parameters for the explainability methods
            
        Returns:
            Dict: Explanation report
        """
        # Get supported methods if not specified
        if methods is None:
            methods = await self.get_supported_methods(model_id)
        
        # Generate explanations for each method
        explanations = {}
        
        for method in methods:
            try:
                explanation = await self.explain(
                    model_id=model_id,
                    features=features,
                    method=method,
                    params=params
                )
                
                explanations[method] = explanation
                
            except Exception as e:
                logger.error(f"Error generating explanation with method {method}: {e}")
                explanations[method] = {"error": str(e)}
        
        # Make prediction
        model_info = await self.model_registry.get_model(model_id)
        model = await self.model_loader.load_model(
            model_id=model_id,
            model_type=model_info.get("model_type", "pytorch"),
            model_registry=self.model_registry
        )
        
        prediction = await self.model_loader.predict(
            model=model,
            model_type=model_info.get("model_type", "pytorch"),
            features=features
        )
        
        # Create report
        report = {
            "model_id": model_id,
            "model_type": model_info.get("model_type"),
            "prediction": prediction,
            "explanations": explanations,
            "timestamp": time.time()
        }
        
        return report
