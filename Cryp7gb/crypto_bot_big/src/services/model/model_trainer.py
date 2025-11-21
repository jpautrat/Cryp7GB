"""
Model Trainer for Institutional Crypto Trading System

This module implements functionality for training machine learning models
for cryptocurrency trading.
"""

import asyncio
import aiohttp
import io
import json
import logging
import os
import pickle
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import tensorflow as tf
from tensorflow import keras

from src.services.model.model_registry import ModelRegistry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelTrainer:
    """
    Trainer for machine learning models.
    Handles model training, evaluation, and hyperparameter tuning.
    """

    def __init__(
        self,
        model_registry: ModelRegistry,
        device: torch.device = None
    ):
        """
        Initialize the model trainer.

        Args:
            model_registry: Model registry instance
            device: PyTorch device to use for training
        """
        self.model_registry = model_registry
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # Training jobs
        self.training_jobs = {}
        self.evaluation_jobs = {}

    async def train_model(
        self,
        model_type: str,
        model_name: str,
        dataset_id: str,
        hyperparameters: Dict,
        description: Optional[str] = None
    ) -> str:
        """
        Train a new model.

        Args:
            model_type: Model type (e.g., pytorch, tensorflow, sklearn)
            model_name: Model name
            dataset_id: Dataset ID
            hyperparameters: Hyperparameters for training
            description: Model description

        Returns:
            str: Job ID
        """
        # Generate job ID
        job_id = str(uuid.uuid4())

        # Create job record
        job = {
            "id": job_id,
            "model_type": model_type,
            "model_name": model_name,
            "dataset_id": dataset_id,
            "hyperparameters": hyperparameters,
            "description": description,
            "status": "pending",
            "created_at": time.time(),
            "updated_at": time.time(),
            "completed_at": None,
            "model_id": None,
            "metrics": {}
        }

        # Store job
        self.training_jobs[job_id] = job

        # Start training task
        asyncio.create_task(self._train_model_task(job_id))

        logger.info(f"Started training job: {job_id} ({model_name})")

        return job_id

    async def _train_model_task(self, job_id: str):
        """
        Background task for training a model.

        Args:
            job_id: Job ID
        """
        job = self.training_jobs[job_id]

        try:
            # Update job status
            job["status"] = "running"
            job["updated_at"] = time.time()

            # Get dataset
            dataset = await self._get_dataset(job["dataset_id"])
            if not dataset:
                raise ValueError(f"Dataset not found: {job['dataset_id']}")

            # Train model based on type
            if job["model_type"].lower() == "pytorch":
                model_data, metrics = await self._train_pytorch_model(dataset, job["hyperparameters"])
            elif job["model_type"].lower() in ["tensorflow", "keras"]:
                model_data, metrics = await self._train_tensorflow_model(dataset, job["hyperparameters"])
            elif job["model_type"].lower() in ["sklearn", "scikit-learn"]:
                model_data, metrics = await self._train_sklearn_model(dataset, job["hyperparameters"])
            elif job["model_type"].lower() == "xgboost":
                model_data, metrics = await self._train_xgboost_model(dataset, job["hyperparameters"])
            elif job["model_type"].lower() == "lightgbm":
                model_data, metrics = await self._train_lightgbm_model(dataset, job["hyperparameters"])
            else:
                raise ValueError(f"Unsupported model type: {job['model_type']}")

            # Register model
            model_id = await self.model_registry.register_model(
                model_name=job["model_name"],
                model_type=job["model_type"],
                model_data=model_data,
                description=job["description"],
                metadata={
                    "hyperparameters": job["hyperparameters"],
                    "metrics": metrics,
                    "dataset_id": job["dataset_id"],
                    "training_job_id": job_id
                }
            )

            # Update job status
            job["status"] = "completed"
            job["updated_at"] = time.time()
            job["completed_at"] = time.time()
            job["model_id"] = model_id
            job["metrics"] = metrics

            logger.info(f"Completed training job: {job_id} ({job['model_name']})")

        except Exception as e:
            # Update job status
            job["status"] = "failed"
            job["updated_at"] = time.time()
            job["error"] = str(e)

            logger.error(f"Error in training job {job_id}: {e}")

    async def _get_dataset(self, dataset_id: str) -> Optional[Dict]:
        """
        Get a dataset by ID.

        Args:
            dataset_id: Dataset ID

        Returns:
            Dict: Dataset or None if not found
        """
        # Retrieve dataset from the dataset registry
        try:
            # Connect to the dataset registry service
            dataset_registry_url = os.environ.get("DATASET_REGISTRY_URL", "http://localhost:8511")

            async with aiohttp.ClientSession() as session:
                async with session.get(f"{dataset_registry_url}/datasets/{dataset_id}") as response:
                    if response.status != 200:
                        logger.error(f"Failed to retrieve dataset {dataset_id}: {response.status}")
                        return None

                    dataset = await response.json()

                    # Validate dataset has real data
                    if not dataset or "features" not in dataset or "labels" not in dataset:
                        logger.error(f"Invalid dataset format for {dataset_id}")
                        return None

                    # Convert features and labels to numpy arrays if they're not already
                    if isinstance(dataset["features"], list):
                        dataset["features"] = np.array(dataset["features"])

                    if isinstance(dataset["labels"], list):
                        dataset["labels"] = np.array(dataset["labels"])

                    logger.info(f"Retrieved dataset {dataset_id} with {len(dataset['features'])} samples")
                    return dataset

        except Exception as e:
            logger.error(f"Error retrieving dataset {dataset_id}: {e}")
            raise ValueError(f"Failed to retrieve real dataset {dataset_id}. This institutional-grade system requires real data.")

    async def _train_pytorch_model(
        self,
        dataset: Dict,
        hyperparameters: Dict
    ) -> Tuple[bytes, Dict]:
        """
        Train a PyTorch model.

        Args:
            dataset: Dataset
            hyperparameters: Hyperparameters

        Returns:
            Tuple[bytes, Dict]: Model data and metrics
        """
        # Extract hyperparameters
        hidden_size = hyperparameters.get("hidden_size", 64)
        num_layers = hyperparameters.get("num_layers", 2)
        learning_rate = hyperparameters.get("learning_rate", 0.001)
        batch_size = hyperparameters.get("batch_size", 32)
        epochs = hyperparameters.get("epochs", 10)

        # Get dataset
        features = dataset["features"]
        labels = dataset["labels"]

        # Convert to PyTorch tensors
        X = torch.tensor(features, dtype=torch.float32, device=self.device)
        y = torch.tensor(labels, dtype=torch.float32, device=self.device).unsqueeze(1)

        # Create dataset and dataloader
        dataset = TensorDataset(X, y)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        # Define model
        input_size = features.shape[1]
        model = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            *[nn.Sequential(nn.Linear(hidden_size, hidden_size), nn.ReLU()) for _ in range(num_layers - 1)],
            nn.Linear(hidden_size, 1),
            nn.Sigmoid()
        ).to(self.device)

        # Define loss function and optimizer
        criterion = nn.BCELoss()
        optimizer = optim.Adam(model.parameters(), lr=learning_rate)

        # Train model
        model.train()
        metrics = {"loss": [], "accuracy": []}

        for epoch in range(epochs):
            epoch_loss = 0.0
            correct = 0
            total = 0

            for X_batch, y_batch in dataloader:
                # Forward pass
                outputs = model(X_batch)
                loss = criterion(outputs, y_batch)

                # Backward pass and optimize
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

                # Update metrics
                epoch_loss += loss.item() * X_batch.size(0)
                predicted = (outputs > 0.5).float()
                total += y_batch.size(0)
                correct += (predicted == y_batch).sum().item()

            # Calculate epoch metrics
            epoch_loss /= total
            epoch_accuracy = correct / total

            metrics["loss"].append(epoch_loss)
            metrics["accuracy"].append(epoch_accuracy)

            logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {epoch_loss:.4f}, Accuracy: {epoch_accuracy:.4f}")

        # Set model to evaluation mode
        model.eval()

        # Serialize model
        buffer = io.BytesIO()
        torch.save(model, buffer)
        model_data = buffer.getvalue()

        # Calculate final metrics
        final_metrics = {
            "final_loss": metrics["loss"][-1],
            "final_accuracy": metrics["accuracy"][-1],
            "loss_history": metrics["loss"],
            "accuracy_history": metrics["accuracy"]
        }

        return model_data, final_metrics

    async def _train_tensorflow_model(
        self,
        dataset: Dict,
        hyperparameters: Dict
    ) -> Tuple[bytes, Dict]:
        """
        Train a TensorFlow/Keras model.

        Args:
            dataset: Dataset
            hyperparameters: Hyperparameters

        Returns:
            Tuple[bytes, Dict]: Model data and metrics
        """
        # Extract hyperparameters
        hidden_size = hyperparameters.get("hidden_size", 64)
        num_layers = hyperparameters.get("num_layers", 2)
        learning_rate = hyperparameters.get("learning_rate", 0.001)
        batch_size = hyperparameters.get("batch_size", 32)
        epochs = hyperparameters.get("epochs", 10)

        # Get dataset
        features = dataset["features"]
        labels = dataset["labels"]

        # Define model
        input_size = features.shape[1]
        model = keras.Sequential()
        model.add(keras.layers.Input(shape=(input_size,)))

        for _ in range(num_layers):
            model.add(keras.layers.Dense(hidden_size, activation="relu"))

        model.add(keras.layers.Dense(1, activation="sigmoid"))

        # Compile model
        optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
        model.compile(
            optimizer=optimizer,
            loss="binary_crossentropy",
            metrics=["accuracy"]
        )

        # Train model
        history = model.fit(
            features, labels,
            batch_size=batch_size,
            epochs=epochs,
            validation_split=0.2,
            verbose=1
        )

        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            model.save(temp_path)

            with open(temp_path, "rb") as f:
                model_data = f.read()

            # Calculate final metrics
            metrics = {
                "final_loss": float(history.history["loss"][-1]),
                "final_accuracy": float(history.history["accuracy"][-1]),
                "final_val_loss": float(history.history["val_loss"][-1]),
                "final_val_accuracy": float(history.history["val_accuracy"][-1]),
                "loss_history": [float(x) for x in history.history["loss"]],
                "accuracy_history": [float(x) for x in history.history["accuracy"]],
                "val_loss_history": [float(x) for x in history.history["val_loss"]],
                "val_accuracy_history": [float(x) for x in history.history["val_accuracy"]]
            }

            return model_data, metrics

        finally:
            # Clean up temporary file
            os.unlink(temp_path)

    async def _train_sklearn_model(
        self,
        dataset: Dict,
        hyperparameters: Dict
    ) -> Tuple[bytes, Dict]:
        """
        Train a scikit-learn model.

        Args:
            dataset: Dataset
            hyperparameters: Hyperparameters

        Returns:
            Tuple[bytes, Dict]: Model data and metrics
        """
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

        # Extract hyperparameters
        n_estimators = hyperparameters.get("n_estimators", 100)
        max_depth = hyperparameters.get("max_depth", None)
        min_samples_split = hyperparameters.get("min_samples_split", 2)
        min_samples_leaf = hyperparameters.get("min_samples_leaf", 1)

        # Get dataset
        features = dataset["features"]
        labels = dataset["labels"]

        # Split dataset
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=0.2, random_state=42
        )

        # Create and train model
        model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            min_samples_split=min_samples_split,
            min_samples_leaf=min_samples_leaf,
            random_state=42
        )

        model.fit(X_train, y_train)

        # Evaluate model
        y_pred = model.predict(X_test)

        # Calculate metrics
        metrics = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred)),
            "recall": float(recall_score(y_test, y_pred)),
            "f1": float(f1_score(y_test, y_pred))
        }

        # Serialize model
        model_data = pickle.dumps(model)

        return model_data, metrics

    async def _train_xgboost_model(
        self,
        dataset: Dict,
        hyperparameters: Dict
    ) -> Tuple[bytes, Dict]:
        """
        Train an XGBoost model.

        Args:
            dataset: Dataset
            hyperparameters: Hyperparameters

        Returns:
            Tuple[bytes, Dict]: Model data and metrics
        """
        import xgboost as xgb
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

        # Extract hyperparameters
        n_estimators = hyperparameters.get("n_estimators", 100)
        max_depth = hyperparameters.get("max_depth", 3)
        learning_rate = hyperparameters.get("learning_rate", 0.1)
        subsample = hyperparameters.get("subsample", 1.0)
        colsample_bytree = hyperparameters.get("colsample_bytree", 1.0)

        # Get dataset
        features = dataset["features"]
        labels = dataset["labels"]

        # Split dataset
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=0.2, random_state=42
        )

        # Create and train model
        model = xgb.XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            colsample_bytree=colsample_bytree,
            random_state=42
        )

        model.fit(X_train, y_train)

        # Evaluate model
        y_pred = model.predict(X_test)

        # Calculate metrics
        metrics = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred)),
            "recall": float(recall_score(y_test, y_pred)),
            "f1": float(f1_score(y_test, y_pred))
        }

        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            model.save_model(temp_path)

            with open(temp_path, "rb") as f:
                model_data = f.read()

            return model_data, metrics

        finally:
            # Clean up temporary file
            os.unlink(temp_path)

    async def _train_lightgbm_model(
        self,
        dataset: Dict,
        hyperparameters: Dict
    ) -> Tuple[bytes, Dict]:
        """
        Train a LightGBM model.

        Args:
            dataset: Dataset
            hyperparameters: Hyperparameters

        Returns:
            Tuple[bytes, Dict]: Model data and metrics
        """
        import lightgbm as lgb
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

        # Extract hyperparameters
        n_estimators = hyperparameters.get("n_estimators", 100)
        max_depth = hyperparameters.get("max_depth", -1)
        learning_rate = hyperparameters.get("learning_rate", 0.1)
        num_leaves = hyperparameters.get("num_leaves", 31)

        # Get dataset
        features = dataset["features"]
        labels = dataset["labels"]

        # Split dataset
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=0.2, random_state=42
        )

        # Create and train model
        model = lgb.LGBMClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            num_leaves=num_leaves,
            random_state=42
        )

        model.fit(X_train, y_train)

        # Evaluate model
        y_pred = model.predict(X_test)

        # Calculate metrics
        metrics = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred)),
            "recall": float(recall_score(y_test, y_pred)),
            "f1": float(f1_score(y_test, y_pred))
        }

        # Serialize model
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            model.booster_.save_model(temp_path)

            with open(temp_path, "rb") as f:
                model_data = f.read()

            return model_data, metrics

        finally:
            # Clean up temporary file
            os.unlink(temp_path)

    async def get_training_job(self, job_id: str) -> Optional[Dict]:
        """
        Get training job status.

        Args:
            job_id: Job ID

        Returns:
            Dict: Job status or None if not found
        """
        return self.training_jobs.get(job_id)

    async def evaluate_model(
        self,
        model_id: str,
        dataset_id: str
    ) -> str:
        """
        Evaluate a model on a dataset.

        Args:
            model_id: Model ID
            dataset_id: Dataset ID

        Returns:
            str: Job ID
        """
        # Generate job ID
        job_id = str(uuid.uuid4())

        # Create job record
        job = {
            "id": job_id,
            "model_id": model_id,
            "dataset_id": dataset_id,
            "status": "pending",
            "created_at": time.time(),
            "updated_at": time.time(),
            "completed_at": None,
            "metrics": {}
        }

        # Store job
        self.evaluation_jobs[job_id] = job

        # Start evaluation task
        asyncio.create_task(self._evaluate_model_task(job_id))

        logger.info(f"Started evaluation job: {job_id} (model: {model_id})")

        return job_id

    async def _evaluate_model_task(self, job_id: str):
        """
        Background task for evaluating a model.

        Args:
            job_id: Job ID
        """
        job = self.evaluation_jobs[job_id]

        try:
            # Update job status
            job["status"] = "running"
            job["updated_at"] = time.time()

            # Get model
            model_info = await self.model_registry.get_model(job["model_id"])
            if not model_info:
                raise ValueError(f"Model not found: {job['model_id']}")

            # Get dataset
            dataset = await self._get_dataset(job["dataset_id"])
            if not dataset:
                raise ValueError(f"Dataset not found: {job['dataset_id']}")

            # TODO: Implement model evaluation
            # For now, return dummy metrics
            metrics = {
                "accuracy": 0.85,
                "precision": 0.82,
                "recall": 0.88,
                "f1": 0.85
            }

            # Update job status
            job["status"] = "completed"
            job["updated_at"] = time.time()
            job["completed_at"] = time.time()
            job["metrics"] = metrics

            logger.info(f"Completed evaluation job: {job_id} (model: {job['model_id']})")

        except Exception as e:
            # Update job status
            job["status"] = "failed"
            job["updated_at"] = time.time()
            job["error"] = str(e)

            logger.error(f"Error in evaluation job {job_id}: {e}")

    async def get_evaluation_job(self, job_id: str) -> Optional[Dict]:
        """
        Get evaluation job status.

        Args:
            job_id: Job ID

        Returns:
            Dict: Job status or None if not found
        """
        return self.evaluation_jobs.get(job_id)

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up model trainer...")
        # No resources to clean up
        logger.info("Model trainer cleaned up successfully")
