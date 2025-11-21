#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Model Service Message Handler

This module implements the message handler for the model service,
processing messages from other services via the message bus.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Any, Union
import uuid

import numpy as np
import pandas as pd

from src.services.model.model_registry import ModelRegistry
from src.services.model.model_loader import ModelLoader
from src.services.model.model_versioning import ModelVersioning
from src.services.model.model_lifecycle import ModelLifecycle
from src.services.model.model_serving import ModelServing
from src.services.model.model_monitoring import ModelMonitoring
from src.services.model.feature_engineering import FeatureEngineering

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelMessageHandler:
    """
    Message handler for the model service.
    Processes messages from other services via the message bus.
    """

    def __init__(
        self,
        model_registry: ModelRegistry,
        model_loader: ModelLoader,
        model_versioning: ModelVersioning,
        model_lifecycle: ModelLifecycle,
        model_serving: ModelServing,
        model_monitoring: ModelMonitoring,
        feature_engineering: FeatureEngineering,
        publish_callback: callable
    ):
        """
        Initialize the model message handler.

        Args:
            model_registry: Model registry
            model_loader: Model loader
            model_versioning: Model versioning
            model_lifecycle: Model lifecycle
            model_serving: Model serving
            model_monitoring: Model monitoring
            feature_engineering: Feature engineering
            publish_callback: Callback for publishing messages
        """
        self.model_registry = model_registry
        self.model_loader = model_loader
        self.model_versioning = model_versioning
        self.model_lifecycle = model_lifecycle
        self.model_serving = model_serving
        self.model_monitoring = model_monitoring
        self.feature_engineering = feature_engineering
        self.publish_callback = publish_callback

        # Message handlers
        self.message_handlers = {
            "model.predict": self.handle_predict_request,
            "model.batch_predict": self.handle_batch_predict_request,
            "model.feature_engineering": self.handle_feature_engineering_request,
            "model.feature_selection": self.handle_feature_selection_request,
            "model.get_model_info": self.handle_get_model_info_request,
            "model.get_model_metrics": self.handle_get_model_metrics_request,
            "model.get_model_versions": self.handle_get_model_versions_request,
            "model.get_model_stage": self.handle_get_model_stage_request,
            "model.explain": self.handle_explain_request
        }

        # Metrics
        self.metrics = {
            "messages_processed": 0,
            "messages_failed": 0,
            "processing_time_ms": []
        }

    async def handle_message(self, message: Dict):
        """
        Handle a message from the message bus.

        Args:
            message: Message to handle
        """
        start_time = time.time()

        try:
            # Extract message type
            message_type = message.get("type")
            if not message_type:
                logger.warning(f"Received message without type: {message}")
                return

            # Get handler for message type
            handler = self.message_handlers.get(message_type)
            if not handler:
                logger.warning(f"No handler for message type: {message_type}")
                return

            # Handle message
            logger.debug(f"Handling message of type {message_type}")
            response = await handler(message)

            # Publish response if needed
            if response and "response_topic" in message:
                await self.publish_callback(
                    topic=message["response_topic"],
                    message={
                        "type": f"{message_type}.response",
                        "request_id": message.get("request_id"),
                        "timestamp": time.time(),
                        "data": response
                    }
                )

            # Update metrics
            self.metrics["messages_processed"] += 1
            processing_time = (time.time() - start_time) * 1000
            self.metrics["processing_time_ms"].append(processing_time)

        except Exception as e:
            logger.error(f"Error handling message: {e}")
            self.metrics["messages_failed"] += 1

            # Publish error response if needed
            if "response_topic" in message:
                await self.publish_callback(
                    topic=message["response_topic"],
                    message={
                        "type": f"{message.get('type', 'unknown')}.error",
                        "request_id": message.get("request_id"),
                        "timestamp": time.time(),
                        "error": str(e)
                    }
                )

    async def handle_predict_request(self, message: Dict) -> Dict:
        """
        Handle a prediction request.

        Args:
            message: Prediction request message

        Returns:
            Dict: Prediction result
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        features = data.get("features")
        version_id = data.get("version_id")

        if not model_id:
            raise ValueError("Missing model_id in prediction request")

        if not features:
            raise ValueError("Missing features in prediction request")

        # Make prediction
        prediction = await self.model_serving.predict(
            model_id=model_id,
            features=features,
            version_id=version_id,
            batch=False
        )

        # Update monitoring
        await self.model_monitoring.record_prediction(
            model_id=model_id,
            version_id=version_id,
            features=features,
            prediction=prediction,
            metadata={
                "source": "message_bus",
                "request_id": message.get("request_id")
            }
        )

        return {
            "model_id": model_id,
            "version_id": version_id,
            "prediction": prediction
        }

    async def handle_batch_predict_request(self, message: Dict) -> Dict:
        """
        Handle a batch prediction request.

        Args:
            message: Batch prediction request message

        Returns:
            Dict: Batch prediction result
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        features = data.get("features")
        version_id = data.get("version_id")

        if not model_id:
            raise ValueError("Missing model_id in batch prediction request")

        if not features:
            raise ValueError("Missing features in batch prediction request")

        # Make batch prediction
        predictions = await self.model_serving.predict(
            model_id=model_id,
            features=features,
            version_id=version_id,
            batch=True
        )

        # Update monitoring
        await self.model_monitoring.record_batch_prediction(
            model_id=model_id,
            version_id=version_id,
            features=features,
            predictions=predictions,
            metadata={
                "source": "message_bus",
                "request_id": message.get("request_id"),
                "batch_size": len(features)
            }
        )

        return {
            "model_id": model_id,
            "version_id": version_id,
            "predictions": predictions
        }

    async def handle_feature_engineering_request(self, message: Dict) -> Dict:
        """
        Handle a feature engineering request.

        Args:
            message: Feature engineering request message

        Returns:
            Dict: Feature engineering result
        """
        # Extract parameters
        data = message.get("data", {})
        df_data = data.get("data")
        generators = data.get("generators", [])
        params = data.get("params", {})

        if not df_data:
            raise ValueError("Missing data in feature engineering request")

        if not generators:
            raise ValueError("Missing generators in feature engineering request")

        # Convert to DataFrame if needed
        if isinstance(df_data, list):
            df = pd.DataFrame(df_data)
        elif isinstance(df_data, dict):
            df = pd.DataFrame([df_data])
        else:
            df = pd.DataFrame(df_data)

        # Generate features
        result = self.feature_engineering.generate_features(
            data=df,
            generators=generators,
            params=params
        )

        # Convert result to dict
        result_dict = result.to_dict(orient="records")

        return {
            "features": result_dict,
            "columns": result.columns.tolist()
        }

    async def handle_feature_selection_request(self, message: Dict) -> Dict:
        """
        Handle a feature selection request.

        Args:
            message: Feature selection request message

        Returns:
            Dict: Feature selection result
        """
        # Extract parameters
        data = message.get("data", {})
        df_data = data.get("data")
        target = data.get("target")
        method = data.get("method")
        params = data.get("params", {})

        if not df_data:
            raise ValueError("Missing data in feature selection request")

        if not target:
            raise ValueError("Missing target in feature selection request")

        if not method:
            raise ValueError("Missing method in feature selection request")

        # Convert to DataFrame if needed
        if isinstance(df_data, list):
            df = pd.DataFrame(df_data)
        elif isinstance(df_data, dict):
            df = pd.DataFrame([df_data])
        else:
            df = pd.DataFrame(df_data)

        # Select features
        if method in self.feature_engineering.feature_selectors:
            selector = self.feature_engineering.feature_selectors[method]
            result = selector(df, target, **params)
        else:
            raise ValueError(f"Unknown feature selection method: {method}")

        # Convert result to dict
        result_dict = result.to_dict(orient="records")

        return {
            "selected_features": result_dict,
            "columns": result.columns.tolist()
        }

    async def handle_get_model_info_request(self, message: Dict) -> Dict:
        """
        Handle a get model info request.

        Args:
            message: Get model info request message

        Returns:
            Dict: Model info
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")

        if not model_id:
            raise ValueError("Missing model_id in get model info request")

        # Get model info
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")

        return {
            "model_id": model_id,
            "model_info": model_info
        }

    async def handle_get_model_metrics_request(self, message: Dict) -> Dict:
        """
        Handle a get model metrics request.

        Args:
            message: Get model metrics request message

        Returns:
            Dict: Model metrics
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        limit = data.get("limit", 100)

        if not model_id:
            raise ValueError("Missing model_id in get model metrics request")

        # Get model metrics
        metrics = self.model_monitoring.get_model_metrics(
            model_id=model_id,
            limit=limit
        )

        return {
            "model_id": model_id,
            "metrics": metrics
        }

    async def handle_get_model_versions_request(self, message: Dict) -> Dict:
        """
        Handle a get model versions request.

        Args:
            message: Get model versions request message

        Returns:
            Dict: Model versions
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        limit = data.get("limit", 100)
        offset = data.get("offset", 0)
        sort_by = data.get("sort_by", "created_at")
        sort_order = data.get("sort_order", "desc")

        if not model_id:
            raise ValueError("Missing model_id in get model versions request")

        # Get model versions
        versions = await self.model_versioning.list_versions(
            model_id=model_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order
        )

        return {
            "model_id": model_id,
            "versions": versions
        }

    async def handle_get_model_stage_request(self, message: Dict) -> Dict:
        """
        Handle a get model stage request.

        Args:
            message: Get model stage request message

        Returns:
            Dict: Model stage
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        version_id = data.get("version_id")

        if not model_id:
            raise ValueError("Missing model_id in get model stage request")

        # Get model stage
        stage = await self.model_lifecycle.get_model_stage(
            model_id=model_id,
            version_id=version_id
        )

        return {
            "model_id": model_id,
            "version_id": version_id,
            "stage": stage
        }

    async def handle_explain_request(self, message: Dict) -> Dict:
        """
        Handle an explain request.

        Args:
            message: Explain request message

        Returns:
            Dict: Explanation result
        """
        # Extract parameters
        data = message.get("data", {})
        model_id = data.get("model_id")
        features = data.get("features")
        version_id = data.get("version_id")
        method = data.get("method", "feature_importance")
        params = data.get("params", {})

        if not model_id:
            raise ValueError("Missing model_id in explain request")

        if not features:
            raise ValueError("Missing features in explain request")

        # Get explanation
        explanation = await self.model_serving.explain(
            model_id=model_id,
            features=features,
            version_id=version_id,
            method=method,
            params=params
        )

        return {
            "model_id": model_id,
            "version_id": version_id,
            "method": method,
            "explanation": explanation
        }

    def get_metrics(self) -> Dict:
        """
        Get handler metrics.

        Returns:
            Dict: Metrics
        """
        return {
            "messages_processed": self.metrics["messages_processed"],
            "messages_failed": self.metrics["messages_failed"],
            "avg_processing_time_ms": np.mean(self.metrics["processing_time_ms"][-100:]) if self.metrics["processing_time_ms"] else 0
        }
