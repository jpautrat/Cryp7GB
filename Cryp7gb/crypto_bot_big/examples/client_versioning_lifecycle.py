#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Example script demonstrating how to use the model service client
to interact with the versioning and lifecycle management components.
"""

import os
import sys
import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import model service client
from src.services.model.model_service_client import ModelServiceClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def demonstrate_versioning(client, model_id):
    """Demonstrate versioning functionality using the client."""
    logger.info("Demonstrating versioning functionality...")
    
    # Create a new version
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
            "dataset_size": 10000
        }
    )
    
    logger.info(f"Created version: {version_1['version_name']} ({version_1['version_id']})")
    
    # Create second version with improved metrics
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
            "dataset_size": 12000
        }
    )
    
    logger.info(f"Created version: {version_2['version_name']} ({version_2['version_id']})")
    
    # List versions
    versions = await client.list_versions(model_id)
    
    logger.info(f"Model has {len(versions)} versions:")
    for version in versions:
        logger.info(f"  - {version['version_name']} ({version['version_id']}): {version['description']}")
    
    # Tag a version
    await client.tag_version(
        model_id=model_id,
        version_id=version_2["version_id"],
        tag="production-candidate"
    )
    
    logger.info(f"Tagged version {version_2['version_name']} as 'production-candidate'")
    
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
        version_id_2=version_2["version_id"],
        metrics=["accuracy", "precision", "recall", "f1"]
    )
    
    logger.info(f"Version comparison:")
    for metric, values in comparison.items():
        logger.info(f"  - {metric}: {values['version_1']} -> {values['version_2']} (Diff: {values['diff']:.4f})")
    
    return version_1, version_2


async def demonstrate_lifecycle(client, model_id, version_1, version_2):
    """Demonstrate lifecycle management functionality using the client."""
    logger.info("Demonstrating lifecycle management functionality...")
    
    # Set initial stage for versions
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
    
    logger.info(f"Set both versions to 'development' stage")
    
    # Add test results for version 2
    await client.add_test_result(
        model_id=model_id,
        version_id=version_2["version_id"],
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
        version_id=version_2["version_id"],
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
        version_id=version_2["version_id"],
        test_name="validation_tests",
        test_result="pass",
        metrics={
            "accuracy": 0.87,
            "precision": 0.84,
            "recall": 0.89,
            "f1": 0.86
        }
    )
    
    logger.info(f"Added test results for version {version_2['version_name']}")
    
    # Request approval for version 2 to move to validation
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version_2["version_id"],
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
        version_id=version_2["version_id"]
    )
    
    logger.info(f"Current stage for version {version_2['version_name']}: {stage}")
    
    # Add performance test results
    await client.add_test_result(
        model_id=model_id,
        version_id=version_2["version_id"],
        test_name="performance_tests",
        test_result="pass",
        metrics={
            "latency_ms": 12.5,
            "throughput_qps": 850,
            "memory_mb": 245
        }
    )
    
    logger.info(f"Added performance test results for version {version_2['version_name']}")
    
    # Request approval for version 2 to move to staging
    approval_request = await client.request_approval(
        model_id=model_id,
        version_id=version_2["version_id"],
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
        version_id=version_2["version_id"]
    )
    
    logger.info(f"Current stage for version {version_2['version_name']}: {stage}")
    
    # Get models by stage
    staging_models = await client.get_models_by_stage("staging")
    
    logger.info(f"Models in staging stage: {len(staging_models)}")
    for model in staging_models:
        logger.info(f"  - {model['model_name']} ({model['model_id']})")
    
    # Get approval history
    approval_history = await client.get_approval_history(model_id)
    
    logger.info(f"Approval history: {len(approval_history)} requests")
    for request in approval_history:
        logger.info(f"  - Request {request['request_id']}: {request['current_stage']} -> {request['target_stage']} ({request['status']})")


async def main():
    """Main function."""
    # Create model service client
    client = ModelServiceClient(base_url="http://localhost:8506")
    
    try:
        # List available models
        models = await client.list_models()
        
        if not models:
            logger.error("No models available. Please start the model service and register at least one model.")
            return
        
        # Use the first model
        model_id = models[0]["model_id"]
        model_name = models[0]["model_name"]
        
        logger.info(f"Using model: {model_name} ({model_id})")
        
        # Demonstrate versioning
        version_1, version_2 = await demonstrate_versioning(client, model_id)
        
        # Demonstrate lifecycle management
        await demonstrate_lifecycle(client, model_id, version_1, version_2)
        
        logger.info("Client demonstration completed successfully")
        
    except Exception as e:
        logger.error(f"Error during client demonstration: {e}")
        logger.error("Make sure the model service is running on http://localhost:8506")


if __name__ == "__main__":
    asyncio.run(main())
