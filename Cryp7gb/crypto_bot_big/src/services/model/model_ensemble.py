"""
Model Ensemble for Institutional Crypto Trading System

This module implements ensemble methods for combining multiple models.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Union, Any
import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelEnsemble:
    """
    Ensemble methods for combining multiple models.
    Supports various ensemble techniques like voting, averaging, stacking, etc.
    """
    
    def __init__(
        self,
        model_service_client,
        ensemble_type: str = "average",
        config: Optional[Dict] = None
    ):
        """
        Initialize the model ensemble.
        
        Args:
            model_service_client: Client for the model service
            ensemble_type: Type of ensemble (average, weighted_average, voting, stacking)
            config: Configuration dictionary
        """
        self.model_service_client = model_service_client
        self.ensemble_type = ensemble_type
        self.config = config or {}
        
        # Ensemble methods
        self.ensemble_methods = {
            "average": self._average_ensemble,
            "weighted_average": self._weighted_average_ensemble,
            "voting": self._voting_ensemble,
            "stacking": self._stacking_ensemble,
            "max": self._max_ensemble,
            "min": self._min_ensemble,
            "median": self._median_ensemble
        }
    
    async def predict(
        self,
        model_ids: List[str],
        features: Union[Dict, List[Dict]],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Make predictions with an ensemble of models.
        
        Args:
            model_ids: List of model IDs
            features: Features for prediction
            weights: Weights for weighted ensemble (optional)
            batch: Whether to process as a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        # Get predictions from all models
        predictions = []
        
        for model_id in model_ids:
            try:
                prediction = await self.model_service_client.predict(
                    model_id=model_id,
                    features=features,
                    batch=batch
                )
                
                predictions.append(prediction)
                
            except Exception as e:
                logger.error(f"Error getting prediction from model {model_id}: {e}")
                # Continue with other models
        
        if not predictions:
            return {"error": "No predictions available from any model"}
        
        # Combine predictions using the specified ensemble method
        if self.ensemble_type in self.ensemble_methods:
            ensemble_result = self.ensemble_methods[self.ensemble_type](
                predictions=predictions,
                weights=weights,
                batch=batch
            )
            
            return ensemble_result
        else:
            # Default to average ensemble
            return self._average_ensemble(
                predictions=predictions,
                weights=None,
                batch=batch
            )
    
    def _average_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Average ensemble method.
        
        Args:
            predictions: List of model predictions
            weights: Weights for weighted ensemble (not used)
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract predictions for this sample from all models
                sample_predictions = []
                
                for model_preds in predictions:
                    pred = model_preds[i]
                    pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                    
                    if pred_value is not None:
                        sample_predictions.append(pred_value)
                
                if sample_predictions:
                    # Calculate average
                    avg_prediction = sum(sample_predictions) / len(sample_predictions)
                    
                    ensemble_predictions.append({"prediction": avg_prediction})
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract prediction values
            pred_values = []
            
            for pred in predictions:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    pred_values.append(pred_value)
            
            if not pred_values:
                return {"error": "No valid predictions available"}
            
            # Calculate average
            avg_prediction = sum(pred_values) / len(pred_values)
            
            return {"prediction": avg_prediction}
    
    def _weighted_average_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Weighted average ensemble method.
        
        Args:
            predictions: List of model predictions
            weights: Weights for weighted ensemble
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        # Use equal weights if not provided
        if weights is None:
            weights = [1.0] * len(predictions)
        
        # Normalize weights
        weights = np.array(weights) / sum(weights)
        
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract predictions for this sample from all models
                sample_predictions = []
                
                for j, model_preds in enumerate(predictions):
                    pred = model_preds[i]
                    pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                    
                    if pred_value is not None:
                        sample_predictions.append(pred_value * weights[j])
                
                if sample_predictions:
                    # Calculate weighted average
                    weighted_avg_prediction = sum(sample_predictions)
                    
                    ensemble_predictions.append({"prediction": weighted_avg_prediction})
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract prediction values
            weighted_preds = []
            
            for i, pred in enumerate(predictions):
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    weighted_preds.append(pred_value * weights[i])
            
            if not weighted_preds:
                return {"error": "No valid predictions available"}
            
            # Calculate weighted average
            weighted_avg_prediction = sum(weighted_preds)
            
            return {"prediction": weighted_avg_prediction}
    
    def _voting_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Voting ensemble method (for classification).
        
        Args:
            predictions: List of model predictions
            weights: Weights for weighted voting
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        # Use equal weights if not provided
        if weights is None:
            weights = [1.0] * len(predictions)
        
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract class predictions for this sample from all models
                sample_votes = {}
                
                for j, model_preds in enumerate(predictions):
                    pred = model_preds[i]
                    
                    # Check for class prediction
                    class_pred = next((v for k, v in pred.items() if 'class' in k or 'prediction' in k), None)
                    
                    if class_pred is not None:
                        # Add weighted vote
                        if class_pred in sample_votes:
                            sample_votes[class_pred] += weights[j]
                        else:
                            sample_votes[class_pred] = weights[j]
                
                if sample_votes:
                    # Get class with most votes
                    winner_class = max(sample_votes, key=sample_votes.get)
                    
                    ensemble_predictions.append({
                        "prediction": winner_class,
                        "votes": sample_votes
                    })
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract class predictions
            votes = {}
            
            for i, pred in enumerate(predictions):
                # Check for class prediction
                class_pred = next((v for k, v in pred.items() if 'class' in k or 'prediction' in k), None)
                
                if class_pred is not None:
                    # Add weighted vote
                    if class_pred in votes:
                        votes[class_pred] += weights[i]
                    else:
                        votes[class_pred] = weights[i]
            
            if not votes:
                return {"error": "No valid predictions available"}
            
            # Get class with most votes
            winner_class = max(votes, key=votes.get)
            
            return {
                "prediction": winner_class,
                "votes": votes
            }
    
    def _stacking_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Stacking ensemble method (simplified).
        
        Args:
            predictions: List of model predictions
            weights: Weights for meta-model (optional)
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        # For simplicity, we'll implement a linear combination of predictions
        # In a real stacking ensemble, you would train a meta-model on the predictions
        
        # Use equal weights if not provided
        if weights is None:
            weights = [1.0] * len(predictions)
        
        # Normalize weights
        weights = np.array(weights) / sum(weights)
        
        # This is essentially the same as weighted average for now
        return self._weighted_average_ensemble(
            predictions=predictions,
            weights=weights,
            batch=batch
        )
    
    def _max_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Max ensemble method (take the maximum prediction).
        
        Args:
            predictions: List of model predictions
            weights: Weights (not used)
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract predictions for this sample from all models
                sample_predictions = []
                
                for model_preds in predictions:
                    pred = model_preds[i]
                    pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                    
                    if pred_value is not None:
                        sample_predictions.append(pred_value)
                
                if sample_predictions:
                    # Get maximum prediction
                    max_prediction = max(sample_predictions)
                    
                    ensemble_predictions.append({"prediction": max_prediction})
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract prediction values
            pred_values = []
            
            for pred in predictions:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    pred_values.append(pred_value)
            
            if not pred_values:
                return {"error": "No valid predictions available"}
            
            # Get maximum prediction
            max_prediction = max(pred_values)
            
            return {"prediction": max_prediction}
    
    def _min_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Min ensemble method (take the minimum prediction).
        
        Args:
            predictions: List of model predictions
            weights: Weights (not used)
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract predictions for this sample from all models
                sample_predictions = []
                
                for model_preds in predictions:
                    pred = model_preds[i]
                    pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                    
                    if pred_value is not None:
                        sample_predictions.append(pred_value)
                
                if sample_predictions:
                    # Get minimum prediction
                    min_prediction = min(sample_predictions)
                    
                    ensemble_predictions.append({"prediction": min_prediction})
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract prediction values
            pred_values = []
            
            for pred in predictions:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    pred_values.append(pred_value)
            
            if not pred_values:
                return {"error": "No valid predictions available"}
            
            # Get minimum prediction
            min_prediction = min(pred_values)
            
            return {"prediction": min_prediction}
    
    def _median_ensemble(
        self,
        predictions: List[Dict],
        weights: Optional[List[float]] = None,
        batch: bool = False
    ) -> Dict:
        """
        Median ensemble method (take the median prediction).
        
        Args:
            predictions: List of model predictions
            weights: Weights (not used)
            batch: Whether the predictions are for a batch
            
        Returns:
            Dict: Ensemble prediction result
        """
        if batch:
            # Batch predictions
            # Check if all predictions have the same structure
            if not all(isinstance(p, list) for p in predictions):
                return {"error": "Not all predictions are in batch format"}
            
            # Check if all batches have the same size
            batch_size = len(predictions[0])
            if not all(len(p) == batch_size for p in predictions):
                return {"error": "Not all prediction batches have the same size"}
            
            # Initialize ensemble predictions
            ensemble_predictions = []
            
            # Process each sample in the batch
            for i in range(batch_size):
                # Extract predictions for this sample from all models
                sample_predictions = []
                
                for model_preds in predictions:
                    pred = model_preds[i]
                    pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                    
                    if pred_value is not None:
                        sample_predictions.append(pred_value)
                
                if sample_predictions:
                    # Get median prediction
                    median_prediction = np.median(sample_predictions)
                    
                    ensemble_predictions.append({"prediction": float(median_prediction)})
                else:
                    ensemble_predictions.append({"error": "No valid predictions for this sample"})
            
            return {"predictions": ensemble_predictions}
        else:
            # Single prediction
            # Extract prediction values
            pred_values = []
            
            for pred in predictions:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    pred_values.append(pred_value)
            
            if not pred_values:
                return {"error": "No valid predictions available"}
            
            # Get median prediction
            median_prediction = np.median(pred_values)
            
            return {"prediction": float(median_prediction)}
