#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Comprehensive example demonstrating the integration of all model service components.
This example shows how to use the model service client to interact with the model service,
including model registration, versioning, lifecycle management, prediction, and explainability.
"""

import os
import sys
import json
import uuid
import asyncio
import logging
import tempfile
from io import BytesIO
from datetime import datetime
from typing import Dict, List, Optional, Any

import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import model service components
from src.services.model.model_service_client import ModelServiceClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LSTMModel(nn.Module):
    """LSTM model for price prediction."""
    
    def __init__(self, input_size=10, hidden_size=64, num_layers=2, output_size=1):
        """Initialize the model."""
        super(LSTMModel, self).__init__()
        
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.output_size = output_size
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2
        )
        
        self.fc = nn.Linear(hidden_size, output_size)
        
    def forward(self, x):
        """Forward pass."""
        # x shape: (batch_size, seq_length, input_size)
        
        # LSTM forward pass
        lstm_out, _ = self.lstm(x)
        
        # Take the output from the last time step
        lstm_out = lstm_out[:, -1, :]
        
        # Pass through fully connected layer
        output = self.fc(lstm_out)
        
        return output


def generate_sample_data(num_samples=100, seq_length=20, input_size=10):
    """Generate sample data for demonstration."""
    # Generate features
    features = np.random.randn(num_samples, seq_length, input_size)
    
    # Generate target (simple function of the last time step)
    targets = np.sum(features[:, -1, :3], axis=1, keepdims=True) * 0.5
    
    return features, targets


async def register_model(client):
    """Register a model with the model service."""
    logger.info("Registering LSTM model...")
    
    # Create model
    model = LSTMModel(
        input_size=10,
        hidden_size=64,
        num_layers=2,
        output_size=1
    )
    
    # Serialize model
    buffer = BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    model_info = await client.register_model(
        model_name="lstm_price_predictor",
        model_type="pytorch",
        model_data=model_data,
        description="LSTM model for price prediction",
        metadata={
            "input_size": 10,
            "hidden_size": 64,
            "num_layers": 2,
            "output_size": 1,
            "sequence_length": 20
        }
    )
    
    logger.info(f"Registered model: {model_info['model_name']} ({model_info['model_id']})")
    
    return model_info


async def demonstrate_versioning(client, model_id):
    """Demonstrate model versioning functionality."""
    logger.info("Demonstrating model versioning...")
    
    # Create initial version (v1.0.0)
    version_1 = await client.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Initial version",
        tags=["initial", "baseline"],
        metadata={
            "accuracy": 0.82,
            "precision": 0.79,
            "recall": 0.85,
            "f1": 0.82,
            "training_time": 120,
            "dataset_size": 10000,
            "hyperparameters": {
                "learning_rate": 0.001,
                "batch_size": 32,
                "epochs": 50
            }
        }
    )
    
    logger.info(f"Created version: {version_1['version_name']} ({version_1['version_id']})")
    
    # Create improved version (v1.1.0) with better feature selection
    version_2 = await client.create_version(
        model_id=model_id,
        version_name="v1.1.0",
        description="Improved feature selection",
        tags=["improved", "feature-selection"],
        metadata={
            "accuracy": 0.87,
            "precision": 0.84,
            "recall": 0.89,
            "f1": 0.86,
            "training_time": 150,
            "dataset_size": 12000,
            "hyperparameters": {
                "learning_rate": 0.001,
                "batch_size": 32,
                "epochs": 50
            },
            "feature_selection": {
                "method": "recursive_feature_elimination",
                "num_features": 8
            }
        }
    )
    
    logger.info(f"Created version: {version_2['version_name']} ({version_2['version_id']})")
    
    # Create optimized version (v1.2.0) with hyperparameter tuning
    version_3 = await client.create_version(
        model_id=model_id,
        version_name="v1.2.0",
        description="Hyperparameter optimization",
        tags=["optimized", "production-candidate"],
        metadata={
            "accuracy": 0.92,
            "precision": 0.89,
            "recall": 0.94,
            "f1": 0.91,
            "training_time": 180,
            "dataset_size": 15000,
            "hyperparameters": {
                "learning_rate": 0.0005,
                "batch_size": 64,
                "epochs": 100
            },
            "feature_selection": {
                "method": "recursive_feature_elimination",
                "num_features": 8
            },
            "optimization": {
                "method": "bayesian_optimization",
                "trials": 50
            }
        }
    )
    
    logger.info(f"Created version: {version_3['version_name']} ({version_3['version_id']})")
    
    # List versions
    versions = await client.list_versions(
        model_id=model_id,
        limit=10,
        offset=0,
        sort_by="created_at",
        sort_order="desc"
    )
    
    logger.info(f"Model has {len(versions)} versions:")
    for version in versions:
        logger.info(f"  - {version['version_name']} ({version['version_id']}): {version['description']}")
    
    # Tag the best version as "production-candidate"
    await client.tag_version(
        model_id=model_id,
        version_id=version_3["version_id"],
        tag="production-candidate"
    )
    
    logger.info(f"Tagged version {version_3['version_name']} as 'production-candidate'")
    
    # Get version by tag
    tagged_version = await client.get_version_by_tag(
        model_id=model_id,
        tag="production-candidate"
    )
    
    if tagged_version:
        logger.info(f"Found version with tag 'production-candidate': {tagged_version['version_name']}")
    
    # Compare versions
    comparison = await client.compare_versions(
        model_id=model_id,
        version_id_1=version_1["version_id"],
        version_id_2=version_3["version_id"],
        metrics=["accuracy", "precision", "recall", "f1"]
    )
    
    logger.info(f"Version comparison between {version_1['version_name']} and {version_3['version_name']}:")
    for metric, values in comparison.items():
        logger.info(f"  - {metric}: {values['version_1']} -> {values['version_2']} (Diff: {values['diff']:.4f})")
    
    return version_1, version_2, version_3


async def demonstrate_lifecycle(client, model_id, version_1, version_2, version_3):
    """Demonstrate model lifecycle management functionality."""
    logger.info("Demonstrating model lifecycle management...")
    
    # Set initial stage for all versions
    await client.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_1["version_id"],
        comment="Initial development stage"
    )
    
    await client.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_2["version_id"],
        comment="Initial development stage"
    )
    
    await client.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_3["version_id"],
        comment="Initial development stage"
    )
    
    logger.info("Set all versions to 'development' stage")
    
    # Add test results for version 3
    await client.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={
            "passed": 42,
            "failed": 0,
            "skipped": 2
        }
    )
    
    await client.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="integration_tests",
        test_result="pass",
        metrics={
            "passed": 18,
            "failed": 0,
            "skipped": 1
        }
    )
    
    await client.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="validation_tests",
        test_result="pass",
        metrics={
            "accuracy": 0.92,
            "precision": 0.89,
            "recall": 0.94,
            "f1": 0.91
        }
    )
    
    logger.info(f"Added test results for version {version_3['version_name']}")
    
    # Request approval for version 3 to move to validation
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version_3["version_id"],
        target_stage="validation",
        comment="Ready for validation testing"
    )
    
    logger.info(f"Created approval request: {approval_request['request_id']}")
    
    # Approve the request
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved after code review"
    )
    
    logger.info(f"Approval request status: {approval_request['status']}")
    
    # Get current stage
    stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Current stage for version {version_3['version_name']}: {stage}")
    
    # Add performance test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="performance_tests",
        test_result="pass",
        metrics={
            "latency_ms": 12.5,
            "throughput_qps": 850,
            "memory_mb": 245
        }
    )
    
    logger.info(f"Added performance test results for version {version_3['version_name']}")
    
    # Request approval for version 3 to move to staging
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version_3["version_id"],
        target_stage="staging",
        comment="Ready for staging environment"
    )
    
    logger.info(f"Created approval request: {approval_request['request_id']}")
    
    # Approve the request as data scientist
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved after validation testing"
    )
    
    # Approve the request as risk manager
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="risk_manager",
        comment="Risk assessment completed"
    )
    
    logger.info(f"Approval request status: {approval_request['status']}")
    
    # Get current stage
    stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Current stage for version {version_3['version_name']}: {stage}")
    
    # Add stress test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="stress_tests",
        test_result="pass",
        metrics={
            "max_throughput_qps": 1200,
            "max_memory_mb": 512,
            "stability_hours": 24
        }
    )
    
    logger.info(f"Added stress test results for version {version_3['version_name']}")
    
    # Request approval for version 3 to move to production
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version_3["version_id"],
        target_stage="production",
        comment="Ready for production deployment"
    )
    
    logger.info(f"Created approval request: {approval_request['request_id']}")
    
    # Approve the request as data scientist
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved after staging testing"
    )
    
    # Approve the request as risk manager
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="risk_manager",
        comment="Risk assessment completed"
    )
    
    # Approve the request as head trader
    approval_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="head_trader",
        comment="Trading strategy approved"
    )
    
    logger.info(f"Approval request status: {approval_request['status']}")
    
    # Get current stage
    stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Current stage for version {version_3['version_name']}: {stage}")
    
    # Get models by stage
    production_models = await client.get_models_by_stage("production")
    
    logger.info(f"Models in production stage: {len(production_models)}")
    for model in production_models:
        logger.info(f"  - {model['model_name']} ({model['model_id']})")
    
    # Get approval history
    approval_history = await client.get_approval_history(model_id)
    
    logger.info(f"Approval history: {len(approval_history)} requests")
    for request in approval_history:
        logger.info(f"  - Request {request['request_id']}: {request['current_stage']} -> {request['target_stage']} ({request['status']})")
    
    # Get stage history
    stage_history = await client.get_stage_history(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Stage history for version {version_3['version_name']}: {len(stage_history)} changes")
    for change in stage_history:
        logger.info(f"  - {change['timestamp']}: {change['stage']} ({change['comment']})")
    
    return stage


async def demonstrate_prediction(client, model_id, version_id):
    """Demonstrate model prediction functionality."""
    logger.info("Demonstrating model prediction...")
    
    # Generate sample data
    features, _ = generate_sample_data(num_samples=1)
    
    # Prepare features for prediction
    features_dict = {}
    for i in range(features.shape[1]):  # sequence length
        for j in range(features.shape[2]):  # input size
            features_dict[f"feature_{i}_{j}"] = float(features[0, i, j])
    
    # Make prediction
    prediction = await client.predict(
        model_id=model_id,
        features=features_dict
    )
    
    logger.info(f"Prediction result: {prediction}")
    
    return prediction


async def demonstrate_explainability(client, model_id, version_id):
    """Demonstrate model explainability functionality."""
    logger.info("Demonstrating model explainability...")
    
    # Generate sample data
    features, _ = generate_sample_data(num_samples=1)
    
    # Prepare features for explanation
    features_dict = {}
    for i in range(features.shape[1]):  # sequence length
        for j in range(features.shape[2]):  # input size
            features_dict[f"feature_{i}_{j}"] = float(features[0, i, j])
    
    # Get supported explainability methods
    methods = await client.get_supported_explainability_methods(model_id)
    
    logger.info(f"Supported explainability methods: {methods}")
    
    # Explain prediction using feature importance
    explanation = await client.explain_prediction(
        model_id=model_id,
        features=features_dict,
        method="feature_importance"
    )
    
    logger.info(f"Feature importance explanation: {explanation}")
    
    # Generate comprehensive explanation report
    report = await client.generate_explanation_report(
        model_id=model_id,
        features=features_dict,
        methods=["feature_importance", "shap", "lime"]
    )
    
    logger.info(f"Generated explanation report with {len(report)} methods")
    
    return report


async def main():
    """Main function."""
    # Create data directories
    os.makedirs("data/models", exist_ok=True)
    os.makedirs("data/versions", exist_ok=True)
    os.makedirs("data/lifecycle", exist_ok=True)
    
    # Create model service client
    client = ModelServiceClient(
        host="localhost",
        port=8506
    )
    
    try:
        # Connect to model service
        await client.connect()
        
        # Check if model service is running
        try:
            models = await client.list_models()
            logger.info(f"Connected to model service, found {len(models)} models")
        except Exception as e:
            logger.error(f"Could not connect to model service: {e}")
            logger.error("Make sure the model service is running on http://localhost:8506")
            return
        
        # Register model
        model_info = await register_model(client)
        model_id = model_info["model_id"]
        
        # Demonstrate versioning
        version_1, version_2, version_3 = await demonstrate_versioning(client, model_id)
        
        # Demonstrate lifecycle management
        stage = await demonstrate_lifecycle(client, model_id, version_1, version_2, version_3)
        
        # Demonstrate prediction
        if stage == "production":
            prediction = await demonstrate_prediction(client, model_id, version_3["version_id"])
            
            # Demonstrate explainability
            report = await demonstrate_explainability(client, model_id, version_3["version_id"])
        
        logger.info("Model service integration demonstration completed successfully")
        
    except Exception as e:
        logger.error(f"Error during demonstration: {e}")
    finally:
        # Close client
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
