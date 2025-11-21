"""
Model Serving for Institutional Crypto Trading System

This module implements high-performance model serving functionality.
"""

import asyncio
import json
import logging
import time
import os
from typing import Dict, List, Optional, Set, Tuple, Union, Any
import numpy as np
import pandas as pd
import torch
import uuid
from concurrent.futures import ThreadPoolExecutor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelServing:
    """
    High-performance model serving functionality.
    Handles model caching, batching, and parallel inference.
    """
    
    def __init__(
        self,
        model_deployment,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model serving.
        
        Args:
            model_deployment: Model deployment instance
            config: Configuration dictionary
        """
        self.model_deployment = model_deployment
        self.config = config or {}
        
        # Serving state
        self.prediction_cache = {}
        self.batch_queue = {}
        self.batch_results = {}
        self.batch_tasks = {}
        
        # Serving settings
        self.cache_ttl = self.config.get("cache_ttl", 60)  # Cache time to live in seconds
        self.max_cache_size = self.config.get("max_cache_size", 10000)
        self.batch_size = self.config.get("batch_size", 32)
        self.batch_timeout = self.config.get("batch_timeout", 0.1)  # Batch timeout in seconds
        self.num_workers = self.config.get("num_workers", 4)
        
        # Create thread pool for parallel inference
        self.thread_pool = ThreadPoolExecutor(max_workers=self.num_workers)
        
        # Create batch processing tasks
        self.batch_processors = {}
        self.running = False
    
    async def start(self):
        """Start the model serving."""
        self.running = True
        logger.info("Model serving started")
    
    async def stop(self):
        """Stop the model serving."""
        self.running = False
        
        # Cancel batch processing tasks
        for model_id, task in self.batch_tasks.items():
            if not task.done():
                task.cancel()
        
        # Shutdown thread pool
        self.thread_pool.shutdown(wait=True)
        
        logger.info("Model serving stopped")
    
    async def predict(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        version: Optional[str] = None,
        use_cache: bool = True,
        batch: bool = False,
        timeout: Optional[float] = None
    ) -> Dict:
        """
        Make predictions with a model.
        
        Args:
            model_id: Model ID
            features: Features for prediction
            version: Model version (if None, use latest)
            use_cache: Whether to use prediction cache
            batch: Whether to process as a batch
            timeout: Timeout for prediction in seconds
            
        Returns:
            Dict: Prediction result
        """
        # Check if we should use cache
        if use_cache and not batch:
            # Create cache key
            cache_key = self._create_cache_key(model_id, features, version)
            
            # Check if prediction is in cache
            cached_prediction = self._get_cached_prediction(cache_key)
            if cached_prediction is not None:
                return cached_prediction
        
        # Check if we should use batching
        if not batch and isinstance(features, Dict) and model_id in self.batch_processors:
            # Add to batch queue
            result_future = asyncio.Future()
            
            # Create batch item
            batch_item = {
                "features": features,
                "version": version,
                "future": result_future
            }
            
            # Add to batch queue
            if model_id not in self.batch_queue:
                self.batch_queue[model_id] = []
                
                # Start batch processor if not running
                if model_id not in self.batch_tasks or self.batch_tasks[model_id].done():
                    self.batch_tasks[model_id] = asyncio.create_task(
                        self._process_batch_queue(model_id)
                    )
            
            self.batch_queue[model_id].append(batch_item)
            
            # Wait for result
            try:
                if timeout is not None:
                    prediction = await asyncio.wait_for(result_future, timeout)
                else:
                    prediction = await result_future
                
                # Cache prediction
                if use_cache:
                    self._cache_prediction(cache_key, prediction)
                
                return prediction
                
            except asyncio.TimeoutError:
                logger.warning(f"Batch prediction timeout for model {model_id}")
                
                # Remove from batch queue
                self.batch_queue[model_id] = [
                    item for item in self.batch_queue[model_id]
                    if item["future"] != result_future
                ]
                
                # Make direct prediction
                prediction = await self.model_deployment.predict(
                    model_id=model_id,
                    features=features,
                    version=version,
                    batch=False
                )
                
                # Cache prediction
                if use_cache:
                    self._cache_prediction(cache_key, prediction)
                
                return prediction
        
        # Make direct prediction
        prediction = await self.model_deployment.predict(
            model_id=model_id,
            features=features,
            version=version,
            batch=batch
        )
        
        # Cache prediction
        if use_cache and not batch:
            cache_key = self._create_cache_key(model_id, features, version)
            self._cache_prediction(cache_key, prediction)
        
        return prediction
    
    async def predict_multiple(
        self,
        predictions: List[Dict],
        timeout: Optional[float] = None
    ) -> List[Dict]:
        """
        Make multiple predictions in parallel.
        
        Args:
            predictions: List of prediction requests
            timeout: Timeout for predictions in seconds
            
        Returns:
            List[Dict]: Prediction results
        """
        # Create tasks for each prediction
        tasks = []
        
        for pred_request in predictions:
            model_id = pred_request.get("model_id")
            features = pred_request.get("features")
            version = pred_request.get("version")
            use_cache = pred_request.get("use_cache", True)
            batch = pred_request.get("batch", False)
            
            if model_id and features:
                task = asyncio.create_task(
                    self.predict(
                        model_id=model_id,
                        features=features,
                        version=version,
                        use_cache=use_cache,
                        batch=batch,
                        timeout=timeout
                    )
                )
                
                tasks.append((pred_request, task))
            else:
                logger.warning(f"Invalid prediction request: {pred_request}")
        
        # Wait for all tasks to complete
        results = []
        
        for pred_request, task in tasks:
            try:
                if timeout is not None:
                    prediction = await asyncio.wait_for(task, timeout)
                else:
                    prediction = await task
                
                results.append({
                    "model_id": pred_request.get("model_id"),
                    "prediction": prediction,
                    "status": "success"
                })
                
            except asyncio.TimeoutError:
                logger.warning(f"Prediction timeout for model {pred_request.get('model_id')}")
                
                results.append({
                    "model_id": pred_request.get("model_id"),
                    "error": "Prediction timeout",
                    "status": "error"
                })
                
            except Exception as e:
                logger.error(f"Error making prediction for model {pred_request.get('model_id')}: {e}")
                
                results.append({
                    "model_id": pred_request.get("model_id"),
                    "error": str(e),
                    "status": "error"
                })
        
        return results
    
    async def register_batch_processor(
        self,
        model_id: str,
        batch_size: Optional[int] = None,
        batch_timeout: Optional[float] = None
    ):
        """
        Register a batch processor for a model.
        
        Args:
            model_id: Model ID
            batch_size: Batch size
            batch_timeout: Batch timeout in seconds
        """
        # Set batch processor settings
        self.batch_processors[model_id] = {
            "batch_size": batch_size or self.batch_size,
            "batch_timeout": batch_timeout or self.batch_timeout
        }
        
        # Initialize batch queue
        if model_id not in self.batch_queue:
            self.batch_queue[model_id] = []
        
        # Start batch processor
        if model_id not in self.batch_tasks or self.batch_tasks[model_id].done():
            self.batch_tasks[model_id] = asyncio.create_task(
                self._process_batch_queue(model_id)
            )
        
        logger.info(f"Batch processor registered for model {model_id}")
    
    async def unregister_batch_processor(self, model_id: str):
        """
        Unregister a batch processor for a model.
        
        Args:
            model_id: Model ID
        """
        # Remove batch processor
        if model_id in self.batch_processors:
            del self.batch_processors[model_id]
        
        # Cancel batch processor task
        if model_id in self.batch_tasks and not self.batch_tasks[model_id].done():
            self.batch_tasks[model_id].cancel()
            del self.batch_tasks[model_id]
        
        # Clear batch queue
        if model_id in self.batch_queue:
            # Reject all pending requests
            for item in self.batch_queue[model_id]:
                if not item["future"].done():
                    item["future"].set_exception(
                        ValueError(f"Batch processor unregistered for model {model_id}")
                    )
            
            del self.batch_queue[model_id]
        
        logger.info(f"Batch processor unregistered for model {model_id}")
    
    async def _process_batch_queue(self, model_id: str):
        """
        Process batch queue for a model.
        
        Args:
            model_id: Model ID
        """
        while self.running and model_id in self.batch_processors:
            try:
                # Get batch processor settings
                batch_size = self.batch_processors[model_id]["batch_size"]
                batch_timeout = self.batch_processors[model_id]["batch_timeout"]
                
                # Wait for batch to fill or timeout
                batch_start_time = time.time()
                
                while (
                    len(self.batch_queue[model_id]) < batch_size and
                    time.time() - batch_start_time < batch_timeout
                ):
                    await asyncio.sleep(0.01)
                
                # Check if we have any items in the batch queue
                if not self.batch_queue[model_id]:
                    await asyncio.sleep(0.1)
                    continue
                
                # Get batch items
                batch_items = self.batch_queue[model_id][:batch_size]
                self.batch_queue[model_id] = self.batch_queue[model_id][batch_size:]
                
                # Extract features and futures
                features_list = [item["features"] for item in batch_items]
                futures = [item["future"] for item in batch_items]
                version = batch_items[0]["version"]  # Use version from first item
                
                # Make batch prediction
                try:
                    batch_prediction = await self.model_deployment.predict(
                        model_id=model_id,
                        features=features_list,
                        version=version,
                        batch=True
                    )
                    
                    # Set results
                    if isinstance(batch_prediction, dict) and "predictions" in batch_prediction:
                        # Handle case where batch prediction returns a dict with "predictions" key
                        predictions = batch_prediction["predictions"]
                        
                        for i, future in enumerate(futures):
                            if i < len(predictions):
                                future.set_result(predictions[i])
                            else:
                                future.set_exception(
                                    ValueError(f"Batch prediction returned fewer results than expected")
                                )
                    
                    elif isinstance(batch_prediction, list):
                        # Handle case where batch prediction returns a list
                        for i, future in enumerate(futures):
                            if i < len(batch_prediction):
                                future.set_result(batch_prediction[i])
                            else:
                                future.set_exception(
                                    ValueError(f"Batch prediction returned fewer results than expected")
                                )
                    
                    else:
                        # Handle case where batch prediction returns something else
                        for future in futures:
                            future.set_exception(
                                ValueError(f"Unexpected batch prediction result: {batch_prediction}")
                            )
                    
                except Exception as e:
                    logger.error(f"Error making batch prediction for model {model_id}: {e}")
                    
                    # Set exception for all futures
                    for future in futures:
                        future.set_exception(e)
                
            except asyncio.CancelledError:
                logger.info(f"Batch processor for model {model_id} cancelled")
                break
                
            except Exception as e:
                logger.error(f"Error in batch processor for model {model_id}: {e}")
                await asyncio.sleep(1)
    
    def _create_cache_key(
        self,
        model_id: str,
        features: Dict,
        version: Optional[str] = None
    ) -> str:
        """
        Create a cache key for a prediction.
        
        Args:
            model_id: Model ID
            features: Features for prediction
            version: Model version
            
        Returns:
            str: Cache key
        """
        # Create key components
        key_components = [model_id]
        
        if version is not None:
            key_components.append(version)
        
        # Add features to key
        if isinstance(features, Dict):
            # Sort features by key to ensure consistent order
            sorted_features = sorted(features.items())
            
            # Add features to key components
            for key, value in sorted_features:
                key_components.append(f"{key}:{value}")
        
        # Join key components
        cache_key = "|".join(key_components)
        
        return cache_key
    
    def _get_cached_prediction(self, cache_key: str) -> Optional[Dict]:
        """
        Get a cached prediction.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Optional[Dict]: Cached prediction
        """
        # Check if prediction is in cache
        if cache_key in self.prediction_cache:
            # Get cached prediction
            cached_item = self.prediction_cache[cache_key]
            
            # Check if cached prediction is still valid
            if time.time() - cached_item["timestamp"] <= self.cache_ttl:
                return cached_item["prediction"]
            
            # Remove expired prediction from cache
            del self.prediction_cache[cache_key]
        
        return None
    
    def _cache_prediction(self, cache_key: str, prediction: Dict):
        """
        Cache a prediction.
        
        Args:
            cache_key: Cache key
            prediction: Prediction result
        """
        # Add prediction to cache
        self.prediction_cache[cache_key] = {
            "prediction": prediction,
            "timestamp": time.time()
        }
        
        # Check if we need to clean up cache
        if len(self.prediction_cache) > self.max_cache_size:
            self._cleanup_cache()
    
    def _cleanup_cache(self):
        """Clean up prediction cache."""
        # Get current time
        current_time = time.time()
        
        # Find expired items
        expired_keys = []
        
        for key, item in self.prediction_cache.items():
            if current_time - item["timestamp"] > self.cache_ttl:
                expired_keys.append(key)
        
        # Remove expired items
        for key in expired_keys:
            del self.prediction_cache[key]
        
        # If we still have too many items, remove the oldest ones
        if len(self.prediction_cache) > self.max_cache_size:
            # Sort items by timestamp
            sorted_items = sorted(
                self.prediction_cache.items(),
                key=lambda x: x[1]["timestamp"]
            )
            
            # Remove oldest items
            num_to_remove = len(self.prediction_cache) - self.max_cache_size
            
            for i in range(num_to_remove):
                del self.prediction_cache[sorted_items[i][0]]
    
    async def warmup_model(
        self,
        model_id: str,
        sample_features: Dict,
        num_warmup_runs: int = 10
    ):
        """
        Warm up a model by making multiple predictions.
        
        Args:
            model_id: Model ID
            sample_features: Sample features for prediction
            num_warmup_runs: Number of warmup runs
        """
        logger.info(f"Warming up model {model_id}...")
        
        # Make warmup predictions
        for i in range(num_warmup_runs):
            try:
                await self.model_deployment.predict(
                    model_id=model_id,
                    features=sample_features,
                    batch=False
                )
            except Exception as e:
                logger.error(f"Error during model warmup: {e}")
                break
        
        logger.info(f"Model {model_id} warmed up")
    
    async def get_serving_stats(self) -> Dict:
        """
        Get serving statistics.
        
        Returns:
            Dict: Serving statistics
        """
        # Get current time
        current_time = time.time()
        
        # Calculate cache statistics
        num_cached_items = len(self.prediction_cache)
        num_expired_items = sum(
            1 for item in self.prediction_cache.values()
            if current_time - item["timestamp"] > self.cache_ttl
        )
        
        # Calculate batch statistics
        batch_queue_sizes = {
            model_id: len(queue)
            for model_id, queue in self.batch_queue.items()
        }
        
        # Create statistics
        stats = {
            "cache": {
                "size": num_cached_items,
                "expired": num_expired_items,
                "max_size": self.max_cache_size,
                "ttl": self.cache_ttl
            },
            "batch": {
                "queue_sizes": batch_queue_sizes,
                "processors": list(self.batch_processors.keys()),
                "batch_size": self.batch_size,
                "batch_timeout": self.batch_timeout
            },
            "workers": {
                "num_workers": self.num_workers,
                "active_workers": self.thread_pool._work_queue.qsize()
            }
        }
        
        return stats
