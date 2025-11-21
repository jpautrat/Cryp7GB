"""
Model Monitoring for Institutional Crypto Trading System

This module implements monitoring for machine learning models.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union, Any
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelMonitoring:
    """
    Monitoring for machine learning models.
    Tracks model performance, drift, and other metrics.
    """
    
    def __init__(
        self,
        model_service_client,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model monitoring.
        
        Args:
            model_service_client: Client for the model service
            config: Configuration dictionary
        """
        self.model_service_client = model_service_client
        self.config = config or {}
        
        # Monitoring state
        self.model_metrics = {}
        self.prediction_logs = {}
        self.alerts = []
        
        # Monitoring settings
        self.monitoring_interval_s = self.config.get("monitoring_interval_s", 3600)
        self.max_prediction_logs = self.config.get("max_prediction_logs", 10000)
        self.drift_threshold = self.config.get("drift_threshold", 0.1)
        self.performance_threshold = self.config.get("performance_threshold", 0.7)
        
        # Monitoring task
        self.monitoring_task = None
        self.running = False
    
    async def start(self):
        """Start monitoring."""
        if self.monitoring_task is None:
            self.running = True
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            logger.info("Model monitoring started")
    
    async def stop(self):
        """Stop monitoring."""
        if self.monitoring_task is not None:
            self.running = False
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
            self.monitoring_task = None
            logger.info("Model monitoring stopped")
    
    async def _monitoring_loop(self):
        """Background task for monitoring models."""
        while self.running:
            try:
                # Get list of models
                models_response = await self.model_service_client.list_models()
                models = models_response.get("models", [])
                
                # Monitor each model
                for model in models:
                    model_id = model.get("id")
                    
                    if model_id:
                        await self._monitor_model(model_id, model)
                
                # Check for alerts
                await self._check_alerts()
                
                # Sleep until next monitoring interval
                await asyncio.sleep(self.monitoring_interval_s)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Shorter sleep on error
    
    async def _monitor_model(self, model_id: str, model_info: Dict):
        """
        Monitor a model.
        
        Args:
            model_id: Model ID
            model_info: Model information
        """
        try:
            # Get model metrics
            metrics = model_info.get("metrics", {})
            
            # Store metrics
            if model_id not in self.model_metrics:
                self.model_metrics[model_id] = []
            
            self.model_metrics[model_id].append({
                "timestamp": time.time(),
                "metrics": metrics
            })
            
            # Limit metrics history
            max_metrics = self.config.get("max_metrics_history", 100)
            if len(self.model_metrics[model_id]) > max_metrics:
                self.model_metrics[model_id] = self.model_metrics[model_id][-max_metrics:]
            
            # Check for performance degradation
            await self._check_performance_degradation(model_id)
            
            # Check for model drift
            await self._check_model_drift(model_id)
            
        except Exception as e:
            logger.error(f"Error monitoring model {model_id}: {e}")
    
    async def _check_performance_degradation(self, model_id: str):
        """
        Check for performance degradation.
        
        Args:
            model_id: Model ID
        """
        if model_id not in self.model_metrics or len(self.model_metrics[model_id]) < 2:
            return
        
        # Get latest and previous metrics
        latest_metrics = self.model_metrics[model_id][-1]["metrics"]
        previous_metrics = self.model_metrics[model_id][-2]["metrics"]
        
        # Check for performance metrics
        performance_keys = [
            "accuracy", "precision", "recall", "f1", "rmse", "mae", "mse", "r2"
        ]
        
        for key in performance_keys:
            if key in latest_metrics and key in previous_metrics:
                latest_value = latest_metrics[key]
                previous_value = previous_metrics[key]
                
                # Check if metric is decreasing (for accuracy, precision, recall, f1, r2)
                # or increasing (for rmse, mae, mse)
                if key in ["accuracy", "precision", "recall", "f1", "r2"]:
                    if latest_value < previous_value * (1 - self.drift_threshold):
                        # Performance degradation detected
                        self._add_alert(
                            model_id=model_id,
                            alert_type="performance_degradation",
                            message=f"Performance degradation detected: {key} decreased from {previous_value:.4f} to {latest_value:.4f}",
                            severity="warning"
                        )
                elif key in ["rmse", "mae", "mse"]:
                    if latest_value > previous_value * (1 + self.drift_threshold):
                        # Performance degradation detected
                        self._add_alert(
                            model_id=model_id,
                            alert_type="performance_degradation",
                            message=f"Performance degradation detected: {key} increased from {previous_value:.4f} to {latest_value:.4f}",
                            severity="warning"
                        )
    
    async def _check_model_drift(self, model_id: str):
        """
        Check for model drift.
        
        Args:
            model_id: Model ID
        """
        if model_id not in self.prediction_logs or len(self.prediction_logs[model_id]) < 100:
            return
        
        # Get prediction logs
        logs = self.prediction_logs[model_id]
        
        # Split logs into two time periods
        half_index = len(logs) // 2
        first_period = logs[:half_index]
        second_period = logs[half_index:]
        
        # Calculate distribution statistics for predictions
        first_predictions = [log["prediction"] for log in first_period if "prediction" in log]
        second_predictions = [log["prediction"] for log in second_period if "prediction" in log]
        
        if not first_predictions or not second_predictions:
            return
        
        # Calculate mean and standard deviation
        first_mean = np.mean(first_predictions)
        second_mean = np.mean(second_predictions)
        first_std = np.std(first_predictions)
        second_std = np.std(second_predictions)
        
        # Check for drift in mean
        mean_diff = abs(second_mean - first_mean) / max(abs(first_mean), 1e-10)
        if mean_diff > self.drift_threshold:
            self._add_alert(
                model_id=model_id,
                alert_type="model_drift",
                message=f"Model drift detected: mean changed from {first_mean:.4f} to {second_mean:.4f} ({mean_diff:.2%})",
                severity="warning"
            )
        
        # Check for drift in standard deviation
        std_diff = abs(second_std - first_std) / max(abs(first_std), 1e-10)
        if std_diff > self.drift_threshold:
            self._add_alert(
                model_id=model_id,
                alert_type="model_drift",
                message=f"Model drift detected: standard deviation changed from {first_std:.4f} to {second_std:.4f} ({std_diff:.2%})",
                severity="warning"
            )
    
    def _add_alert(
        self,
        model_id: str,
        alert_type: str,
        message: str,
        severity: str = "info"
    ):
        """
        Add an alert.
        
        Args:
            model_id: Model ID
            alert_type: Type of alert
            message: Alert message
            severity: Alert severity (info, warning, error)
        """
        alert = {
            "model_id": model_id,
            "type": alert_type,
            "message": message,
            "severity": severity,
            "timestamp": time.time()
        }
        
        self.alerts.append(alert)
        
        # Limit alerts history
        max_alerts = self.config.get("max_alerts", 1000)
        if len(self.alerts) > max_alerts:
            self.alerts = self.alerts[-max_alerts:]
        
        # Log alert
        log_level = logging.INFO
        if severity == "warning":
            log_level = logging.WARNING
        elif severity == "error":
            log_level = logging.ERROR
        
        logger.log(log_level, f"Model alert: {message}")
    
    async def _check_alerts(self):
        """Check for alerts based on monitoring data."""
        # Check for inactive models
        await self._check_inactive_models()
        
        # Check for high error rates
        await self._check_error_rates()
    
    async def _check_inactive_models(self):
        """Check for inactive models."""
        # Get list of models
        models_response = await self.model_service_client.list_models()
        models = models_response.get("models", [])
        
        # Current time
        current_time = time.time()
        
        # Check each model
        for model in models:
            model_id = model.get("id")
            updated_at = model.get("updated_at")
            
            if model_id and updated_at:
                # Check if model has been inactive for too long
                inactive_threshold = self.config.get("inactive_threshold_days", 30)
                inactive_seconds = inactive_threshold * 24 * 60 * 60
                
                if current_time - updated_at > inactive_seconds:
                    self._add_alert(
                        model_id=model_id,
                        alert_type="inactive_model",
                        message=f"Model has been inactive for more than {inactive_threshold} days",
                        severity="warning"
                    )
    
    async def _check_error_rates(self):
        """Check for high error rates in predictions."""
        for model_id, logs in self.prediction_logs.items():
            if not logs:
                continue
            
            # Count errors
            error_count = sum(1 for log in logs if log.get("error"))
            total_count = len(logs)
            
            if total_count > 0:
                error_rate = error_count / total_count
                
                # Check if error rate is too high
                error_threshold = self.config.get("error_threshold", 0.1)
                
                if error_rate > error_threshold:
                    self._add_alert(
                        model_id=model_id,
                        alert_type="high_error_rate",
                        message=f"High prediction error rate: {error_rate:.2%} ({error_count}/{total_count})",
                        severity="warning"
                    )
    
    async def log_prediction(
        self,
        model_id: str,
        features: Dict,
        prediction: Dict,
        actual: Optional[Any] = None,
        metadata: Optional[Dict] = None
    ):
        """
        Log a prediction for monitoring.
        
        Args:
            model_id: Model ID
            features: Input features
            prediction: Prediction result
            actual: Actual value (if available)
            metadata: Additional metadata
        """
        # Create log entry
        log_entry = {
            "timestamp": time.time(),
            "features": features,
            "prediction": prediction.get("prediction") if isinstance(prediction, dict) else prediction,
            "metadata": metadata or {}
        }
        
        # Add actual value if available
        if actual is not None:
            log_entry["actual"] = actual
        
        # Add error if present
        if isinstance(prediction, dict) and "error" in prediction:
            log_entry["error"] = prediction["error"]
        
        # Store log entry
        if model_id not in self.prediction_logs:
            self.prediction_logs[model_id] = []
        
        self.prediction_logs[model_id].append(log_entry)
        
        # Limit logs history
        if len(self.prediction_logs[model_id]) > self.max_prediction_logs:
            self.prediction_logs[model_id] = self.prediction_logs[model_id][-self.max_prediction_logs:]
    
    async def update_actual_values(
        self,
        model_id: str,
        actuals: List[Dict]
    ):
        """
        Update actual values for predictions.
        
        Args:
            model_id: Model ID
            actuals: List of actual values with timestamps
        """
        if model_id not in self.prediction_logs:
            return
        
        # Create timestamp to actual value mapping
        actuals_map = {a["timestamp"]: a["value"] for a in actuals if "timestamp" in a and "value" in a}
        
        # Update prediction logs
        for log in self.prediction_logs[model_id]:
            timestamp = log.get("timestamp")
            
            if timestamp in actuals_map:
                log["actual"] = actuals_map[timestamp]
                
                # Calculate error if prediction is available
                if "prediction" in log:
                    prediction = log["prediction"]
                    actual = log["actual"]
                    
                    # Calculate error
                    if isinstance(prediction, (int, float)) and isinstance(actual, (int, float)):
                        log["error"] = actual - prediction
                        log["absolute_error"] = abs(log["error"])
                        
                        if actual != 0:
                            log["percentage_error"] = log["error"] / abs(actual)
    
    async def calculate_model_performance(self, model_id: str) -> Dict:
        """
        Calculate performance metrics for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dict: Performance metrics
        """
        if model_id not in self.prediction_logs:
            return {"error": "No prediction logs available for this model"}
        
        # Get logs with actual values
        logs_with_actuals = [log for log in self.prediction_logs[model_id] if "actual" in log and "prediction" in log]
        
        if not logs_with_actuals:
            return {"error": "No prediction logs with actual values available"}
        
        # Extract predictions and actuals
        predictions = [log["prediction"] for log in logs_with_actuals]
        actuals = [log["actual"] for log in logs_with_actuals]
        
        # Check if predictions and actuals are numeric
        if all(isinstance(p, (int, float)) for p in predictions) and all(isinstance(a, (int, float)) for a in actuals):
            # Calculate regression metrics
            predictions = np.array(predictions)
            actuals = np.array(actuals)
            
            # Mean Squared Error
            mse = np.mean((actuals - predictions) ** 2)
            
            # Root Mean Squared Error
            rmse = np.sqrt(mse)
            
            # Mean Absolute Error
            mae = np.mean(np.abs(actuals - predictions))
            
            # Mean Absolute Percentage Error
            mape = np.mean(np.abs((actuals - predictions) / np.maximum(np.abs(actuals), 1e-10))) * 100
            
            # R-squared
            ss_total = np.sum((actuals - np.mean(actuals)) ** 2)
            ss_residual = np.sum((actuals - predictions) ** 2)
            r2 = 1 - (ss_residual / ss_total) if ss_total > 0 else 0
            
            # Create metrics
            metrics = {
                "mse": float(mse),
                "rmse": float(rmse),
                "mae": float(mae),
                "mape": float(mape),
                "r2": float(r2),
                "sample_count": len(predictions)
            }
            
            # Update model metrics
            await self.model_service_client.update_model_metrics(model_id, metrics)
            
            return metrics
        else:
            # Classification metrics (simplified)
            # Assuming binary classification for simplicity
            binary_predictions = [1 if p > 0.5 else 0 for p in predictions]
            binary_actuals = [1 if a > 0.5 else 0 for a in actuals]
            
            # Accuracy
            accuracy = sum(p == a for p, a in zip(binary_predictions, binary_actuals)) / len(binary_predictions)
            
            # True Positives, False Positives, True Negatives, False Negatives
            tp = sum(p == 1 and a == 1 for p, a in zip(binary_predictions, binary_actuals))
            fp = sum(p == 1 and a == 0 for p, a in zip(binary_predictions, binary_actuals))
            tn = sum(p == 0 and a == 0 for p, a in zip(binary_predictions, binary_actuals))
            fn = sum(p == 0 and a == 1 for p, a in zip(binary_predictions, binary_actuals))
            
            # Precision
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            
            # Recall
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            
            # F1 Score
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
            
            # Create metrics
            metrics = {
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "sample_count": len(predictions)
            }
            
            # Update model metrics
            await self.model_service_client.update_model_metrics(model_id, metrics)
            
            return metrics
    
    def get_alerts(
        self,
        model_id: Optional[str] = None,
        alert_type: Optional[str] = None,
        severity: Optional[str] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get alerts.
        
        Args:
            model_id: Filter by model ID
            alert_type: Filter by alert type
            severity: Filter by severity
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum number of alerts to return
            
        Returns:
            List[Dict]: Filtered alerts
        """
        # Filter alerts
        filtered_alerts = self.alerts
        
        if model_id:
            filtered_alerts = [a for a in filtered_alerts if a.get("model_id") == model_id]
        
        if alert_type:
            filtered_alerts = [a for a in filtered_alerts if a.get("type") == alert_type]
        
        if severity:
            filtered_alerts = [a for a in filtered_alerts if a.get("severity") == severity]
        
        if start_time:
            filtered_alerts = [a for a in filtered_alerts if a.get("timestamp", 0) >= start_time]
        
        if end_time:
            filtered_alerts = [a for a in filtered_alerts if a.get("timestamp", 0) <= end_time]
        
        # Sort by timestamp (newest first)
        filtered_alerts = sorted(filtered_alerts, key=lambda a: a.get("timestamp", 0), reverse=True)
        
        # Limit results
        filtered_alerts = filtered_alerts[:limit]
        
        return filtered_alerts
    
    def get_prediction_logs(
        self,
        model_id: str,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get prediction logs.
        
        Args:
            model_id: Model ID
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum number of logs to return
            
        Returns:
            List[Dict]: Filtered prediction logs
        """
        if model_id not in self.prediction_logs:
            return []
        
        # Filter logs
        filtered_logs = self.prediction_logs[model_id]
        
        if start_time:
            filtered_logs = [log for log in filtered_logs if log.get("timestamp", 0) >= start_time]
        
        if end_time:
            filtered_logs = [log for log in filtered_logs if log.get("timestamp", 0) <= end_time]
        
        # Sort by timestamp (newest first)
        filtered_logs = sorted(filtered_logs, key=lambda log: log.get("timestamp", 0), reverse=True)
        
        # Limit results
        filtered_logs = filtered_logs[:limit]
        
        return filtered_logs
    
    def get_model_metrics(
        self,
        model_id: str,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get model metrics.
        
        Args:
            model_id: Model ID
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum number of metrics to return
            
        Returns:
            List[Dict]: Filtered model metrics
        """
        if model_id not in self.model_metrics:
            return []
        
        # Filter metrics
        filtered_metrics = self.model_metrics[model_id]
        
        if start_time:
            filtered_metrics = [m for m in filtered_metrics if m.get("timestamp", 0) >= start_time]
        
        if end_time:
            filtered_metrics = [m for m in filtered_metrics if m.get("timestamp", 0) <= end_time]
        
        # Sort by timestamp (newest first)
        filtered_metrics = sorted(filtered_metrics, key=lambda m: m.get("timestamp", 0), reverse=True)
        
        # Limit results
        filtered_metrics = filtered_metrics[:limit]
        
        return filtered_metrics
