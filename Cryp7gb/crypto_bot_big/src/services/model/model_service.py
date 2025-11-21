"""
Model Service for Institutional Crypto Trading System

This module implements a microservice for managing and serving machine learning models
for cryptocurrency trading.
"""

import asyncio
import json
import logging
import os
import sys
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import JSONResponse

# Apply event loop patch for Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    logging.info("Applied Windows event loop patch (SelectorEventLoop)")

from src.infrastructure.microservice import Microservice
from src.infrastructure.config import get_config
from src.services.model.model_registry_memory import InMemoryModelRegistry
from src.services.model.model_loader import ModelLoader
from src.services.model.model_trainer import ModelTrainer
from src.services.model.model_strategy_integration import ModelStrategyIntegration
from src.services.model.model_ensemble import ModelEnsemble
from src.services.model.model_monitoring import ModelMonitoring
from src.services.model.model_backtesting import ModelBacktesting
from src.services.model.model_service_client import ModelServiceClient
from src.services.model.feature_engineering import FeatureEngineering
from src.services.model.model_deployment import ModelDeployment
from src.services.model.model_serving import ModelServing
from src.services.model.model_explainability import ModelExplainability
from src.services.model.explainability_visualization import ExplainabilityVisualization
from src.services.model.model_versioning import ModelVersioning
from src.services.model.model_lifecycle import ModelLifecycle
from src.services.model.model_message_handler import ModelMessageHandler
from src.services.model.model_validation import ModelValidator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelService(Microservice):
    """
    Model service for managing and serving machine learning models.
    Handles model loading, inference, training, and evaluation.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8506,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the model service.

        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="model",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )

        # Model state
        self.model_registry = None
        self.model_loader = None
        self.model_trainer = None
        self.model_strategy_integration = None
        self.model_ensemble = None
        self.model_monitoring = None
        self.model_backtesting = None
        self.feature_engineering = None
        self.model_deployment = None
        self.model_serving = None
        self.model_explainability = None
        self.explainability_visualization = None
        self.model_versioning = None
        self.model_lifecycle = None
        self.model_validator = None
        self.message_handler = None
        self.active_models = {}
        self.model_metrics = {}
        self.inference_count = 0

        # Validation settings
        self.validate_models = True

        # GPU settings
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.gpu_enabled = torch.cuda.is_available()
        self.gpu_memory_limit = 0

        # Batch settings
        self.batch_size = 64
        self.update_interval_s = 3600

        # Background tasks
        self.model_update_tasks = []

        # Set up API routes
        self.setup_api_routes()

    def setup_api_routes(self):
        """Set up API routes for the model service."""
        router = APIRouter(prefix="/models", tags=["Models"])

        @router.get("/")
        async def get_models():
            """Get available models."""
            models = await self.model_registry.list_models()
            return {"models": models}

        @router.get("/{model_id}")
        async def get_model(model_id: str):
            """Get model details."""
            model_info = await self.model_registry.get_model(model_id)
            if not model_info:
                raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")

            return model_info

        @router.post("/predict")
        async def predict(
            model_id: str = Form(...),
            features: str = Form(...),
            batch: bool = Form(False)
        ):
            """
            Make predictions with a model.

            Args:
                model_id: Model ID
                features: JSON string of features
                batch: Whether to process as a batch
            """
            try:
                # Parse features
                features_data = json.loads(features)

                # Make prediction
                prediction = await self.predict(model_id, features_data, batch)

                return {"prediction": prediction}

            except Exception as e:
                logger.error(f"Error making prediction: {e}")
                raise HTTPException(status_code=500, detail=f"Error making prediction: {str(e)}")

        @router.post("/upload")
        async def upload_model(
            model_file: UploadFile = File(...),
            model_type: str = Form(...),
            model_name: str = Form(...),
            description: str = Form(None),
            metadata: str = Form("{}")
        ):
            """
            Upload a new model.

            Args:
                model_file: Model file
                model_type: Model type (e.g., pytorch, tensorflow, sklearn)
                model_name: Model name
                description: Model description
                metadata: JSON string of metadata
            """
            try:
                # Read model file
                model_data = await model_file.read()

                # Parse metadata
                metadata_dict = json.loads(metadata)

                # Register model
                model_id = await self.model_registry.register_model(
                    model_name=model_name,
                    model_type=model_type,
                    description=description,
                    metadata=metadata_dict,
                    model_data=model_data
                )

                return {"model_id": model_id, "message": "Model uploaded successfully"}

            except Exception as e:
                logger.error(f"Error uploading model: {e}")
                raise HTTPException(status_code=500, detail=f"Error uploading model: {str(e)}")

        @router.post("/train")
        async def train_model(
            model_type: str = Form(...),
            model_name: str = Form(...),
            dataset_id: str = Form(...),
            hyperparameters: str = Form("{}"),
            description: str = Form(None)
        ):
            """
            Train a new model.

            Args:
                model_type: Model type (e.g., pytorch, tensorflow, sklearn)
                model_name: Model name
                dataset_id: Dataset ID
                hyperparameters: JSON string of hyperparameters
                description: Model description
            """
            try:
                # Parse hyperparameters
                hyperparameters_dict = json.loads(hyperparameters)

                # Start training job
                job_id = await self.model_trainer.train_model(
                    model_type=model_type,
                    model_name=model_name,
                    dataset_id=dataset_id,
                    hyperparameters=hyperparameters_dict,
                    description=description
                )

                return {"job_id": job_id, "message": "Training job started"}

            except Exception as e:
                logger.error(f"Error starting training job: {e}")
                raise HTTPException(status_code=500, detail=f"Error starting training job: {str(e)}")

        @router.get("/training/{job_id}")
        async def get_training_job(job_id: str):
            """Get training job status."""
            job_info = await self.model_trainer.get_training_job(job_id)
            if not job_info:
                raise HTTPException(status_code=404, detail=f"Training job not found: {job_id}")

            return job_info

        @router.post("/evaluate")
        async def evaluate_model(
            model_id: str = Form(...),
            dataset_id: str = Form(...)
        ):
            """
            Evaluate a model on a dataset.

            Args:
                model_id: Model ID
                dataset_id: Dataset ID
            """
            try:
                # Start evaluation job
                job_id = await self.model_trainer.evaluate_model(
                    model_id=model_id,
                    dataset_id=dataset_id
                )

                return {"job_id": job_id, "message": "Evaluation job started"}

            except Exception as e:
                logger.error(f"Error starting evaluation job: {e}")
                raise HTTPException(status_code=500, detail=f"Error starting evaluation job: {str(e)}")

        # Ensemble endpoints
        @router.post("/ensemble/predict")
        async def ensemble_predict(
            model_ids: str = Form(...),
            features: str = Form(...),
            weights: Optional[str] = Form(None),
            ensemble_type: str = Form("average"),
            batch: bool = Form(False)
        ):
            """
            Make predictions with an ensemble of models.

            Args:
                model_ids: Comma-separated list of model IDs
                features: JSON string of features
                weights: JSON string of weights (optional)
                ensemble_type: Type of ensemble (average, weighted_average, voting, etc.)
                batch: Whether to process as a batch
            """
            try:
                # Parse inputs
                model_id_list = model_ids.split(",")
                features_data = json.loads(features)
                weights_data = json.loads(weights) if weights else None

                # Make ensemble prediction
                prediction = await self.model_ensemble.predict(
                    model_ids=model_id_list,
                    features=features_data,
                    weights=weights_data,
                    batch=batch
                )

                return {"prediction": prediction}

            except Exception as e:
                logger.error(f"Error making ensemble prediction: {e}")
                raise HTTPException(status_code=500, detail=f"Error making ensemble prediction: {str(e)}")

        # Backtesting endpoints
        @router.post("/backtest")
        async def backtest_model(
            model_id: str = Form(...),
            symbol: str = Form(...),
            timeframe: str = Form(...),
            start_time: Optional[str] = Form(None),
            end_time: Optional[str] = Form(None),
            prediction_horizon: int = Form(1),
            strategy_params: Optional[str] = Form("{}")
        ):
            """
            Backtest a model on historical data.

            Args:
                model_id: Model ID
                symbol: Trading symbol
                timeframe: Timeframe
                start_time: Start time (ISO format)
                end_time: End time (ISO format)
                prediction_horizon: Number of periods to predict ahead
                strategy_params: JSON string of strategy parameters
            """
            try:
                # Parse strategy parameters
                strategy_params_dict = json.loads(strategy_params)

                # Run backtest
                result = await self.model_backtesting.backtest_model(
                    model_id=model_id,
                    symbol=symbol,
                    timeframe=timeframe,
                    start_time=start_time,
                    end_time=end_time,
                    prediction_horizon=prediction_horizon,
                    strategy_params=strategy_params_dict
                )

                return result

            except Exception as e:
                logger.error(f"Error running backtest: {e}")
                raise HTTPException(status_code=500, detail=f"Error running backtest: {str(e)}")

        @router.post("/backtest/compare")
        async def compare_models(
            model_ids: str = Form(...),
            symbol: str = Form(...),
            timeframe: str = Form(...),
            start_time: Optional[str] = Form(None),
            end_time: Optional[str] = Form(None),
            prediction_horizon: int = Form(1),
            strategy_params: Optional[str] = Form("{}")
        ):
            """
            Compare multiple models on the same dataset.

            Args:
                model_ids: Comma-separated list of model IDs
                symbol: Trading symbol
                timeframe: Timeframe
                start_time: Start time (ISO format)
                end_time: End time (ISO format)
                prediction_horizon: Number of periods to predict ahead
                strategy_params: JSON string of strategy parameters
            """
            try:
                # Parse inputs
                model_id_list = model_ids.split(",")
                strategy_params_dict = json.loads(strategy_params)

                # Compare models
                result = await self.model_backtesting.compare_models(
                    model_ids=model_id_list,
                    symbol=symbol,
                    timeframe=timeframe,
                    start_time=start_time,
                    end_time=end_time,
                    prediction_horizon=prediction_horizon,
                    strategy_params=strategy_params_dict
                )

                return result

            except Exception as e:
                logger.error(f"Error comparing models: {e}")
                raise HTTPException(status_code=500, detail=f"Error comparing models: {str(e)}")

        # Monitoring endpoints
        @router.get("/monitoring/alerts")
        async def get_alerts(
            model_id: Optional[str] = Query(None),
            alert_type: Optional[str] = Query(None),
            severity: Optional[str] = Query(None),
            limit: int = Query(100)
        ):
            """
            Get monitoring alerts.

            Args:
                model_id: Filter by model ID
                alert_type: Filter by alert type
                severity: Filter by severity
                limit: Maximum number of alerts to return
            """
            try:
                alerts = self.model_monitoring.get_alerts(
                    model_id=model_id,
                    alert_type=alert_type,
                    severity=severity,
                    limit=limit
                )

                return {"alerts": alerts}

            except Exception as e:
                logger.error(f"Error getting alerts: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting alerts: {str(e)}")

        @router.get("/monitoring/logs/{model_id}")
        async def get_prediction_logs(
            model_id: str,
            limit: int = Query(100)
        ):
            """
            Get prediction logs for a model.

            Args:
                model_id: Model ID
                limit: Maximum number of logs to return
            """
            try:
                logs = self.model_monitoring.get_prediction_logs(
                    model_id=model_id,
                    limit=limit
                )

                return {"logs": logs}

            except Exception as e:
                logger.error(f"Error getting prediction logs: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting prediction logs: {str(e)}")

        @router.get("/monitoring/metrics/{model_id}")
        async def get_model_metrics(
            model_id: str,
            limit: int = Query(100)
        ):
            """
            Get metrics for a model.

            Args:
                model_id: Model ID
                limit: Maximum number of metrics to return
            """
            try:
                metrics = self.model_monitoring.get_model_metrics(
                    model_id=model_id,
                    limit=limit
                )

                return {"metrics": metrics}

            except Exception as e:
                logger.error(f"Error getting model metrics: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting model metrics: {str(e)}")

        # Feature engineering endpoints
        @router.post("/features/generate")
        async def generate_features(
            data: str = Form(...),
            generators: str = Form(...),
            params: Optional[str] = Form("{}")
        ):
            """
            Generate features for data.

            Args:
                data: JSON string of data
                generators: Comma-separated list of feature generators
                params: JSON string of parameters for generators
            """
            try:
                # Parse inputs
                data_dict = json.loads(data)
                generator_list = generators.split(",")
                params_dict = json.loads(params) if params else {}

                # Convert to DataFrame
                df = pd.DataFrame(data_dict)

                # Generate features
                result = self.feature_engineering.generate_features(
                    data=df,
                    generators=generator_list,
                    params=params_dict
                )

                # Convert to dict
                result_dict = result.to_dict(orient="records")

                return {"features": result_dict}

            except Exception as e:
                logger.error(f"Error generating features: {e}")
                raise HTTPException(status_code=500, detail=f"Error generating features: {str(e)}")

        @router.post("/features/select")
        async def select_features(
            data: str = Form(...),
            target: str = Form(...),
            method: str = Form("correlation"),
            params: Optional[str] = Form("{}")
        ):
            """
            Select features from src.data.

            Args:
                data: JSON string of data
                target: Target column name
                method: Feature selection method
                params: JSON string of parameters for feature selection
            """
            try:
                # Parse inputs
                data_dict = json.loads(data)
                params_dict = json.loads(params) if params else {}

                # Convert to DataFrame
                df = pd.DataFrame(data_dict)

                # Select features
                if method in self.feature_engineering.feature_selectors:
                    selector = self.feature_engineering.feature_selectors[method]
                    result = selector(df, target, **params_dict)
                else:
                    raise ValueError(f"Unknown feature selection method: {method}")

                # Convert to dict
                result_dict = result.to_dict(orient="records")

                return {"selected_features": result_dict, "columns": result.columns.tolist()}

            except Exception as e:
                logger.error(f"Error selecting features: {e}")
                raise HTTPException(status_code=500, detail=f"Error selecting features: {str(e)}")

        @router.post("/features/preprocess")
        async def preprocess_data(
            data: str = Form(...),
            steps: str = Form(...),
            params: Optional[str] = Form("{}")
        ):
            """
            Preprocess data.

            Args:
                data: JSON string of data
                steps: Comma-separated list of preprocessing steps
                params: JSON string of parameters for preprocessing
            """
            try:
                # Parse inputs
                data_dict = json.loads(data)
                step_list = steps.split(",")
                params_dict = json.loads(params) if params else {}

                # Convert to DataFrame
                df = pd.DataFrame(data_dict)

                # Preprocess data
                result = self.feature_engineering.preprocess_data(
                    data=df,
                    preprocessing_steps=step_list,
                    params=params_dict
                )

                # Convert to dict
                result_dict = result.to_dict(orient="records")

                return {"preprocessed_data": result_dict}

            except Exception as e:
                logger.error(f"Error preprocessing data: {e}")
                raise HTTPException(status_code=500, detail=f"Error preprocessing data: {str(e)}")

        # Deployment endpoints
        @router.post("/deploy")
        async def deploy_model(
            model_id: str = Form(...),
            version: Optional[str] = Form(None),
            metadata: Optional[str] = Form("{}")
        ):
            """
            Deploy a model.

            Args:
                model_id: Model ID
                version: Model version (if None, use latest)
                metadata: JSON string of deployment metadata
            """
            try:
                # Parse metadata
                metadata_dict = json.loads(metadata) if metadata else {}

                # Deploy model
                deployment_info = await self.model_deployment.deploy_model(
                    model_id=model_id,
                    version=version,
                    metadata=metadata_dict
                )

                return deployment_info

            except Exception as e:
                logger.error(f"Error deploying model: {e}")
                raise HTTPException(status_code=500, detail=f"Error deploying model: {str(e)}")

        @router.post("/undeploy")
        async def undeploy_model(
            model_id: str = Form(...)
        ):
            """
            Undeploy a model.

            Args:
                model_id: Model ID
            """
            try:
                # Undeploy model
                deployment_info = await self.model_deployment.undeploy_model(
                    model_id=model_id
                )

                return deployment_info

            except Exception as e:
                logger.error(f"Error undeploying model: {e}")
                raise HTTPException(status_code=500, detail=f"Error undeploying model: {str(e)}")

        @router.get("/deployments")
        async def list_deployments():
            """
            List all deployments.
            """
            try:
                # List deployments
                deployments = await self.model_deployment.list_deployments()

                return {"deployments": deployments}

            except Exception as e:
                logger.error(f"Error listing deployments: {e}")
                raise HTTPException(status_code=500, detail=f"Error listing deployments: {str(e)}")

        @router.get("/deployments/{model_id}")
        async def get_deployment(
            model_id: str
        ):
            """
            Get deployment information.

            Args:
                model_id: Model ID
            """
            try:
                # Get deployment
                deployment = await self.model_deployment.get_deployment(
                    model_id=model_id
                )

                if not deployment:
                    raise HTTPException(status_code=404, detail=f"Deployment not found: {model_id}")

                return deployment

            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting deployment: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting deployment: {str(e)}")

        @router.post("/export")
        async def export_model(
            model_id: str = Form(...),
            export_format: str = Form("onnx"),
            version: Optional[str] = Form(None)
        ):
            """
            Export a model to a specific format.

            Args:
                model_id: Model ID
                export_format: Export format (onnx, torchscript, pickle)
                version: Model version (if None, use latest)
            """
            try:
                # Export model
                model_path = await self.model_deployment.export_model(
                    model_id=model_id,
                    export_format=export_format,
                    version=version
                )

                return {"model_path": model_path}

            except Exception as e:
                logger.error(f"Error exporting model: {e}")
                raise HTTPException(status_code=500, detail=f"Error exporting model: {str(e)}")

        @router.post("/bundle")
        async def create_model_bundle(
            model_id: str = Form(...),
            version: Optional[str] = Form(None),
            include_data: bool = Form(False)
        ):
            """
            Create a model bundle for deployment.

            Args:
                model_id: Model ID
                version: Model version (if None, use latest)
                include_data: Whether to include training data
            """
            try:
                # Create model bundle
                bundle_path = await self.model_deployment.create_model_bundle(
                    model_id=model_id,
                    version=version,
                    include_data=include_data
                )

                return {"bundle_path": bundle_path}

            except Exception as e:
                logger.error(f"Error creating model bundle: {e}")
                raise HTTPException(status_code=500, detail=f"Error creating model bundle: {str(e)}")

        # Serving endpoints
        @router.post("/serve/predict")
        async def serve_predict(
            model_id: str = Form(...),
            features: str = Form(...),
            version: Optional[str] = Form(None),
            use_cache: bool = Form(True),
            batch: bool = Form(False)
        ):
            """
            Make predictions with a model using the serving layer.

            Args:
                model_id: Model ID
                features: JSON string of features
                version: Model version (if None, use latest)
                use_cache: Whether to use prediction cache
                batch: Whether to process as a batch
            """
            try:
                # Parse features
                features_data = json.loads(features)

                # Make prediction
                prediction = await self.model_serving.predict(
                    model_id=model_id,
                    features=features_data,
                    version=version,
                    use_cache=use_cache,
                    batch=batch
                )

                return {"prediction": prediction}

            except Exception as e:
                logger.error(f"Error making prediction: {e}")
                raise HTTPException(status_code=500, detail=f"Error making prediction: {str(e)}")

        @router.post("/serve/predict_multiple")
        async def serve_predict_multiple(
            predictions: str = Form(...),
            timeout: Optional[float] = Form(None)
        ):
            """
            Make multiple predictions in parallel.

            Args:
                predictions: JSON string of prediction requests
                timeout: Timeout for predictions in seconds
            """
            try:
                # Parse prediction requests
                predictions_data = json.loads(predictions)

                # Make predictions
                results = await self.model_serving.predict_multiple(
                    predictions=predictions_data,
                    timeout=timeout
                )

                return {"results": results}

            except Exception as e:
                logger.error(f"Error making multiple predictions: {e}")
                raise HTTPException(status_code=500, detail=f"Error making multiple predictions: {str(e)}")

        @router.post("/serve/batch_processor")
        async def register_batch_processor(
            model_id: str = Form(...),
            batch_size: Optional[int] = Form(None),
            batch_timeout: Optional[float] = Form(None)
        ):
            """
            Register a batch processor for a model.

            Args:
                model_id: Model ID
                batch_size: Batch size
                batch_timeout: Batch timeout in seconds
            """
            try:
                # Register batch processor
                await self.model_serving.register_batch_processor(
                    model_id=model_id,
                    batch_size=batch_size,
                    batch_timeout=batch_timeout
                )

                return {"message": f"Batch processor registered for model {model_id}"}

            except Exception as e:
                logger.error(f"Error registering batch processor: {e}")
                raise HTTPException(status_code=500, detail=f"Error registering batch processor: {str(e)}")

        @router.post("/serve/warmup")
        async def warmup_model(
            model_id: str = Form(...),
            sample_features: str = Form(...),
            num_warmup_runs: int = Form(10)
        ):
            """
            Warm up a model by making multiple predictions.

            Args:
                model_id: Model ID
                sample_features: JSON string of sample features
                num_warmup_runs: Number of warmup runs
            """
            try:
                # Parse sample features
                sample_features_data = json.loads(sample_features)

                # Warm up model
                await self.model_serving.warmup_model(
                    model_id=model_id,
                    sample_features=sample_features_data,
                    num_warmup_runs=num_warmup_runs
                )

                return {"message": f"Model {model_id} warmed up"}

            except Exception as e:
                logger.error(f"Error warming up model: {e}")
                raise HTTPException(status_code=500, detail=f"Error warming up model: {str(e)}")

        @router.get("/serve/stats")
        async def get_serving_stats():
            """
            Get serving statistics.
            """
            try:
                # Get serving statistics
                stats = await self.model_serving.get_serving_stats()

                return stats

            except Exception as e:
                logger.error(f"Error getting serving statistics: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting serving statistics: {str(e)}")

        # Explainability endpoints
        @router.post("/explain")
        async def explain_model(
            model_id: str = Form(...),
            features: str = Form(...),
            method: str = Form("feature_importance"),
            params: Optional[str] = Form("{}")
        ):
            """
            Explain a model prediction.

            Args:
                model_id: Model ID
                features: JSON string of features
                method: Explainability method
                params: JSON string of parameters for the explainability method
            """
            try:
                # Parse inputs
                features_data = json.loads(features)
                params_dict = json.loads(params) if params else {}

                # Explain prediction
                explanation = await self.model_explainability.explain(
                    model_id=model_id,
                    features=features_data,
                    method=method,
                    params=params_dict
                )

                return explanation

            except Exception as e:
                logger.error(f"Error explaining prediction: {e}")
                raise HTTPException(status_code=500, detail=f"Error explaining prediction: {str(e)}")

        @router.get("/explain/methods/{model_id}")
        async def get_supported_methods(
            model_id: str
        ):
            """
            Get supported explainability methods for a model.

            Args:
                model_id: Model ID
            """
            try:
                # Get supported methods
                methods = await self.model_explainability.get_supported_methods(
                    model_id=model_id
                )

                return {"methods": methods}

            except Exception as e:
                logger.error(f"Error getting supported methods: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting supported methods: {str(e)}")

        @router.post("/explain/report")
        async def generate_explanation_report(
            model_id: str = Form(...),
            features: str = Form(...),
            methods: Optional[str] = Form(None),
            params: Optional[str] = Form("{}")
        ):
            """
            Generate a comprehensive explanation report.

            Args:
                model_id: Model ID
                features: JSON string of features
                methods: Comma-separated list of explainability methods
                params: JSON string of parameters for the explainability methods
            """
            try:
                # Parse inputs
                features_data = json.loads(features)
                methods_list = methods.split(",") if methods else None
                params_dict = json.loads(params) if params else {}

                # Generate explanation report
                report = await self.model_explainability.generate_explanation_report(
                    model_id=model_id,
                    features=features_data,
                    methods=methods_list,
                    params=params_dict
                )

                return report

            except Exception as e:
                logger.error(f"Error generating explanation report: {e}")
                raise HTTPException(status_code=500, detail=f"Error generating explanation report: {str(e)}")

        @router.post("/explain/visualize")
        async def visualize_explanation(
            explanation: str = Form(...),
            method: str = Form(...),
            plot_type: Optional[str] = Form(None),
            top_n: int = Form(10),
            title: Optional[str] = Form(None)
        ):
            """
            Visualize an explanation.

            Args:
                explanation: JSON string of explanation
                method: Explainability method
                plot_type: Type of plot (for SHAP: 'bar', 'beeswarm', 'waterfall')
                top_n: Number of top features to show
                title: Plot title
            """
            try:
                # Parse inputs
                explanation_data = json.loads(explanation)

                # Visualize explanation
                if method == "feature_importance":
                    visualization = self.explainability_visualization.visualize_feature_importance(
                        explanation=explanation_data,
                        top_n=top_n,
                        title=title
                    )
                elif method == "shap":
                    visualization = self.explainability_visualization.visualize_shap(
                        explanation=explanation_data,
                        plot_type=plot_type or "bar",
                        top_n=top_n,
                        title=title
                    )
                elif method == "lime":
                    visualization = self.explainability_visualization.visualize_lime(
                        explanation=explanation_data,
                        instance_idx=0,  # Default to first instance
                        top_n=top_n,
                        title=title
                    )
                elif method == "integrated_gradients":
                    visualization = self.explainability_visualization.visualize_integrated_gradients(
                        explanation=explanation_data,
                        instance_idx=0,  # Default to first instance
                        top_n=top_n,
                        title=title
                    )
                else:
                    raise ValueError(f"Unsupported visualization method: {method}")

                return {"visualization": visualization}

            except Exception as e:
                logger.error(f"Error visualizing explanation: {e}")
                raise HTTPException(status_code=500, detail=f"Error visualizing explanation: {str(e)}")

        @router.post("/explain/visualize_report")
        async def visualize_explanation_report(
            report: str = Form(...),
            top_n: int = Form(10),
            include_methods: Optional[str] = Form(None)
        ):
            """
            Visualize a comprehensive explanation report.

            Args:
                report: JSON string of explanation report
                top_n: Number of top features to show
                include_methods: Comma-separated list of methods to include in visualization
            """
            try:
                # Parse inputs
                report_data = json.loads(report)
                include_methods_list = include_methods.split(",") if include_methods else None

                # Visualize explanation report
                visualizations = self.explainability_visualization.visualize_explanation_report(
                    report=report_data,
                    top_n=top_n,
                    include_methods=include_methods_list
                )

                return {"visualizations": visualizations}

            except Exception as e:
                logger.error(f"Error visualizing explanation report: {e}")
                raise HTTPException(status_code=500, detail=f"Error visualizing explanation report: {str(e)}")

        # Versioning endpoints
        @router.post("/versions/create")
        async def create_version(
            model_id: str = Form(...),
            version_name: Optional[str] = Form(None),
            description: Optional[str] = Form(None),
            tags: Optional[str] = Form(None),
            metadata: Optional[str] = Form("{}")
        ):
            """
            Create a new version of a model.

            Args:
                model_id: Model ID
                version_name: Version name (if None, generate automatically)
                description: Version description
                tags: Comma-separated list of tags
                metadata: JSON string of version metadata
            """
            try:
                # Parse inputs
                tags_list = tags.split(",") if tags else []
                metadata_dict = json.loads(metadata) if metadata else {}

                # Create version
                version_info = await self.model_versioning.create_version(
                    model_id=model_id,
                    version_name=version_name,
                    description=description,
                    tags=tags_list,
                    metadata=metadata_dict
                )

                return version_info

            except Exception as e:
                logger.error(f"Error creating version: {e}")
                raise HTTPException(status_code=500, detail=f"Error creating version: {str(e)}")

        @router.get("/versions/{model_id}")
        async def list_versions(
            model_id: str,
            limit: int = Query(100),
            offset: int = Query(0),
            sort_by: str = Query("created_at"),
            sort_order: str = Query("desc")
        ):
            """
            List versions for a model.

            Args:
                model_id: Model ID
                limit: Maximum number of versions to return
                offset: Offset for pagination
                sort_by: Field to sort by
                sort_order: Sort order (asc or desc)
            """
            try:
                # List versions
                versions = await self.model_versioning.list_versions(
                    model_id=model_id,
                    limit=limit,
                    offset=offset,
                    sort_by=sort_by,
                    sort_order=sort_order
                )

                return {"versions": versions}

            except Exception as e:
                logger.error(f"Error listing versions: {e}")
                raise HTTPException(status_code=500, detail=f"Error listing versions: {str(e)}")

        @router.get("/versions/{model_id}/{version_id}")
        async def get_version(
            model_id: str,
            version_id: str
        ):
            """
            Get version information.

            Args:
                model_id: Model ID
                version_id: Version ID
            """
            try:
                # Get version
                version_info = await self.model_versioning.get_version(
                    model_id=model_id,
                    version_id=version_id
                )

                if not version_info:
                    raise HTTPException(status_code=404, detail=f"Version not found: {version_id}")

                return version_info

            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error getting version: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting version: {str(e)}")

        @router.post("/versions/tag")
        async def tag_version(
            model_id: str = Form(...),
            version_id: str = Form(...),
            tag: str = Form(...)
        ):
            """
            Tag a version.

            Args:
                model_id: Model ID
                version_id: Version ID
                tag: Tag name
            """
            try:
                # Tag version
                version_info = await self.model_versioning.tag_version(
                    model_id=model_id,
                    version_id=version_id,
                    tag=tag
                )

                return version_info

            except Exception as e:
                logger.error(f"Error tagging version: {e}")
                raise HTTPException(status_code=500, detail=f"Error tagging version: {str(e)}")

        @router.post("/versions/compare")
        async def compare_versions(
            model_id: str = Form(...),
            version_id_1: str = Form(...),
            version_id_2: str = Form(...)
        ):
            """
            Compare two versions of a model.

            Args:
                model_id: Model ID
                version_id_1: First version ID
                version_id_2: Second version ID
            """
            try:
                # Compare versions
                comparison = await self.model_versioning.compare_versions(
                    model_id=model_id,
                    version_id_1=version_id_1,
                    version_id_2=version_id_2
                )

                return comparison

            except Exception as e:
                logger.error(f"Error comparing versions: {e}")
                raise HTTPException(status_code=500, detail=f"Error comparing versions: {str(e)}")

        # Lifecycle endpoints
        @router.get("/lifecycle/{model_id}")
        async def get_model_stage(
            model_id: str,
            version_id: Optional[str] = Query(None)
        ):
            """
            Get the current lifecycle stage of a model.

            Args:
                model_id: Model ID
                version_id: Version ID (if None, get stage for the model)
            """
            try:
                # Get model stage
                stage = await self.model_lifecycle.get_model_stage(
                    model_id=model_id,
                    version_id=version_id
                )

                return {"stage": stage}

            except Exception as e:
                logger.error(f"Error getting model stage: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting model stage: {str(e)}")

        @router.post("/lifecycle/set_stage")
        async def set_model_stage(
            model_id: str = Form(...),
            stage: str = Form(...),
            version_id: Optional[str] = Form(None),
            user_id: Optional[str] = Form(None),
            comment: Optional[str] = Form(None)
        ):
            """
            Set the lifecycle stage of a model.

            Args:
                model_id: Model ID
                stage: Lifecycle stage
                version_id: Version ID (if None, set stage for the model)
                user_id: User ID making the change
                comment: Comment for the stage change
            """
            try:
                # Set model stage
                stage_change = await self.model_lifecycle.set_model_stage(
                    model_id=model_id,
                    stage=stage,
                    version_id=version_id,
                    user_id=user_id,
                    comment=comment
                )

                return stage_change

            except Exception as e:
                logger.error(f"Error setting model stage: {e}")
                raise HTTPException(status_code=500, detail=f"Error setting model stage: {str(e)}")

        @router.post("/lifecycle/request_approval")
        async def request_approval(
            model_id: str = Form(...),
            version_id: str = Form(...),
            target_stage: str = Form(...),
            user_id: Optional[str] = Form(None),
            comment: Optional[str] = Form(None)
        ):
            """
            Request approval for a model version to move to a new stage.

            Args:
                model_id: Model ID
                version_id: Version ID
                target_stage: Target lifecycle stage
                user_id: User ID making the request
                comment: Comment for the approval request
            """
            try:
                # Request approval
                approval_request = await self.model_lifecycle.request_approval(
                    model_id=model_id,
                    version_id=version_id,
                    target_stage=target_stage,
                    user_id=user_id,
                    comment=comment
                )

                return approval_request

            except Exception as e:
                logger.error(f"Error requesting approval: {e}")
                raise HTTPException(status_code=500, detail=f"Error requesting approval: {str(e)}")

        @router.post("/lifecycle/approve")
        async def approve_request(
            model_id: str = Form(...),
            request_id: str = Form(...),
            approver_id: str = Form(...),
            approver_role: str = Form(...),
            comment: Optional[str] = Form(None)
        ):
            """
            Approve a stage transition request.

            Args:
                model_id: Model ID
                request_id: Approval request ID
                approver_id: Approver user ID
                approver_role: Approver role
                comment: Approval comment
            """
            try:
                # Approve request
                approval_request = await self.model_lifecycle.approve_request(
                    model_id=model_id,
                    request_id=request_id,
                    approver_id=approver_id,
                    approver_role=approver_role,
                    comment=comment
                )

                return approval_request

            except Exception as e:
                logger.error(f"Error approving request: {e}")
                raise HTTPException(status_code=500, detail=f"Error approving request: {str(e)}")

        @router.post("/lifecycle/reject")
        async def reject_request(
            model_id: str = Form(...),
            request_id: str = Form(...),
            rejector_id: str = Form(...),
            rejector_role: str = Form(...),
            reason: str = Form(...)
        ):
            """
            Reject a stage transition request.

            Args:
                model_id: Model ID
                request_id: Approval request ID
                rejector_id: Rejector user ID
                rejector_role: Rejector role
                reason: Rejection reason
            """
            try:
                # Reject request
                approval_request = await self.model_lifecycle.reject_request(
                    model_id=model_id,
                    request_id=request_id,
                    rejector_id=rejector_id,
                    rejector_role=rejector_role,
                    reason=reason
                )

                return approval_request

            except Exception as e:
                logger.error(f"Error rejecting request: {e}")
                raise HTTPException(status_code=500, detail=f"Error rejecting request: {str(e)}")

        @router.post("/lifecycle/add_test_result")
        async def add_test_result(
            model_id: str = Form(...),
            request_id: str = Form(...),
            test_name: str = Form(...),
            status: str = Form(...),
            details: Optional[str] = Form("{}")
        ):
            """
            Add a test result to an approval request.

            Args:
                model_id: Model ID
                request_id: Approval request ID
                test_name: Test name
                status: Test status (passed, failed)
                details: JSON string of test details
            """
            try:
                # Parse inputs
                details_dict = json.loads(details) if details else {}

                # Add test result
                approval_request = await self.model_lifecycle.add_test_result(
                    model_id=model_id,
                    request_id=request_id,
                    test_name=test_name,
                    status=status,
                    details=details_dict
                )

                return approval_request

            except Exception as e:
                logger.error(f"Error adding test result: {e}")
                raise HTTPException(status_code=500, detail=f"Error adding test result: {str(e)}")

        @router.get("/lifecycle/approval_requests/{model_id}")
        async def get_approval_requests(
            model_id: str,
            status: Optional[str] = Query(None),
            limit: int = Query(100),
            offset: int = Query(0)
        ):
            """
            Get approval requests for a model.

            Args:
                model_id: Model ID
                status: Filter by status (pending, approved, rejected)
                limit: Maximum number of requests to return
                offset: Offset for pagination
            """
            try:
                # Get approval requests
                requests = await self.model_lifecycle.get_approval_requests(
                    model_id=model_id,
                    status=status,
                    limit=limit,
                    offset=offset
                )

                return {"requests": requests}

            except Exception as e:
                logger.error(f"Error getting approval requests: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting approval requests: {str(e)}")

        @router.get("/lifecycle/stage_history/{model_id}")
        async def get_stage_history(
            model_id: str,
            version_id: Optional[str] = Query(None),
            limit: int = Query(100),
            offset: int = Query(0)
        ):
            """
            Get stage history for a model.

            Args:
                model_id: Model ID
                version_id: Filter by version ID
                limit: Maximum number of entries to return
                offset: Offset for pagination
            """
            try:
                # Get stage history
                history = await self.model_lifecycle.get_stage_history(
                    model_id=model_id,
                    version_id=version_id,
                    limit=limit,
                    offset=offset
                )

                return {"history": history}

            except Exception as e:
                logger.error(f"Error getting stage history: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting stage history: {str(e)}")

        @router.get("/lifecycle/governance_rules")
        async def get_governance_rules(
            stage: Optional[str] = Query(None)
        ):
            """
            Get governance rules.

            Args:
                stage: Filter by stage
            """
            try:
                # Get governance rules
                rules = await self.model_lifecycle.get_governance_rules(stage)

                return {"rules": rules}

            except Exception as e:
                logger.error(f"Error getting governance rules: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting governance rules: {str(e)}")

        @router.post("/lifecycle/update_governance_rules")
        async def update_governance_rules(
            stage: str = Form(...),
            rules: str = Form(...)
        ):
            """
            Update governance rules for a stage.

            Args:
                stage: Lifecycle stage
                rules: JSON string of governance rules
            """
            try:
                # Parse inputs
                rules_dict = json.loads(rules)

                # Update governance rules
                updated_rules = await self.model_lifecycle.update_governance_rules(
                    stage=stage,
                    rules=rules_dict
                )

                return {"rules": updated_rules}

            except Exception as e:
                logger.error(f"Error updating governance rules: {e}")
                raise HTTPException(status_code=500, detail=f"Error updating governance rules: {str(e)}")

        @router.get("/lifecycle/models_by_stage/{stage}")
        async def get_models_by_stage(
            stage: str,
            limit: int = Query(100),
            offset: int = Query(0)
        ):
            """
            Get models by lifecycle stage.

            Args:
                stage: Lifecycle stage
                limit: Maximum number of models to return
                offset: Offset for pagination
            """
            try:
                # Get models by stage
                models = await self.model_lifecycle.get_models_by_stage(
                    stage=stage,
                    limit=limit,
                    offset=offset
                )

                return {"models": models}

            except Exception as e:
                logger.error(f"Error getting models by stage: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting models by stage: {str(e)}")

        @router.post("/lifecycle/deprecate")
        async def deprecate_model(
            model_id: str = Form(...),
            user_id: Optional[str] = Form(None),
            reason: Optional[str] = Form(None)
        ):
            """
            Deprecate a model.

            Args:
                model_id: Model ID
                user_id: User ID making the change
                reason: Reason for deprecation
            """
            try:
                # Deprecate model
                stage_change = await self.model_lifecycle.deprecate_model(
                    model_id=model_id,
                    user_id=user_id,
                    reason=reason
                )

                return stage_change

            except Exception as e:
                logger.error(f"Error deprecating model: {e}")
                raise HTTPException(status_code=500, detail=f"Error deprecating model: {str(e)}")

        @router.post("/lifecycle/archive")
        async def archive_model(
            model_id: str = Form(...),
            user_id: Optional[str] = Form(None),
            reason: Optional[str] = Form(None)
        ):
            """
            Archive a model.

            Args:
                model_id: Model ID
                user_id: User ID making the change
                reason: Reason for archiving
            """
            try:
                # Archive model
                stage_change = await self.model_lifecycle.archive_model(
                    model_id=model_id,
                    user_id=user_id,
                    reason=reason
                )

                return stage_change

            except Exception as e:
                logger.error(f"Error archiving model: {e}")
                raise HTTPException(status_code=500, detail=f"Error archiving model: {str(e)}")

        # Add router to app
        self.app.include_router(router)

    async def initialize(self):
        """Initialize the model service."""
        logger.info("Initializing model service...")

        # Load configuration
        config = get_config()
        self.batch_size = config.get("services.model.batch_size", 64)
        self.update_interval_s = config.get("services.model.update_interval_s", 3600)
        self.gpu_memory_limit = config.get("system.gpu_memory_limit", 6144)

        # Check if we're in simulation or test mode
        simulation_mode = config.get("system.simulation_mode", False)
        test_mode = config.get("system.test_mode", False)

        # Ensure we're in live trading mode only - no simulation or test modes allowed
        if simulation_mode or test_mode:
            error_msg = "CRITICAL ERROR: Simulation and test modes are not allowed in this institutional-grade system. Only live trading with real data is supported."
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Set validation settings
        self.validate_models = config.get("system.validate_models", True)

        # Initialize GPU if available
        if self.gpu_enabled:
            logger.info(f"GPU available: {torch.cuda.get_device_name(0)}")
            logger.info(f"GPU memory limit: {self.gpu_memory_limit} MB")

            # Set memory limit
            if self.gpu_memory_limit > 0:
                torch.cuda.set_per_process_memory_fraction(self.gpu_memory_limit / torch.cuda.get_device_properties(0).total_memory)
        else:
            logger.info("GPU not available, using CPU")

        # Initialize model registry (using in-memory registry)
        self.model_registry = InMemoryModelRegistry()
        await self.model_registry.initialize()

        # Initialize model loader
        self.model_loader = ModelLoader(device=self.device)

        # Initialize model trainer
        self.model_trainer = ModelTrainer(
            model_registry=self.model_registry,
            device=self.device
        )

        # Create model service client for self-reference
        model_service_client = ModelServiceClient(
            host=self.host,
            port=self.port
        )

        # Initialize model strategy integration
        self.model_strategy_integration = ModelStrategyIntegration(
            model_service_client=model_service_client
        )

        # Initialize model ensemble
        self.model_ensemble = ModelEnsemble(
            model_service_client=model_service_client
        )

        # Initialize model monitoring
        self.model_monitoring = ModelMonitoring(
            model_service_client=model_service_client
        )
        await self.model_monitoring.start()

        # Initialize model backtesting
        self.model_backtesting = ModelBacktesting(
            model_service_client=model_service_client
        )

        # Initialize feature engineering
        self.feature_engineering = FeatureEngineering()

        # Register feature generators and selectors
        from src.services.model.feature_engineering import (
            add_moving_averages,
            add_rsi,
            add_macd,
            add_bollinger_bands,
            add_volatility_features,
            add_volume_features,
            add_market_regime_features,
            correlation_selector,
            variance_selector,
            mutual_info_selector
        )

        self.feature_engineering.register_feature_generator('moving_averages', add_moving_averages)
        self.feature_engineering.register_feature_generator('rsi', add_rsi)
        self.feature_engineering.register_feature_generator('macd', add_macd)
        self.feature_engineering.register_feature_generator('bollinger_bands', add_bollinger_bands)
        self.feature_engineering.register_feature_generator('volatility', add_volatility_features)
        self.feature_engineering.register_feature_generator('volume', add_volume_features)
        self.feature_engineering.register_feature_generator('market_regime', add_market_regime_features)

        self.feature_engineering.register_feature_selector('correlation', correlation_selector)
        self.feature_engineering.register_feature_selector('variance', variance_selector)
        self.feature_engineering.register_feature_selector('mutual_info', mutual_info_selector)

        # Initialize model deployment
        self.model_deployment = ModelDeployment(
            model_registry=self.model_registry,
            model_loader=self.model_loader,
            config=self.config.get('deployment', {})
        )

        # Initialize model serving
        self.model_serving = ModelServing(
            model_deployment=self.model_deployment,
            config=self.config.get('serving', {})
        )
        await self.model_serving.start()

        # Initialize model explainability
        self.model_explainability = ModelExplainability(
            model_registry=self.model_registry,
            model_loader=self.model_loader,
            config=self.config.get('explainability', {})
        )

        # Initialize explainability visualization
        self.explainability_visualization = ExplainabilityVisualization(
            config=self.config.get('explainability_visualization', {})
        )

        # Initialize model versioning
        self.model_versioning = ModelVersioning(
            model_registry=self.model_registry,
            config=self.config.get('versioning', {})
        )
        await self.model_versioning.initialize()

        # Initialize model lifecycle
        self.model_lifecycle = ModelLifecycle(
            model_registry=self.model_registry,
            model_versioning=self.model_versioning,
            config=self.config.get('lifecycle', {})
        )
        await self.model_lifecycle.initialize()

        # Initialize model validator with strict settings for institutional-grade system
        self.model_validator = ModelValidator(
            validation_threshold=config.get("services.model.validation_threshold", 0.6),
            random_seed=config.get("services.model.random_seed", 42),
            sample_size=config.get("services.model.sample_size", 100),
            enforce_real_models=True,
            min_file_size_kb=50,  # Minimum 50KB for model files
            min_param_count=5000  # Minimum 5000 parameters for neural networks
        )

        # Validate pre-trained model files before loading
        if self.validate_models:
            logger.info("Validating pre-trained model files...")
            await self._validate_pretrained_model_files()

        # Load pre-trained models
        await self.load_pretrained_models()

        # Initialize message handler
        self.message_handler = ModelMessageHandler(
            model_registry=self.model_registry,
            model_loader=self.model_loader,
            model_versioning=self.model_versioning,
            model_lifecycle=self.model_lifecycle,
            model_serving=self.model_serving,
            model_monitoring=self.model_monitoring,
            feature_engineering=self.feature_engineering,
            publish_callback=self.publish_message
        )

        # Subscribe to model control messages
        await self.subscribe_to_topic("model_control", self.handle_control_message)

        # Subscribe to prediction requests
        await self.subscribe_to_topic("model_predict", self.handle_predict_message)

        # Subscribe to model monitoring messages
        await self.subscribe_to_topic("model_monitoring", self.handle_monitoring_message)

        # Subscribe to model service messages
        await self.subscribe_to_topic("model_service", self.handle_service_message)

        logger.info("Model service initialized successfully")

    async def _validate_pretrained_model_files(self):
        """Validate pre-trained model files to ensure they are real models."""
        logger.info("Validating pre-trained model files...")

        # Get list of models from registry
        models = await self.model_registry.list_models()

        # Track validation results
        validation_results = {}

        for model_info in models:
            model_id = model_info["id"]
            model_type = model_info["type"]
            model_name = model_info["name"]
            model_path = model_info.get("path", "")

            logger.info(f"Validating model file: {model_id} ({model_name})")

            try:
                # Validate model file
                is_valid, results = await self.model_validator.validate_model_file(
                    file_path=model_path,
                    model_type=model_type
                )

                # Store validation results
                validation_results[model_id] = {
                    "is_valid": is_valid,
                    "results": results
                }

                if not is_valid:
                    error_msg = f"CRITICAL ERROR: Model {model_id} ({model_name}) failed validation: {results.get('error', 'Unknown error')}"
                    logger.error(error_msg)
                    raise ValueError(error_msg)

                logger.info(f"Model file validation successful: {model_id} ({model_name})")

            except Exception as e:
                logger.error(f"Error validating model file {model_id}: {e}")
                raise ValueError(f"Error validating model file {model_id}: {e}")

        logger.info(f"All model files validated successfully: {len(validation_results)} models")
        return validation_results

    async def load_pretrained_models(self):
        """Load pre-trained models."""
        logger.info("Loading pre-trained models...")

        # Get list of models
        models = await self.model_registry.list_models()

        for model_info in models:
            model_id = model_info["id"]
            model_type = model_info["type"]
            model_name = model_info["name"]

            try:
                # Load model
                model = await self.model_loader.load_model(
                    model_id=model_id,
                    model_type=model_type,
                    model_registry=self.model_registry
                )

                # Validate loaded model if enabled
                if self.validate_models:
                    logger.info(f"Validating loaded model: {model_id} ({model_name})")
                    is_valid, results = await self.model_validator.validate_model(
                        model=model,
                        model_type=model_type,
                        model_info=model_info
                    )

                    if not is_valid:
                        error_msg = f"CRITICAL ERROR: Model {model_id} ({model_name}) failed validation: {results.get('error', 'Unknown error')}"
                        logger.error(error_msg)
                        raise ValueError(error_msg)

                    logger.info(f"Model validation successful: {model_id} ({model_name})")

                # Store model
                self.active_models[model_id] = {
                    "model": model,
                    "info": model_info,
                    "loaded_at": time.time()
                }

                logger.info(f"Loaded model: {model_id} ({model_name})")

            except Exception as e:
                logger.error(f"Error loading model {model_id}: {e}")
                raise ValueError(f"Error loading model {model_id}: {e}")

    async def predict(self, model_id: str, features: Union[Dict, List[Dict]], batch: bool = False) -> Union[Dict, List[Dict]]:
        """
        Make predictions with a model.

        Args:
            model_id: Model ID
            features: Features for prediction
            batch: Whether to process as a batch

        Returns:
            Prediction result
        """
        # Check if model is loaded
        if model_id not in self.active_models:
            # Try to load model
            model_info = await self.model_registry.get_model(model_id)
            if not model_info:
                raise ValueError(f"Model not found: {model_id}")

            # Validate model file if enabled
            if self.validate_models:
                model_path = model_info.get("path", "")
                model_type = model_info["type"]
                model_name = model_info["name"]

                logger.info(f"Validating model file before loading: {model_id} ({model_name})")
                is_valid, results = await self.model_validator.validate_model_file(
                    file_path=model_path,
                    model_type=model_type
                )

                if not is_valid:
                    error_msg = f"CRITICAL ERROR: Model {model_id} ({model_name}) failed validation: {results.get('error', 'Unknown error')}"
                    logger.error(error_msg)
                    raise ValueError(error_msg)

                logger.info(f"Model file validation successful: {model_id} ({model_name})")

            # Load model
            model = await self.model_loader.load_model(
                model_id=model_id,
                model_type=model_info["type"],
                model_registry=self.model_registry
            )

            # Validate loaded model if enabled
            if self.validate_models:
                model_name = model_info["name"]
                model_type = model_info["type"]

                logger.info(f"Validating loaded model: {model_id} ({model_name})")
                is_valid, results = await self.model_validator.validate_model(
                    model=model,
                    model_type=model_type,
                    model_info=model_info
                )

                if not is_valid:
                    error_msg = f"CRITICAL ERROR: Model {model_id} ({model_name}) failed validation: {results.get('error', 'Unknown error')}"
                    logger.error(error_msg)
                    raise ValueError(error_msg)

                logger.info(f"Model validation successful: {model_id} ({model_name})")

            self.active_models[model_id] = {
                "model": model,
                "info": model_info,
                "loaded_at": time.time()
            }

        # Get model
        model_entry = self.active_models[model_id]
        model = model_entry["model"]
        model_info = model_entry["info"]

        # Update metrics
        self.inference_count += 1
        if model_id not in self.model_metrics:
            self.model_metrics[model_id] = {
                "inference_count": 0,
                "batch_count": 0,
                "inference_time_ms": []
            }

        self.model_metrics[model_id]["inference_count"] += 1
        if batch:
            self.model_metrics[model_id]["batch_count"] += 1

        # Make prediction
        start_time = time.time()

        try:
            prediction = await self.model_loader.predict(
                model=model,
                model_type=model_info["type"],
                features=features,
                batch=batch
            )

            # Update metrics
            inference_time = (time.time() - start_time) * 1000
            self.model_metrics[model_id]["inference_time_ms"].append(inference_time)

            return prediction

        except Exception as e:
            logger.error(f"Error making prediction with model {model_id}: {e}")
            raise

    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the model service.

        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return

            action = message["action"]

            if action == "load_model":
                # Load a model
                model_id = message.get("model_id")

                if not model_id:
                    logger.warning(f"Invalid load_model message: {message}")
                    return

                try:
                    # Get model info
                    model_info = await self.model_registry.get_model(model_id)
                    if not model_info:
                        logger.warning(f"Model not found: {model_id}")
                        return

                    # Load model
                    model = await self.model_loader.load_model(
                        model_id=model_id,
                        model_type=model_info["type"],
                        model_registry=self.model_registry
                    )

                    # Store model
                    self.active_models[model_id] = {
                        "model": model,
                        "info": model_info,
                        "loaded_at": time.time()
                    }

                    logger.info(f"Loaded model: {model_id} ({model_info['name']})")

                except Exception as e:
                    logger.error(f"Error loading model {model_id}: {e}")

            elif action == "unload_model":
                # Unload a model
                model_id = message.get("model_id")

                if not model_id:
                    logger.warning(f"Invalid unload_model message: {message}")
                    return

                if model_id in self.active_models:
                    del self.active_models[model_id]
                    logger.info(f"Unloaded model: {model_id}")

            elif action == "update_model":
                # Update a model
                model_id = message.get("model_id")

                if not model_id:
                    logger.warning(f"Invalid update_model message: {message}")
                    return

                try:
                    # Get model info
                    model_info = await self.model_registry.get_model(model_id)
                    if not model_info:
                        logger.warning(f"Model not found: {model_id}")
                        return

                    # Load model
                    model = await self.model_loader.load_model(
                        model_id=model_id,
                        model_type=model_info["type"],
                        model_registry=self.model_registry
                    )

                    # Update model
                    self.active_models[model_id] = {
                        "model": model,
                        "info": model_info,
                        "loaded_at": time.time()
                    }

                    logger.info(f"Updated model: {model_id} ({model_info['name']})")

                except Exception as e:
                    logger.error(f"Error updating model {model_id}: {e}")

            else:
                logger.warning(f"Unknown control action: {action}")

        except Exception as e:
            logger.error(f"Error handling control message: {e}")

    async def handle_predict_message(self, message: Dict):
        """
        Handle prediction messages.

        Args:
            message: Prediction message
        """
        try:
            if "model_id" not in message or "features" not in message:
                logger.warning(f"Invalid prediction message: {message}")
                return

            model_id = message["model_id"]
            features = message["features"]
            batch = message.get("batch", False)
            request_id = message.get("request_id", str(uuid.uuid4()))

            try:
                # Make prediction
                prediction = await self.predict(model_id, features, batch)

                # Publish prediction result
                await self.publish_message(
                    topic="model_predict_result",
                    message={
                        "request_id": request_id,
                        "model_id": model_id,
                        "prediction": prediction,
                        "status": "success"
                    }
                )

            except Exception as e:
                logger.error(f"Error making prediction: {e}")

                # Publish error
                await self.publish_message(
                    topic="model_predict_result",
                    message={
                        "request_id": request_id,
                        "model_id": model_id,
                        "error": str(e),
                        "status": "error"
                    }
                )

        except Exception as e:
            logger.error(f"Error handling prediction message: {e}")

    async def handle_monitoring_message(self, message: Dict):
        """
        Handle monitoring messages.

        Args:
            message: Monitoring message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received monitoring message without action: {message}")
                return

            action = message["action"]

            if action == "log_prediction":
                # Log prediction for monitoring
                model_id = message.get("model_id")
                features = message.get("features")
                prediction = message.get("prediction")
                actual = message.get("actual")
                metadata = message.get("metadata")

                if model_id and features and prediction:
                    await self.model_monitoring.log_prediction(
                        model_id=model_id,
                        features=features,
                        prediction=prediction,
                        actual=actual,
                        metadata=metadata
                    )

            elif action == "update_actual_values":
                # Update actual values for predictions
                model_id = message.get("model_id")
                actuals = message.get("actuals")

                if model_id and actuals:
                    await self.model_monitoring.update_actual_values(
                        model_id=model_id,
                        actuals=actuals
                    )

            elif action == "calculate_performance":
                # Calculate model performance
                model_id = message.get("model_id")

                if model_id:
                    metrics = await self.model_monitoring.calculate_model_performance(model_id)

                    # Publish metrics
                    await self.publish_message(
                        topic="model_metrics",
                        message={
                            "model_id": model_id,
                            "metrics": metrics,
                            "timestamp": time.time()
                        }
                    )

            else:
                logger.warning(f"Unknown monitoring action: {action}")

        except Exception as e:
            logger.error(f"Error handling monitoring message: {e}")

    async def handle_service_message(self, message: Dict):
        """
        Handle a service message from other microservices.

        Args:
            message: Service message
        """
        try:
            # Forward message to message handler
            await self.message_handler.handle_message(message)

        except Exception as e:
            logger.error(f"Error handling service message: {e}")

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up model service...")

        # Stop model monitoring
        if self.model_monitoring:
            await self.model_monitoring.stop()

        # Stop model serving
        if self.model_serving:
            await self.model_serving.stop()

        # Cancel model update tasks
        for task in self.model_update_tasks:
            task.cancel()

        # Clean up model registry
        if self.model_registry:
            await self.model_registry.cleanup()

        # Clean up model trainer
        if self.model_trainer:
            await self.model_trainer.cleanup()

        # Clear GPU cache if using GPU
        if self.gpu_enabled:
            torch.cuda.empty_cache()

    def get_metrics(self) -> Dict:
        """
        Get service metrics.

        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()

        # Add model service specific metrics
        metrics.update({
            "active_models": len(self.active_models),
            "inference_count": self.inference_count,
            "gpu_enabled": self.gpu_enabled,
            "device": str(self.device),
            "message_handler": self.message_handler.get_metrics() if self.message_handler else {}
        })

        # Add model-specific metrics
        model_metrics = {}
        for model_id, model_metric in self.model_metrics.items():
            model_name = self.active_models.get(model_id, {}).get("info", {}).get("name", model_id)

            # Calculate average inference time
            inference_times = model_metric["inference_time_ms"]
            avg_inference_time = sum(inference_times) / len(inference_times) if inference_times else 0

            model_metrics[model_id] = {
                "name": model_name,
                "inference_count": model_metric["inference_count"],
                "batch_count": model_metric["batch_count"],
                "avg_inference_time_ms": avg_inference_time
            }

            # Reset inference times after reporting
            model_metric["inference_time_ms"] = []

        metrics["model_metrics"] = model_metrics

        return metrics


async def main():
    """Run the model service."""
    service = ModelService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
