#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Example script demonstrating the integration between the strategy service and model service.
Shows how to use the message bus for inter-service communication.
"""

import asyncio
import json
import logging
import time
import uuid
from typing import Dict, List, Optional, Any

import numpy as np
import pandas as pd

# Add parent directory to path
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.infrastructure.message_bus import MessageBus
from services.model.model_service_client import ModelServiceClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StrategyModelIntegration:
    """
    Example class demonstrating the integration between strategy and model services.
    """

    def __init__(self):
        """Initialize the integration example."""
        self.message_bus = None
        self.model_service_client = None
        self.running = False
        self.request_responses = {}
        self.model_id = None
        self.version_id = None

    async def initialize(self):
        """Initialize the integration example."""
        logger.info("Initializing strategy-model integration example...")

        # Initialize message bus
        self.message_bus = MessageBus(
            bootstrap_servers="localhost:9092",
            client_id="strategy-model-integration-example"
        )
        await self.message_bus.start()

        # Initialize model service client
        self.model_service_client = ModelServiceClient(
            host="localhost",
            port=8506
        )
        await self.model_service_client.connect()

        # Subscribe to model prediction results
        await self.message_bus.subscribe(
            topic="model_predict_result",
            group_id="strategy-example",
            callback=self.handle_prediction_result
        )

        # Subscribe to model metrics
        await self.message_bus.subscribe(
            topic="model_metrics",
            group_id="strategy-example",
            callback=self.handle_model_metrics
        )

        self.running = True
        logger.info("Strategy-model integration example initialized successfully")

    async def stop(self):
        """Stop the integration example."""
        logger.info("Stopping strategy-model integration example...")
        self.running = False

        # Stop message bus
        if self.message_bus:
            await self.message_bus.stop()

        # Close model service client
        if self.model_service_client:
            await self.model_service_client.close()

        logger.info("Strategy-model integration example stopped successfully")

    async def handle_prediction_result(self, message: Dict):
        """
        Handle prediction result from model service.

        Args:
            message: Prediction result message
        """
        logger.info(f"Received prediction result: {message}")

        # Check if this is a response to a request we made
        request_id = message.get("request_id")
        if request_id in self.request_responses:
            self.request_responses[request_id] = message
        else:
            logger.warning(f"Received prediction result for unknown request: {request_id}")

    async def handle_model_metrics(self, message: Dict):
        """
        Handle model metrics from model service.

        Args:
            message: Model metrics message
        """
        logger.info(f"Received model metrics: {message}")

    async def get_available_models(self) -> List[Dict]:
        """
        Get available models from model service.

        Returns:
            List[Dict]: Available models
        """
        logger.info("Getting available models...")
        models = await self.model_service_client.list_models()
        logger.info(f"Found {len(models)} models")
        return models

    async def get_model_versions(self, model_id: str) -> List[Dict]:
        """
        Get versions for a model.

        Args:
            model_id: Model ID

        Returns:
            List[Dict]: Model versions
        """
        logger.info(f"Getting versions for model {model_id}...")
        versions = await self.model_service_client.list_versions(model_id)
        logger.info(f"Found {len(versions)} versions for model {model_id}")
        return versions

    async def get_model_stage(self, model_id: str, version_id: Optional[str] = None) -> str:
        """
        Get the lifecycle stage of a model.

        Args:
            model_id: Model ID
            version_id: Version ID (optional)

        Returns:
            str: Model stage
        """
        logger.info(f"Getting stage for model {model_id}...")
        stage = await self.model_service_client.get_model_stage(model_id, version_id)
        logger.info(f"Model {model_id} is in stage: {stage}")
        return stage

    async def select_production_model(self) -> Optional[Dict]:
        """
        Select a model in production stage.

        Returns:
            Optional[Dict]: Selected model or None if no production model found
        """
        logger.info("Selecting a production model...")

        # Get models in production stage
        production_models = await self.model_service_client.get_models_by_stage("production")
        
        if not production_models:
            logger.warning("No models in production stage found")
            return None

        # Select the first production model
        selected_model = production_models[0]
        logger.info(f"Selected production model: {selected_model['model_name']} ({selected_model['model_id']})")

        # Get latest version
        versions = await self.model_service_client.list_versions(selected_model['model_id'])
        if not versions:
            logger.warning(f"No versions found for model {selected_model['model_id']}")
            return None

        # Select the latest version
        selected_version = versions[0]
        logger.info(f"Selected version: {selected_version['version_name']} ({selected_version['version_id']})")

        # Store selected model and version
        self.model_id = selected_model['model_id']
        self.version_id = selected_version['version_id']

        return {
            "model": selected_model,
            "version": selected_version
        }

    async def predict_via_client(self, features: Dict) -> Dict:
        """
        Make a prediction using the model service client.

        Args:
            features: Features for prediction

        Returns:
            Dict: Prediction result
        """
        logger.info("Making prediction via client...")
        
        if not self.model_id:
            raise ValueError("No model selected. Call select_production_model first.")

        # Make prediction
        prediction = await self.model_service_client.predict(
            model_id=self.model_id,
            features=features,
            version_id=self.version_id
        )

        logger.info(f"Prediction result: {prediction}")
        return prediction

    async def predict_via_message_bus(self, features: Dict) -> Dict:
        """
        Make a prediction using the message bus.

        Args:
            features: Features for prediction

        Returns:
            Dict: Prediction result
        """
        logger.info("Making prediction via message bus...")
        
        if not self.model_id:
            raise ValueError("No model selected. Call select_production_model first.")

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Register for response
        self.request_responses[request_id] = None

        # Publish prediction request
        await self.message_bus.publish(
            topic="model_predict",
            message={
                "request_id": request_id,
                "model_id": self.model_id,
                "version_id": self.version_id,
                "features": features,
                "batch": False
            }
        )

        # Wait for response
        for _ in range(10):
            if self.request_responses[request_id]:
                response = self.request_responses[request_id]
                del self.request_responses[request_id]
                logger.info(f"Received prediction response: {response}")
                return response
            await asyncio.sleep(0.1)

        # Timeout
        del self.request_responses[request_id]
        raise TimeoutError("Prediction request timed out")

    async def feature_engineering_via_message_bus(self, data: Dict, generators: List[str]) -> Dict:
        """
        Perform feature engineering using the message bus.

        Args:
            data: Input data
            generators: List of feature generators to apply

        Returns:
            Dict: Feature engineering result
        """
        logger.info("Performing feature engineering via message bus...")

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Register for response
        self.request_responses[request_id] = None

        # Publish feature engineering request
        await self.message_bus.publish(
            topic="model_service",
            message={
                "type": "model.feature_engineering",
                "request_id": request_id,
                "response_topic": "model_predict_result",
                "data": {
                    "data": data,
                    "generators": generators,
                    "params": {}
                }
            }
        )

        # Wait for response
        for _ in range(10):
            if self.request_responses[request_id]:
                response = self.request_responses[request_id]
                del self.request_responses[request_id]
                logger.info(f"Received feature engineering response: {response}")
                return response
            await asyncio.sleep(0.1)

        # Timeout
        del self.request_responses[request_id]
        raise TimeoutError("Feature engineering request timed out")

    async def explain_prediction_via_message_bus(self, features: Dict) -> Dict:
        """
        Explain a prediction using the message bus.

        Args:
            features: Features for prediction

        Returns:
            Dict: Explanation result
        """
        logger.info("Explaining prediction via message bus...")
        
        if not self.model_id:
            raise ValueError("No model selected. Call select_production_model first.")

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Register for response
        self.request_responses[request_id] = None

        # Publish explanation request
        await self.message_bus.publish(
            topic="model_service",
            message={
                "type": "model.explain",
                "request_id": request_id,
                "response_topic": "model_predict_result",
                "data": {
                    "model_id": self.model_id,
                    "version_id": self.version_id,
                    "features": features,
                    "method": "feature_importance"
                }
            }
        )

        # Wait for response
        for _ in range(10):
            if self.request_responses[request_id]:
                response = self.request_responses[request_id]
                del self.request_responses[request_id]
                logger.info(f"Received explanation response: {response}")
                return response
            await asyncio.sleep(0.1)

        # Timeout
        del self.request_responses[request_id]
        raise TimeoutError("Explanation request timed out")

    async def get_model_versions_via_message_bus(self, model_id: str) -> Dict:
        """
        Get model versions using the message bus.

        Args:
            model_id: Model ID

        Returns:
            Dict: Model versions
        """
        logger.info(f"Getting versions for model {model_id} via message bus...")

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Register for response
        self.request_responses[request_id] = None

        # Publish get versions request
        await self.message_bus.publish(
            topic="model_service",
            message={
                "type": "model.get_model_versions",
                "request_id": request_id,
                "response_topic": "model_predict_result",
                "data": {
                    "model_id": model_id,
                    "limit": 100,
                    "offset": 0,
                    "sort_by": "created_at",
                    "sort_order": "desc"
                }
            }
        )

        # Wait for response
        for _ in range(10):
            if self.request_responses[request_id]:
                response = self.request_responses[request_id]
                del self.request_responses[request_id]
                logger.info(f"Received versions response: {response}")
                return response
            await asyncio.sleep(0.1)

        # Timeout
        del self.request_responses[request_id]
        raise TimeoutError("Get versions request timed out")


async def run_example():
    """Run the integration example."""
    # Create integration example
    integration = StrategyModelIntegration()
    
    try:
        # Initialize
        await integration.initialize()
        
        # Get available models
        models = await integration.get_available_models()
        
        if not models:
            logger.error("No models available. Please register at least one model.")
            return
        
        # Select a production model
        selected = await integration.select_production_model()
        
        if not selected:
            # If no production model, use the first available model
            model_id = models[0]["id"]
            logger.info(f"No production model found. Using model: {model_id}")
            integration.model_id = model_id
            
            # Get versions for the model
            versions = await integration.get_model_versions(model_id)
            
            if versions:
                integration.version_id = versions[0]["version_id"]
        
        # Generate sample features
        features = {
            "open": 50000.0,
            "high": 51000.0,
            "low": 49500.0,
            "close": 50500.0,
            "volume": 1000.0,
            "timestamp": time.time()
        }
        
        # Make prediction via client
        try:
            prediction = await integration.predict_via_client(features)
            logger.info(f"Prediction via client: {prediction}")
        except Exception as e:
            logger.error(f"Error making prediction via client: {e}")
        
        # Make prediction via message bus
        try:
            prediction = await integration.predict_via_message_bus(features)
            logger.info(f"Prediction via message bus: {prediction}")
        except Exception as e:
            logger.error(f"Error making prediction via message bus: {e}")
        
        # Perform feature engineering
        try:
            # Create sample data
            data = pd.DataFrame([
                {"open": 50000.0, "high": 51000.0, "low": 49500.0, "close": 50500.0, "volume": 1000.0},
                {"open": 50500.0, "high": 51500.0, "low": 50000.0, "close": 51000.0, "volume": 1200.0},
                {"open": 51000.0, "high": 52000.0, "low": 50800.0, "close": 51800.0, "volume": 1500.0},
                {"open": 51800.0, "high": 52500.0, "low": 51500.0, "close": 52000.0, "volume": 1300.0},
                {"open": 52000.0, "high": 52800.0, "low": 51800.0, "close": 52500.0, "volume": 1400.0}
            ]).to_dict(orient="records")
            
            # Define feature generators
            generators = ["add_moving_averages", "add_rsi", "add_bollinger_bands"]
            
            # Perform feature engineering
            result = await integration.feature_engineering_via_message_bus(data, generators)
            logger.info(f"Feature engineering result: {result}")
        except Exception as e:
            logger.error(f"Error performing feature engineering: {e}")
        
        # Explain prediction
        try:
            explanation = await integration.explain_prediction_via_message_bus(features)
            logger.info(f"Explanation: {explanation}")
        except Exception as e:
            logger.error(f"Error explaining prediction: {e}")
        
        # Get model versions via message bus
        try:
            if integration.model_id:
                versions = await integration.get_model_versions_via_message_bus(integration.model_id)
                logger.info(f"Model versions: {versions}")
        except Exception as e:
            logger.error(f"Error getting model versions: {e}")
        
        # Wait for a moment to receive any pending messages
        await asyncio.sleep(2)
        
    except Exception as e:
        logger.error(f"Error in integration example: {e}")
    finally:
        # Stop integration example
        await integration.stop()


if __name__ == "__main__":
    asyncio.run(run_example())
