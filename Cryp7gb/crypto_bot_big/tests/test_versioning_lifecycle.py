#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Unit tests for model versioning and lifecycle management components.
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

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import model service components
from src.services.model.model_registry import ModelRegistry
from src.services.model.model_loader import ModelLoader
from src.services.model.model_versioning import ModelVersioning
from src.services.model.model_lifecycle import ModelLifecycle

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
async def model_registry():
    """Create a temporary model registry for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        registry = ModelRegistry(models_dir=temp_dir)
        await registry.initialize()
        yield registry


@pytest.fixture
async def model_id(model_registry):
    """Create a test model and return its ID."""
    # Create model
    model = SimpleModel()
    
    # Serialize model
    buffer = BytesIO()
    torch.save(model, buffer)
    model_data = buffer.getvalue()
    
    # Register model
    model_id = await model_registry.register_model(
        model_name="test_model",
        model_type="pytorch",
        model_data=model_data,
        description="Test model",
        metadata={"test": True}
    )
    
    return model_id


@pytest.fixture
async def model_versioning(model_registry):
    """Create a model versioning instance for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        versioning = ModelVersioning(
            model_registry=model_registry,
            config={
                "version_dir": temp_dir,
                "max_versions_per_model": 10,
                "auto_version": True
            }
        )
        await versioning.initialize()
        yield versioning


@pytest.fixture
async def model_lifecycle(model_registry, model_versioning):
    """Create a model lifecycle instance for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        lifecycle = ModelLifecycle(
            model_registry=model_registry,
            model_versioning=model_versioning,
            config={
                "lifecycle_dir": temp_dir,
                "require_approval": True,
                "auto_tag_stage": True
            }
        )
        await lifecycle.initialize()
        yield lifecycle


@pytest.mark.asyncio
async def test_create_version(model_registry, model_versioning, model_id):
    """Test creating a model version."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test", "initial"],
        metadata={"accuracy": 0.85}
    )
    
    # Check version info
    assert version_info["model_id"] == model_id
    assert version_info["version_name"] == "v1.0.0"
    assert version_info["description"] == "Test version"
    assert "test" in version_info["tags"]
    assert "initial" in version_info["tags"]
    assert version_info["metadata"]["accuracy"] == 0.85
    
    # List versions
    versions = await model_versioning.list_versions(model_id)
    
    # Check that version is in list
    assert len(versions) == 1
    assert versions[0]["version_id"] == version_info["version_id"]


@pytest.mark.asyncio
async def test_update_version(model_registry, model_versioning, model_id):
    """Test updating a model version."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Update version
    updated_version = await model_versioning.update_version(
        model_id=model_id,
        version_id=version_info["version_id"],
        description="Updated description",
        tags=["test", "updated"],
        metadata={"accuracy": 0.87, "precision": 0.84}
    )
    
    # Check updated info
    assert updated_version["description"] == "Updated description"
    assert "updated" in updated_version["tags"]
    assert updated_version["metadata"]["accuracy"] == 0.87
    assert updated_version["metadata"]["precision"] == 0.84


@pytest.mark.asyncio
async def test_tag_version(model_registry, model_versioning, model_id):
    """Test tagging a model version."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Tag version
    await model_versioning.tag_version(
        model_id=model_id,
        version_id=version_info["version_id"],
        tag="production"
    )
    
    # Get version by tag
    tagged_version = await model_versioning.get_version_by_tag(
        model_id=model_id,
        tag="production"
    )
    
    # Check tagged version
    assert tagged_version is not None
    assert tagged_version["version_id"] == version_info["version_id"]


@pytest.mark.asyncio
async def test_compare_versions(model_registry, model_versioning, model_id):
    """Test comparing model versions."""
    # Create first version
    version_1 = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="First version",
        tags=["test"],
        metadata={"accuracy": 0.85, "precision": 0.82, "recall": 0.87, "f1": 0.84}
    )
    
    # Create second version
    version_2 = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.1.0",
        description="Second version",
        tags=["test"],
        metadata={"accuracy": 0.89, "precision": 0.86, "recall": 0.91, "f1": 0.88}
    )
    
    # Compare versions
    comparison = await model_versioning.compare_versions(
        model_id=model_id,
        version_id_1=version_1["version_id"],
        version_id_2=version_2["version_id"],
        metrics=["accuracy", "precision", "recall", "f1"]
    )
    
    # Check comparison results
    assert comparison["accuracy"]["version_1"] == 0.85
    assert comparison["accuracy"]["version_2"] == 0.89
    assert comparison["accuracy"]["diff"] == 0.04
    assert comparison["f1"]["version_1"] == 0.84
    assert comparison["f1"]["version_2"] == 0.88
    assert comparison["f1"]["diff"] == 0.04


@pytest.mark.asyncio
async def test_set_model_stage(model_registry, model_versioning, model_lifecycle, model_id):
    """Test setting model lifecycle stage."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set stage
    stage_change = await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Initial stage"
    )
    
    # Check stage change
    assert stage_change["model_id"] == model_id
    assert stage_change["version_id"] == version_info["version_id"]
    assert stage_change["stage"] == "development"
    assert stage_change["user_id"] == "test-user"
    assert stage_change["comment"] == "Initial stage"
    
    # Get current stage
    current_stage = await model_lifecycle.get_model_stage(
        model_id=model_id,
        version_id=version_info["version_id"]
    )
    
    # Check current stage
    assert current_stage == "development"


@pytest.mark.asyncio
async def test_request_approval(model_registry, model_versioning, model_lifecycle, model_id):
    """Test requesting approval for stage transition."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set initial stage
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Initial stage"
    )
    
    # Add test result
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_info["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={"passed": 42, "failed": 0},
        user_id="test-user"
    )
    
    # Request approval
    approval_request = await model_lifecycle.request_approval(
        model_id=model_id,
        version_id=version_info["version_id"],
        target_stage="validation",
        user_id="test-user",
        comment="Ready for validation"
    )
    
    # Check approval request
    assert approval_request["model_id"] == model_id
    assert approval_request["version_id"] == version_info["version_id"]
    assert approval_request["current_stage"] == "development"
    assert approval_request["target_stage"] == "validation"
    assert approval_request["requested_by"] == "test-user"
    assert approval_request["comment"] == "Ready for validation"
    assert approval_request["status"] == "pending"
    
    # Get approval requests
    requests = await model_lifecycle.get_approval_requests(
        model_id=model_id,
        status="pending"
    )
    
    # Check requests
    assert len(requests) == 1
    assert requests[0]["request_id"] == approval_request["request_id"]


@pytest.mark.asyncio
async def test_approve_request(model_registry, model_versioning, model_lifecycle, model_id):
    """Test approving a stage transition request."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set initial stage
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="development",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Initial stage"
    )
    
    # Add test result
    await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_info["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={"passed": 42, "failed": 0},
        user_id="test-user"
    )
    
    # Request approval
    approval_request = await model_lifecycle.request_approval(
        model_id=model_id,
        version_id=version_info["version_id"],
        target_stage="validation",
        user_id="test-user",
        comment="Ready for validation"
    )
    
    # Approve request
    updated_request = await model_lifecycle.approve_request(
        model_id=model_id,
        request_id=approval_request["request_id"],
        approver_id="approver-user",
        approver_role="data_scientist",
        comment="Looks good"
    )
    
    # Check updated request
    assert updated_request["status"] == "approved"
    assert len(updated_request["approvals"]) == 1
    assert updated_request["approvals"][0]["approver_id"] == "approver-user"
    assert updated_request["approvals"][0]["approver_role"] == "data_scientist"
    assert updated_request["approvals"][0]["comment"] == "Looks good"
    
    # Get current stage
    current_stage = await model_lifecycle.get_model_stage(
        model_id=model_id,
        version_id=version_info["version_id"]
    )
    
    # Check current stage (should be updated after approval)
    assert current_stage == "validation"


@pytest.mark.asyncio
async def test_get_models_by_stage(model_registry, model_versioning, model_lifecycle, model_id):
    """Test getting models by lifecycle stage."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set stage
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="validation",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Set to validation"
    )
    
    # Get models by stage
    models = await model_lifecycle.get_models_by_stage(
        stage="validation",
        limit=10,
        offset=0
    )
    
    # Check models
    assert len(models) == 1
    assert models[0]["model_id"] == model_id


@pytest.mark.asyncio
async def test_add_test_result(model_registry, model_versioning, model_lifecycle, model_id):
    """Test adding test results for a model version."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Add test result
    test_result = await model_lifecycle.add_test_result(
        model_id=model_id,
        version_id=version_info["version_id"],
        test_name="unit_tests",
        test_result="pass",
        metrics={"passed": 42, "failed": 0, "skipped": 2},
        user_id="test-user"
    )
    
    # Check test result
    assert test_result["model_id"] == model_id
    assert test_result["version_id"] == version_info["version_id"]
    assert test_result["test_name"] == "unit_tests"
    assert test_result["test_result"] == "pass"
    assert test_result["metrics"]["passed"] == 42
    assert test_result["metrics"]["failed"] == 0
    assert test_result["user_id"] == "test-user"
    
    # Get test results
    test_results = await model_lifecycle.get_test_results(
        model_id=model_id,
        version_id=version_info["version_id"]
    )
    
    # Check test results
    assert len(test_results) == 1
    assert test_results[0]["test_name"] == "unit_tests"
    assert test_results[0]["test_result"] == "pass"


@pytest.mark.asyncio
async def test_deprecate_model(model_registry, model_versioning, model_lifecycle, model_id):
    """Test deprecating a model."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set initial stage
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="production",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Set to production"
    )
    
    # Deprecate model
    stage_change = await model_lifecycle.deprecate_model(
        model_id=model_id,
        user_id="test-user",
        reason="Replaced by better model"
    )
    
    # Check stage change
    assert stage_change["model_id"] == model_id
    assert stage_change["stage"] == "deprecated"
    assert stage_change["user_id"] == "test-user"
    assert stage_change["comment"] == "Replaced by better model"
    
    # Get current stage
    current_stage = await model_lifecycle.get_model_stage(
        model_id=model_id
    )
    
    # Check current stage
    assert current_stage == "deprecated"


@pytest.mark.asyncio
async def test_archive_model(model_registry, model_versioning, model_lifecycle, model_id):
    """Test archiving a model."""
    # Create version
    version_info = await model_versioning.create_version(
        model_id=model_id,
        version_name="v1.0.0",
        description="Test version",
        tags=["test"],
        metadata={"accuracy": 0.85}
    )
    
    # Set initial stage
    await model_lifecycle.set_model_stage(
        model_id=model_id,
        stage="deprecated",
        version_id=version_info["version_id"],
        user_id="test-user",
        comment="Set to deprecated"
    )
    
    # Archive model
    stage_change = await model_lifecycle.archive_model(
        model_id=model_id,
        user_id="test-user",
        reason="No longer needed"
    )
    
    # Check stage change
    assert stage_change["model_id"] == model_id
    assert stage_change["stage"] == "archived"
    assert stage_change["user_id"] == "test-user"
    assert stage_change["comment"] == "No longer needed"
    
    # Get current stage
    current_stage = await model_lifecycle.get_model_stage(
        model_id=model_id
    )
    
    # Check current stage
    assert current_stage == "archived"
