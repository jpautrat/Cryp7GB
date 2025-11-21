#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Example script demonstrating model versioning and lifecycle management.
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
from src.services.model.model_registry import ModelRegistry
from src.services.model.model_loader import ModelLoader
from src.services.model.model_versioning import ModelVersioning
from src.services.model.model_lifecycle import ModelLifecycle
from src.services.model.model_service_client import ModelServiceClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SimpleLSTM(nn.Module):
    """Simple LSTM model for demonstration."""
    
    def __init__(self, input_size=10, hidden_size=64, num_layers=2, output_size=1):
        """Initialize the model."""
        super(SimpleLSTM, self).__init__()
        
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


async def create_sample_model(model_registry):
    """Create a sample model for demonstration."""
    logger.info("Creating sample LSTM model...")
    
    # Create model
    model = SimpleLSTM(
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
    model_id = await model_registry.register_model(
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
    
    logger.info(f"Created model with ID: {model_id}")
    
    return model_id


async def demonstrate_versioning(model_registry, model_id):
    """Demonstrate model versioning functionality."""
    logger.info("Demonstrating model versioning...")
    
    # Create model versioning
    model_versioning = ModelVersioning(
        model_registry=model_registry,
        config={
            "version_dir": "data/versions",
            "max_versions_per_model": 10,
            "auto_version": True
        }
    )
    
    # Initialize versioning
    await model_versioning.initialize()
    
    # Create initial version
    version_1 = await model_versioning.create_version(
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
            "dataset_size": 10000
        }
    )
    
    logger.info(f"Created version: {version_1['version_name']} ({version_1['version_id']})")
    
    # Create second version with improved metrics
    version_2 = await model_versioning.create_version(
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
            "dataset_size": 12000
        }
    )
    
    logger.info(f"Created version: {version_2['version_name']} ({version_2['version_id']})")
    
    # Create third version with further improvements
    version_3 = await model_versioning.create_version(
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
            "dataset_size": 15000
        }
    )
    
    logger.info(f"Created version: {version_3['version_name']} ({version_3['version_id']})")
    
    # List versions
    versions = await model_versioning.list_versions(
        model_id=model_id,
        limit=10,
        offset=0,
        sort_by="created_at",
        sort_order="desc"
    )
    
    logger.info(f"Model has {len(versions)} versions:")
    for version in versions:
        logger.info(f"  - {version['version_name']} ({version['version_id']}): {version['description']}")
    
    # Get version by tag
    tagged_version = await model_versioning.get_version_by_tag(
        model_id=model_id,
        tag="production-candidate"
    )
    
    if tagged_version:
        logger.info(f"Found version with tag 'production-candidate': {tagged_version['version_name']}")
    
    # Compare versions
    comparison = await model_versioning.compare_versions(
        model_id=model_id,
        version_id_1=version_1["version_id"],
        version_id_2=version_3["version_id"],
        metrics=["accuracy", "precision", "recall", "f1"]
    )
    
    logger.info(f"Version comparison:")
    for metric, values in comparison.items():
        logger.info(f"  - {metric}: {values['version_1']} -> {values['version_2']} (Diff: {values['diff']:.4f})")
    
    return model_versioning, version_1, version_2, version_3


async def demonstrate_lifecycle(model_registry, model_versioning, model_id, version_1, version_2, version_3):
    """Demonstrate model lifecycle management functionality."""
    logger.info("Demonstrating model lifecycle management...")
    
    # Create model lifecycle
    model_lifecycle = ModelLifecycle(
        model_registry=model_registry,
        model_versioning=model_versioning,
        config={
            "lifecycle_dir": "data/lifecycle",
            "require_approval": True,
            "auto_tag_stage": True,
            "governance_rules": {
                "development": {
                    "require_approval": False,
                    "required_approvers": [],
                    "required_tests": ["unit_tests"],
                    "auto_transition": False
                },
                "validation": {
                    "require_approval": True,
                    "required_approvers": ["data_scientist"],
                    "required_tests": ["unit_tests", "integration_tests", "validation_tests"],
                    "auto_transition": False
                },
                "staging": {
                    "require_approval": True,
                    "required_approvers": ["data_scientist", "risk_manager"],
                    "required_tests": ["unit_tests", "integration_tests", "validation_tests", "performance_tests"],
                    "auto_transition": False
                },
                "production": {
                    "require_approval": True,
                    "required_approvers": ["data_scientist", "risk_manager", "head_trader"],
                    "required_tests": ["unit_tests", "integration_tests", "validation_tests", "performance_tests", "stress_tests"],
                    "auto_transition": False
                }
            }
        }
    )
    
    # Initialize lifecycle
    await model_lifecycle.initialize()
    
    # Set initial stage for all versions
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_1["version_id"],
        user_id="user-123",
        comment="Initial development stage"
    )
    
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_2["version_id"],
        user_id="user-123",
        comment="Initial development stage"
    )
    
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_3["version_id"],
        user_id="user-123",
        comment="Initial development stage"
    )
    
    # Add test results for version 3
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={
            "passed": 42,
            "failed": 0,
            "skipped": 2
        },
        user_id="user-456"
    )
    
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="integration_tests",
        test_result="pass",
        metrics={
            "passed": 18,
            "failed": 0,
            "skipped": 1
        },
        user_id="user-456"
    )
    
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="validation_tests",
        test_result="pass",
        metrics={
            "accuracy": 0.92,
            "precision": 0.89,
            "recall": 0.94,
            "f1": 0.91
        },
        user_id="user-456"
    )
    
    # Request approval for version 3 to move to validation
    approval_request = await model_lifecycle.request_approval(
        model_id=model_id,
        version_id=version_3["version_id"],
        target_stage="validation",
        user_id="user-123",
        comment="Ready for validation testing"
    )
    
    logger.info(f"Created approval request: {approval_request['request_id']}")
    
    # Approve the request
    approval_request = await model_lifecycle.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_id="user-789",
        approver_role="data_scientist",
        comment="Approved after code review"
    )
    
    logger.info(f"Approval request status: {approval_request['status']}")
    
    # Get current stage
    stage = await model_lifecycle.get_model_stage(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Current stage for version 3: {stage}")
    
    # Add performance test results
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_3["version_id"],
        test_name="performance_tests",
        test_result="pass",
        metrics={
            "latency_ms": 12.5,
            "throughput_qps": 850,
            "memory_mb": 245
        },
        user_id="user-456"
    )
    
    # Request approval for version 3 to move to staging
    approval_request = await model_lifecycle.request_approval(
        model_id=model_id,
        version_id=version_3["version_id"],
        target_stage="staging",
        user_id="user-123",
        comment="Ready for staging environment"
    )
    
    logger.info(f"Created approval request: {approval_request['request_id']}")
    
    # Approve the request as data scientist
    approval_request = await model_lifecycle.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_id="user-789",
        approver_role="data_scientist",
        comment="Approved after validation testing"
    )
    
    # Approve the request as risk manager
    approval_request = await model_lifecycle.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_id="user-101",
        approver_role="risk_manager",
        comment="Risk assessment completed"
    )
    
    logger.info(f"Approval request status: {approval_request['status']}")
    
    # Get current stage
    stage = await model_lifecycle.get_model_stage(
        model_id=model_id,
        version_id=version_3["version_id"]
    )
    
    logger.info(f"Current stage for version 3: {stage}")
    
    # Get models by stage
    staging_models = await model_lifecycle.get_models_by_stage(
        stage="staging",
        limit=10,
        offset=0
    )
    
    logger.info(f"Models in staging stage: {len(staging_models)}")
    for model in staging_models:
        logger.info(f"  - {model['model_name']} ({model['model_id']})")
    
    # Get approval history
    approval_history = await model_lifecycle.get_approval_history(
        model_id=model_id,
        limit=10,
        offset=0
    )
    
    logger.info(f"Approval history: {len(approval_history)} requests")
    for request in approval_history:
        logger.info(f"  - Request {request['request_id']}: {request['current_stage']} -> {request['target_stage']} ({request['status']})")
    
    return model_lifecycle


async def demonstrate_client_usage():
    """Demonstrate usage of the model service client."""
    logger.info("Demonstrating model service client usage...")
    
    # Create client
    client = ModelServiceClient(base_url="http://localhost:8506")
    
    try:
        # List models
        models = await client.list_models()
        
        if not models:
            logger.warning("No models available, skipping client demonstration")
            return
        
        # Use the first model
        model_id = models[0]["model_id"]
        
        # List versions
        versions = await client.list_versions(model_id)
        
        if not versions:
            logger.warning("No versions available, skipping client demonstration")
            return
        
        # Use the latest version
        version_id = versions[0]["version_id"]
        
        # Get model stage
        stage = await client.get_model_stage(model_id, version_id)
        logger.info(f"Current stage for model {model_id}, version {version_id}: {stage}")
        
        # Create a new version
        new_version = await client.create_version(
            model_id=model_id,
            version_name=f"v{datetime.now().strftime('%Y%m%d%H%M%S')}",
            description="Created via client",
            tags=["client-created"],
            metadata={
                "accuracy": 0.88,
                "precision": 0.85,
                "recall": 0.90,
                "f1": 0.87
            }
        )
        
        logger.info(f"Created new version: {new_version['version_name']} ({new_version['version_id']})")
        
        # Request approval
        approval_request = await client.request_approval(
            model_id=model_id,
            version_id=new_version["version_id"],
            target_stage="validation",
            comment="Testing client approval request"
        )
        
        logger.info(f"Created approval request: {approval_request['request_id']}")
        
    except Exception as e:
        logger.error(f"Error demonstrating client usage: {e}")


async def main():
    """Main function."""
    # Create data directories
    os.makedirs("data/models", exist_ok=True)
    os.makedirs("data/versions", exist_ok=True)
    os.makedirs("data/lifecycle", exist_ok=True)
    
    # Create model registry
    model_registry = ModelRegistry(models_dir="data/models")
    
    # Initialize registry
    await model_registry.initialize()
    
    # Create sample model
    model_id = await create_sample_model(model_registry)
    
    # Demonstrate versioning
    model_versioning, version_1, version_2, version_3 = await demonstrate_versioning(model_registry, model_id)
    
    # Demonstrate lifecycle management
    model_lifecycle = await demonstrate_lifecycle(model_registry, model_versioning, model_id, version_1, version_2, version_3)
    
    # Demonstrate client usage (if model service is running)
    try:
        await demonstrate_client_usage()
    except Exception as e:
        logger.warning(f"Could not demonstrate client usage (model service may not be running): {e}")
    
    logger.info("Demonstration completed successfully")


if __name__ == "__main__":
    asyncio.run(main())
