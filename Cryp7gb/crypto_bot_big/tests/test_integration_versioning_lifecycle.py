#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Integration tests for model versioning and lifecycle management components.
Tests the interaction between the model service and client.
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

import pytest
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import aiohttp
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import model service components
from src.services.model.model_registry import ModelRegistry
from src.services.model.model_loader import ModelLoader
from src.services.model.model_versioning import ModelVersioning
from src.services.model.model_lifecycle import ModelLifecycle
from src.services.model.model_service import ModelService
from src.services.model.model_service_client import ModelServiceClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SimpleModel(nn.Module):
    """Simple model for testing."""
    
    def __init__(self, input_size=10, hidden_size=64, output_size=1):
        """Initialize the model."""
        super(SimpleModel, self).__init__()
        
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(hidden_size, output_size)
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x):
        """Forward pass."""
        x = self.fc1(x)
        x = self.relu(x)
        x = self.fc2(x)
        x = self.sigmoid(x)
        return x


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def model_service(temp_dir):
    """Create a model service for testing."""
    # Create model service
    service = ModelService(
        config={
            'host': 'localhost',
            'port': 8506,
            'models_dir': os.path.join(temp_dir, 'models'),
            'versioning': {
                'version_dir': os.path.join(temp_dir, 'versions'),
                'max_versions_per_model': 10,
                'auto_version': True
            },
            'lifecycle': {
                'lifecycle_dir': os.path.join(temp_dir, 'lifecycle'),
                'require_approval': True,
                'auto_tag_stage': True
            }
        }
    )
    
    # Create test client
    client = TestClient(service.app)
    
    return service, client


@pytest.fixture
async def model_service_client(temp_dir):
    """Create a model service client for testing."""
    # Create model service
    service = ModelService(
        config={
            'host': 'localhost',
            'port': 8506,
            'models_dir': os.path.join(temp_dir, 'models'),
            'versioning': {
                'version_dir': os.path.join(temp_dir, 'versions'),
                'max_versions_per_model': 10,
                'auto_version': True
            },
            'lifecycle': {
                'lifecycle_dir': os.path.join(temp_dir, 'lifecycle'),
                'require_approval': True,
                'auto_tag_stage': True
            }
        }
    )
    
    # Initialize service
    await service.initialize()
    
    # Create client
    client = ModelServiceClient(
        host='localhost',
        port=8506
    )
    
    # Connect client
    await client.connect()
    
    yield service, client
    
    # Close client
    await client.close()
    
    # Stop service
    await service.stop()


@pytest.fixture
async def registered_model(model_service_client):
    """Register a model for testing."""
    service, client = model_service_client
    
    # Create model
    model = SimpleModel()
    
    # Serialize model
    buffer = BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    model_info = await client.register_model(
        model_name="test_model",
        model_type="pytorch",
        model_data=model_data,
        description="Test model",
        metadata={"test": True}
    )
    
    return model_info


@pytest.mark.asyncio
async def test_versioning_integration(model_service_client, registered_model):
    """Test versioning integration."""
    service, client = model_service_client
    model_id = registered_model["model_id"]
    
    # Create version
    version_1 = await client.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Initial version",
        tags=["initial", "baseline"],
        metadata={
            "accuracy": 0.82,
            "precision": 0.79,
            "recall": 0.85,
            "f1": 0.82
        }
    )
    
    # Check version info
    assert version_1["model_id"] == model_id
    assert version_1["version_name"] == "v1.0.0"
    assert version_1["description"] == "Initial version"
    assert "initial" in version_1["tags"]
    assert "baseline" in version_1["tags"]
    assert version_1["metadata"]["accuracy"] == 0.82
    
    # Create second version
    version_2 = await client.create_version(
        model_id=model_id,
        version_name="v1.1.0",
        description="Improved version",
        tags=["improved"],
        metadata={
            "accuracy": 0.87,
            "precision": 0.84,
            "recall": 0.89,
            "f1": 0.86
        }
    )
    
    # List versions
    versions = await client.list_versions(model_id)
    
    # Check versions
    assert len(versions) == 2
    assert versions[0]["version_id"] == version_2["version_id"]  # Sorted by created_at desc
    assert versions[1]["version_id"] == version_1["version_id"]
    
    # Tag version
    await client.tag_version(
        model_id=model_id,
        version_id=version_2["version_id"],
        tag="production-candidate"
    )
    
    # Get version by tag
    tagged_version = await client.get_version_by_tag(
        model_id=model_id,
        tag="production-candidate"
    )
    
    # Check tagged version
    assert tagged_version is not None
    assert tagged_version["version_id"] == version_2["version_id"]
    
    # Compare versions
    comparison = await client.compare_versions(
        model_id=model_id,
        version_id_1=version_1["version_id"],
        version_id_2=version_2["version_id"],
        metrics=["accuracy", "precision", "recall", "f1"]
    )
    
    # Check comparison
    assert comparison["accuracy"]["version_1"] == 0.82
    assert comparison["accuracy"]["version_2"] == 0.87
    assert comparison["accuracy"]["diff"] == 0.05
    assert comparison["f1"]["version_1"] == 0.82
    assert comparison["f1"]["version_2"] == 0.86
    assert comparison["f1"]["diff"] == 0.04


@pytest.mark.asyncio
async def test_lifecycle_integration(model_service_client, registered_model):
    """Test lifecycle integration."""
    service, client = model_service_client
    model_id = registered_model["model_id"]
    
    # Create version
    version = await client.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Initial version",
        tags=["initial"],
        metadata={
            "accuracy": 0.85,
            "precision": 0.82,
            "recall": 0.87,
            "f1": 0.84
        }
    )
    
    # Set stage
    stage_change = await client.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version["version_id"],
        comment="Initial development stage"
    )
    
    # Check stage change
    assert stage_change["model_id"] == model_id
    assert stage_change["version_id"] == version["version_id"]
    assert stage_change["stage"] == "development"
    assert stage_change["comment"] == "Initial development stage"
    
    # Get current stage
    current_stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version["version_id"]
    )
    
    # Check current stage
    assert current_stage == "development"
    
    # Add test result
    test_result = await client.add_test_result(
        model_id=model_id,
        version_id=version["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={
            "passed": 42,
            "failed": 0,
            "skipped": 2
        }
    )
    
    # Check test result
    assert test_result["model_id"] == model_id
    assert test_result["version_id"] == version["version_id"]
    assert test_result["test_name"] == "unit_tests"
    assert test_result["test_result"] == "pass"
    assert test_result["metrics"]["passed"] == 42
    
    # Request approval
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version["version_id"],
        target_stage="validation",
        comment="Ready for validation"
    )
    
    # Check approval request
    assert approval_request["model_id"] == model_id
    assert approval_request["version_id"] == version["version_id"]
    assert approval_request["current_stage"] == "development"
    assert approval_request["target_stage"] == "validation"
    assert approval_request["comment"] == "Ready for validation"
    assert approval_request["status"] == "pending"
    
    # Approve request
    updated_request = await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Looks good"
    )
    
    # Check updated request
    assert updated_request["status"] == "approved"
    assert len(updated_request["approvals"]) == 1
    assert updated_request["approvals"][0]["approver_role"] == "data_scientist"
    assert updated_request["approvals"][0]["comment"] == "Looks good"
    
    # Get current stage (should be updated after approval)
    current_stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version["version_id"]
    )
    
    # Check current stage
    assert current_stage == "validation"
    
    # Get models by stage
    models = await client.get_models_by_stage("validation")
    
    # Check models
    assert len(models) == 1
    assert models[0]["model_id"] == model_id


@pytest.mark.asyncio
async def test_full_lifecycle_workflow(model_service_client, registered_model):
    """Test full lifecycle workflow."""
    service, client = model_service_client
    model_id = registered_model["model_id"]
    
    # Create version
    version = await client.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Initial version",
        tags=["initial"],
        metadata={
            "accuracy": 0.85,
            "precision": 0.82,
            "recall": 0.87,
            "f1": 0.84
        }
    )
    
    # Set initial stage
    await client.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version["version_id"],
        comment="Initial development stage"
    )
    
    # Add test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={
            "passed": 42,
            "failed": 0,
            "skipped": 2
        }
    )
    
    # Request approval for validation
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version["version_id"],
        target_stage="validation",
        comment="Ready for validation"
    )
    
    # Approve request
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved for validation"
    )
    
    # Add validation test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version["version_id"],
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
        version_id=version["version_id"],
        test_name="validation_tests",
        test_result="pass",
        metrics={
            "accuracy": 0.85,
            "precision": 0.82,
            "recall": 0.87,
            "f1": 0.84
        }
    )
    
    # Request approval for staging
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version["version_id"],
        target_stage="staging",
        comment="Ready for staging"
    )
    
    # Approve request as data scientist
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved by data scientist"
    )
    
    # Approve request as risk manager
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="risk_manager",
        comment="Approved by risk manager"
    )
    
    # Add performance test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version["version_id"],
        test_name="performance_tests",
        test_result="pass",
        metrics={
            "latency_ms": 12.5,
            "throughput_qps": 850,
            "memory_mb": 245
        }
    )
    
    # Request approval for production
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version["version_id"],
        target_stage="production",
        comment="Ready for production"
    )
    
    # Approve request as data scientist
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="data_scientist",
        comment="Approved by data scientist"
    )
    
    # Approve request as risk manager
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="risk_manager",
        comment="Approved by risk manager"
    )
    
    # Approve request as head trader
    await client.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_role="head_trader",
        comment="Approved by head trader"
    )
    
    # Get current stage
    current_stage = await client.get_model_stage(
        model_id=model_id,
        version_id=version["version_id"]
    )
    
    # Check current stage
    assert current_stage == "production"
    
    # Get stage history
    stage_history = await client.get_stage_history(model_id)
    
    # Check stage history
    assert len(stage_history) >= 4  # development, validation, staging, production
    
    # Get approval history
    approval_history = await client.get_approval_history(model_id)
    
    # Check approval history
    assert len(approval_history) >= 3  # validation, staging, production
    
    # Deprecate model
    await client.deprecate_model(
        model_id=model_id,
        reason="Replaced by better model"
    )
    
    # Get current stage
    current_stage = await client.get_model_stage(model_id)
    
    # Check current stage
    assert current_stage == "deprecated"
    
    # Archive model
    await client.archive_model(
        model_id=model_id,
        reason="No longer needed"
    )
    
    # Get current stage
    current_stage = await client.get_model_stage(model_id)
    
    # Check current stage
    assert current_stage == "archived"
