"""
Model Lifecycle Management for Institutional Crypto Trading System

This module implements model lifecycle management functionality.
"""

import asyncio
import json
import logging
import time
import os
from datetime import datetime
from typing import Dict, List, Optional, Union, Any, Set

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelLifecycle:
    """
    Model lifecycle management functionality.
    Manages model lifecycle stages, approvals, and governance.
    """
    
    # Define lifecycle stages
    LIFECYCLE_STAGES = [
        "development",
        "validation",
        "staging",
        "production",
        "deprecated",
        "archived"
    ]
    
    # Define allowed stage transitions
    ALLOWED_TRANSITIONS = {
        "development": ["validation", "archived"],
        "validation": ["staging", "development", "archived"],
        "staging": ["production", "validation", "development", "archived"],
        "production": ["deprecated", "staging", "archived"],
        "deprecated": ["archived"],
        "archived": []
    }
    
    def __init__(
        self,
        model_registry,
        model_versioning,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model lifecycle management.
        
        Args:
            model_registry: Model registry instance
            model_versioning: Model versioning instance
            config: Configuration dictionary
        """
        self.model_registry = model_registry
        self.model_versioning = model_versioning
        self.config = config or {}
        
        # Lifecycle state
        self.model_stages = {}
        self.stage_history = {}
        self.approval_history = {}
        self.governance_rules = {}
        
        # Lifecycle settings
        self.lifecycle_dir = self.config.get("lifecycle_dir", "lifecycle")
        self.require_approval = self.config.get("require_approval", True)
        self.auto_tag_stage = self.config.get("auto_tag_stage", True)
        
        # Create lifecycle directory if it doesn't exist
        os.makedirs(self.lifecycle_dir, exist_ok=True)
        
        # Load governance rules
        self._load_governance_rules()
    
    def _load_governance_rules(self):
        """Load governance rules from configuration."""
        # Load default rules
        self.governance_rules = {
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
                "required_approvers": ["data_scientist", "risk_manager", "compliance_officer"],
                "required_tests": ["unit_tests", "integration_tests", "validation_tests", "performance_tests", "compliance_tests"],
                "auto_transition": False
            },
            "deprecated": {
                "require_approval": True,
                "required_approvers": ["data_scientist", "risk_manager"],
                "required_tests": [],
                "auto_transition": False
            },
            "archived": {
                "require_approval": True,
                "required_approvers": ["data_scientist"],
                "required_tests": [],
                "auto_transition": False
            }
        }
        
        # Override with config rules
        config_rules = self.config.get("governance_rules", {})
        for stage, rules in config_rules.items():
            if stage in self.LIFECYCLE_STAGES:
                if stage not in self.governance_rules:
                    self.governance_rules[stage] = {}
                
                for rule_key, rule_value in rules.items():
                    self.governance_rules[stage][rule_key] = rule_value
    
    async def initialize(self):
        """Initialize the model lifecycle management."""
        # Load existing models
        models = await self.model_registry.list_models()
        
        # Initialize lifecycle state for each model
        for model in models:
            model_id = model.get("model_id")
            
            if model_id:
                # Initialize model stage
                self.model_stages[model_id] = "development"  # Default stage
                
                # Initialize stage history
                self.stage_history[model_id] = []
                
                # Initialize approval history
                self.approval_history[model_id] = []
                
                # Load lifecycle state if available
                lifecycle_file = os.path.join(self.lifecycle_dir, f"{model_id}_lifecycle.json")
                
                if os.path.exists(lifecycle_file):
                    try:
                        with open(lifecycle_file, "r") as f:
                            lifecycle_data = json.load(f)
                            
                            self.model_stages[model_id] = lifecycle_data.get("current_stage", "development")
                            self.stage_history[model_id] = lifecycle_data.get("stage_history", [])
                            self.approval_history[model_id] = lifecycle_data.get("approval_history", [])
                    
                    except Exception as e:
                        logger.error(f"Error loading lifecycle state for model {model_id}: {e}")
        
        logger.info(f"Initialized model lifecycle management with {len(self.model_stages)} models")
    
    async def get_model_stage(
        self,
        model_id: str,
        version_id: Optional[str] = None
    ) -> str:
        """
        Get the current lifecycle stage of a model.
        
        Args:
            model_id: Model ID
            version_id: Version ID (if None, get stage for the model)
            
        Returns:
            str: Lifecycle stage
        """
        # Check if model exists
        if model_id not in self.model_stages:
            raise ValueError(f"Model not found: {model_id}")
        
        if version_id is None:
            # Get stage for the model
            return self.model_stages[model_id]
        else:
            # Get stage for the version
            version_info = await self.model_versioning.get_version(model_id, version_id)
            if not version_info:
                raise ValueError(f"Version not found: {version_id}")
            
            return version_info.get("metadata", {}).get("lifecycle_stage", "development")
    
    async def set_model_stage(
        self,
        model_id: str,
        stage: str,
        version_id: Optional[str] = None,
        user_id: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Set the lifecycle stage of a model.
        
        Args:
            model_id: Model ID
            stage: Lifecycle stage
            version_id: Version ID (if None, set stage for the model)
            user_id: User ID making the change
            comment: Comment for the stage change
            
        Returns:
            Dict: Stage change information
        """
        # Check if model exists
        if model_id not in self.model_stages:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if stage is valid
        if stage not in self.LIFECYCLE_STAGES:
            raise ValueError(f"Invalid lifecycle stage: {stage}")
        
        # Get current stage
        current_stage = await self.get_model_stage(model_id, version_id)
        
        # Check if transition is allowed
        if stage != current_stage and stage not in self.ALLOWED_TRANSITIONS[current_stage]:
            raise ValueError(f"Transition from {current_stage} to {stage} is not allowed")
        
        # Create stage change info
        stage_change = {
            "model_id": model_id,
            "version_id": version_id,
            "previous_stage": current_stage,
            "new_stage": stage,
            "changed_at": time.time(),
            "changed_by": user_id or self.config.get("user_id", "unknown"),
            "comment": comment
        }
        
        if version_id is None:
            # Set stage for the model
            self.model_stages[model_id] = stage
            
            # Add to stage history
            self.stage_history[model_id].append(stage_change)
            
            # Auto-tag latest version if enabled
            if self.auto_tag_stage:
                latest_version = await self.model_versioning.get_latest_version(model_id)
                if latest_version:
                    latest_version_id = latest_version.get("version_id")
                    await self.model_versioning.tag_version(model_id, latest_version_id, f"stage:{stage}")
        else:
            # Set stage for the version
            version_info = await self.model_versioning.get_version(model_id, version_id)
            if not version_info:
                raise ValueError(f"Version not found: {version_id}")
            
            # Update version metadata
            metadata = version_info.get("metadata", {})
            metadata["lifecycle_stage"] = stage
            
            await self.model_versioning.update_version(
                model_id=model_id,
                version_id=version_id,
                metadata=metadata
            )
            
            # Add to stage history
            self.stage_history[model_id].append(stage_change)
            
            # Tag version with stage
            if self.auto_tag_stage:
                await self.model_versioning.tag_version(model_id, version_id, f"stage:{stage}")
        
        # Save lifecycle state
        await self._save_lifecycle_state(model_id)
        
        logger.info(f"Set stage {stage} for model {model_id}" + (f" version {version_id}" if version_id else ""))
        
        return stage_change
    
    async def request_approval(
        self,
        model_id: str,
        version_id: str,
        target_stage: str,
        user_id: Optional[str] = None,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Request approval for a model version to move to a new stage.
        
        Args:
            model_id: Model ID
            version_id: Version ID
            target_stage: Target lifecycle stage
            user_id: User ID making the request
            comment: Comment for the approval request
            
        Returns:
            Dict: Approval request information
        """
        # Check if model exists
        if model_id not in self.model_stages:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if version exists
        version_info = await self.model_versioning.get_version(model_id, version_id)
        if not version_info:
            raise ValueError(f"Version not found: {version_id}")
        
        # Check if stage is valid
        if target_stage not in self.LIFECYCLE_STAGES:
            raise ValueError(f"Invalid lifecycle stage: {target_stage}")
        
        # Get current stage
        current_stage = await self.get_model_stage(model_id, version_id)
        
        # Check if transition is allowed
        if target_stage != current_stage and target_stage not in self.ALLOWED_TRANSITIONS[current_stage]:
            raise ValueError(f"Transition from {current_stage} to {target_stage} is not allowed")
        
        # Check if approval is required
        if not self.governance_rules[target_stage].get("require_approval", False):
            # No approval required, set stage directly
            return await self.set_model_stage(
                model_id=model_id,
                stage=target_stage,
                version_id=version_id,
                user_id=user_id,
                comment=comment
            )
        
        # Create approval request
        approval_request = {
            "request_id": f"req_{int(time.time())}_{model_id}_{version_id}",
            "model_id": model_id,
            "version_id": version_id,
            "current_stage": current_stage,
            "target_stage": target_stage,
            "requested_at": time.time(),
            "requested_by": user_id or self.config.get("user_id", "unknown"),
            "comment": comment,
            "status": "pending",
            "approvals": [],
            "rejections": [],
            "required_approvers": self.governance_rules[target_stage].get("required_approvers", []),
            "required_tests": self.governance_rules[target_stage].get("required_tests", []),
            "test_results": {}
        }
        
        # Add to approval history
        self.approval_history[model_id].append(approval_request)
        
        # Save lifecycle state
        await self._save_lifecycle_state(model_id)
        
        logger.info(f"Requested approval for model {model_id} version {version_id} to move to {target_stage}")
        
        return approval_request
    
    async def approve_request(
        self,
        model_id: str,
        request_id: str,
        approver_id: str,
        approver_role: str,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Approve a stage transition request.
        
        Args:
            model_id: Model ID
            request_id: Approval request ID
            approver_id: Approver user ID
            approver_role: Approver role
            comment: Approval comment
            
        Returns:
            Dict: Updated approval request information
        """
        # Check if model exists
        if model_id not in self.approval_history:
            raise ValueError(f"Model not found: {model_id}")
        
        # Find approval request
        approval_request = None
        for request in self.approval_history[model_id]:
            if request.get("request_id") == request_id:
                approval_request = request
                break
        
        if not approval_request:
            raise ValueError(f"Approval request not found: {request_id}")
        
        # Check if request is still pending
        if approval_request["status"] != "pending":
            raise ValueError(f"Approval request is not pending: {request_id}")
        
        # Check if approver role is required
        required_approvers = approval_request["required_approvers"]
        if approver_role not in required_approvers:
            raise ValueError(f"Approver role {approver_role} is not required for this request")
        
        # Check if approver has already approved
        for approval in approval_request["approvals"]:
            if approval["approver_id"] == approver_id:
                raise ValueError(f"Approver {approver_id} has already approved this request")
        
        # Add approval
        approval = {
            "approver_id": approver_id,
            "approver_role": approver_role,
            "approved_at": time.time(),
            "comment": comment
        }
        
        approval_request["approvals"].append(approval)
        
        # Check if all required approvers have approved
        approved_roles = set(a["approver_role"] for a in approval_request["approvals"])
        required_roles = set(required_approvers)
        
        if approved_roles.issuperset(required_roles):
            # All required approvers have approved
            approval_request["status"] = "approved"
            
            # Check if all required tests have passed
            required_tests = set(approval_request["required_tests"])
            passed_tests = set(
                test for test, result in approval_request.get("test_results", {}).items()
                if result.get("status") == "passed"
            )
            
            if passed_tests.issuperset(required_tests):
                # All required tests have passed, set stage
                version_id = approval_request["version_id"]
                target_stage = approval_request["target_stage"]
                
                await self.set_model_stage(
                    model_id=model_id,
                    stage=target_stage,
                    version_id=version_id,
                    user_id=approver_id,
                    comment=f"Automatically set stage after approval request {request_id} was approved"
                )
            else:
                # Not all required tests have passed
                logger.info(f"Approval request {request_id} approved, but waiting for tests to pass")
        
        # Save lifecycle state
        await self._save_lifecycle_state(model_id)
        
        logger.info(f"Approved request {request_id} for model {model_id}")
        
        return approval_request
    
    async def reject_request(
        self,
        model_id: str,
        request_id: str,
        rejector_id: str,
        rejector_role: str,
        reason: str
    ) -> Dict:
        """
        Reject a stage transition request.
        
        Args:
            model_id: Model ID
            request_id: Approval request ID
            rejector_id: Rejector user ID
            rejector_role: Rejector role
            reason: Rejection reason
            
        Returns:
            Dict: Updated approval request information
        """
        # Check if model exists
        if model_id not in self.approval_history:
            raise ValueError(f"Model not found: {model_id}")
        
        # Find approval request
        approval_request = None
        for request in self.approval_history[model_id]:
            if request.get("request_id") == request_id:
                approval_request = request
                break
        
        if not approval_request:
            raise ValueError(f"Approval request not found: {request_id}")
        
        # Check if request is still pending
        if approval_request["status"] != "pending":
            raise ValueError(f"Approval request is not pending: {request_id}")
        
        # Add rejection
        rejection = {
            "rejector_id": rejector_id,
            "rejector_role": rejector_role,
            "rejected_at": time.time(),
            "reason": reason
        }
        
        approval_request["rejections"].append(rejection)
        approval_request["status"] = "rejected"
        
        # Save lifecycle state
        await self._save_lifecycle_state(model_id)
        
        logger.info(f"Rejected request {request_id} for model {model_id}")
        
        return approval_request
    
    async def add_test_result(
        self,
        model_id: str,
        request_id: str,
        test_name: str,
        status: str,
        details: Optional[Dict] = None
    ) -> Dict:
        """
        Add a test result to an approval request.
        
        Args:
            model_id: Model ID
            request_id: Approval request ID
            test_name: Test name
            status: Test status (passed, failed)
            details: Test details
            
        Returns:
            Dict: Updated approval request information
        """
        # Check if model exists
        if model_id not in self.approval_history:
            raise ValueError(f"Model not found: {model_id}")
        
        # Find approval request
        approval_request = None
        for request in self.approval_history[model_id]:
            if request.get("request_id") == request_id:
                approval_request = request
                break
        
        if not approval_request:
            raise ValueError(f"Approval request not found: {request_id}")
        
        # Check if request is still pending
        if approval_request["status"] != "pending":
            raise ValueError(f"Approval request is not pending: {request_id}")
        
        # Add test result
        test_result = {
            "test_name": test_name,
            "status": status,
            "details": details or {},
            "timestamp": time.time()
        }
        
        if "test_results" not in approval_request:
            approval_request["test_results"] = {}
        
        approval_request["test_results"][test_name] = test_result
        
        # Check if all required tests have passed and all required approvers have approved
        required_tests = set(approval_request["required_tests"])
        passed_tests = set(
            test for test, result in approval_request["test_results"].items()
            if result.get("status") == "passed"
        )
        
        approved_roles = set(a["approver_role"] for a in approval_request["approvals"])
        required_roles = set(approval_request["required_approvers"])
        
        if passed_tests.issuperset(required_tests) and approved_roles.issuperset(required_roles):
            # All required tests have passed and all required approvers have approved
            approval_request["status"] = "approved"
            
            # Set stage
            version_id = approval_request["version_id"]
            target_stage = approval_request["target_stage"]
            
            await self.set_model_stage(
                model_id=model_id,
                stage=target_stage,
                version_id=version_id,
                user_id=self.config.get("user_id", "system"),
                comment=f"Automatically set stage after approval request {request_id} was approved and all tests passed"
            )
        
        # Save lifecycle state
        await self._save_lifecycle_state(model_id)
        
        logger.info(f"Added test result for {test_name} to request {request_id} for model {model_id}")
        
        return approval_request
    
    async def get_approval_requests(
        self,
        model_id: str,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get approval requests for a model.
        
        Args:
            model_id: Model ID
            status: Filter by status (pending, approved, rejected)
            limit: Maximum number of requests to return
            offset: Offset for pagination
            
        Returns:
            List[Dict]: Approval requests
        """
        # Check if model exists
        if model_id not in self.approval_history:
            return []
        
        # Get approval requests
        requests = self.approval_history[model_id]
        
        # Filter by status
        if status:
            requests = [r for r in requests if r.get("status") == status]
        
        # Sort by request time
        requests.sort(key=lambda r: r.get("requested_at", 0), reverse=True)
        
        # Apply pagination
        requests = requests[offset:offset+limit]
        
        return requests
    
    async def get_stage_history(
        self,
        model_id: str,
        version_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get stage history for a model.
        
        Args:
            model_id: Model ID
            version_id: Filter by version ID
            limit: Maximum number of entries to return
            offset: Offset for pagination
            
        Returns:
            List[Dict]: Stage history
        """
        # Check if model exists
        if model_id not in self.stage_history:
            return []
        
        # Get stage history
        history = self.stage_history[model_id]
        
        # Filter by version ID
        if version_id:
            history = [h for h in history if h.get("version_id") == version_id]
        
        # Sort by change time
        history.sort(key=lambda h: h.get("changed_at", 0), reverse=True)
        
        # Apply pagination
        history = history[offset:offset+limit]
        
        return history
    
    async def get_governance_rules(
        self,
        stage: Optional[str] = None
    ) -> Dict:
        """
        Get governance rules.
        
        Args:
            stage: Filter by stage
            
        Returns:
            Dict: Governance rules
        """
        if stage:
            return self.governance_rules.get(stage, {})
        else:
            return self.governance_rules
    
    async def update_governance_rules(
        self,
        stage: str,
        rules: Dict
    ) -> Dict:
        """
        Update governance rules for a stage.
        
        Args:
            stage: Lifecycle stage
            rules: Governance rules
            
        Returns:
            Dict: Updated governance rules
        """
        # Check if stage is valid
        if stage not in self.LIFECYCLE_STAGES:
            raise ValueError(f"Invalid lifecycle stage: {stage}")
        
        # Update rules
        if stage not in self.governance_rules:
            self.governance_rules[stage] = {}
        
        for rule_key, rule_value in rules.items():
            self.governance_rules[stage][rule_key] = rule_value
        
        # Save governance rules
        governance_file = os.path.join(self.lifecycle_dir, "governance_rules.json")
        
        try:
            with open(governance_file, "w") as f:
                json.dump(self.governance_rules, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving governance rules: {e}")
        
        logger.info(f"Updated governance rules for stage {stage}")
        
        return self.governance_rules[stage]
    
    async def _save_lifecycle_state(self, model_id: str):
        """
        Save lifecycle state to disk.
        
        Args:
            model_id: Model ID
        """
        # Create lifecycle data
        lifecycle_data = {
            "model_id": model_id,
            "current_stage": self.model_stages.get(model_id, "development"),
            "stage_history": self.stage_history.get(model_id, []),
            "approval_history": self.approval_history.get(model_id, [])
        }
        
        # Save to file
        lifecycle_file = os.path.join(self.lifecycle_dir, f"{model_id}_lifecycle.json")
        
        try:
            with open(lifecycle_file, "w") as f:
                json.dump(lifecycle_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving lifecycle state for model {model_id}: {e}")
    
    async def get_models_by_stage(
        self,
        stage: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get models by lifecycle stage.
        
        Args:
            stage: Lifecycle stage
            limit: Maximum number of models to return
            offset: Offset for pagination
            
        Returns:
            List[Dict]: Models in the specified stage
        """
        # Check if stage is valid
        if stage not in self.LIFECYCLE_STAGES:
            raise ValueError(f"Invalid lifecycle stage: {stage}")
        
        # Get models in the specified stage
        model_ids = [
            model_id for model_id, model_stage in self.model_stages.items()
            if model_stage == stage
        ]
        
        # Apply pagination
        model_ids = model_ids[offset:offset+limit]
        
        # Get model info
        models = []
        
        for model_id in model_ids:
            model_info = await self.model_registry.get_model(model_id)
            if model_info:
                models.append(model_info)
        
        return models
    
    async def get_production_models(
        self,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get models in production.
        
        Args:
            limit: Maximum number of models to return
            offset: Offset for pagination
            
        Returns:
            List[Dict]: Models in production
        """
        return await self.get_models_by_stage("production", limit, offset)
    
    async def deprecate_model(
        self,
        model_id: str,
        user_id: Optional[str] = None,
        reason: Optional[str] = None
    ) -> Dict:
        """
        Deprecate a model.
        
        Args:
            model_id: Model ID
            user_id: User ID making the change
            reason: Reason for deprecation
            
        Returns:
            Dict: Stage change information
        """
        # Check if model exists
        if model_id not in self.model_stages:
            raise ValueError(f"Model not found: {model_id}")
        
        # Get current stage
        current_stage = self.model_stages[model_id]
        
        # Check if model is already deprecated or archived
        if current_stage in ["deprecated", "archived"]:
            raise ValueError(f"Model is already {current_stage}")
        
        # Check if transition is allowed
        if "deprecated" not in self.ALLOWED_TRANSITIONS[current_stage]:
            raise ValueError(f"Transition from {current_stage} to deprecated is not allowed")
        
        # Set stage to deprecated
        return await self.set_model_stage(
            model_id=model_id,
            stage="deprecated",
            user_id=user_id,
            comment=reason or "Model deprecated"
        )
    
    async def archive_model(
        self,
        model_id: str,
        user_id: Optional[str] = None,
        reason: Optional[str] = None
    ) -> Dict:
        """
        Archive a model.
        
        Args:
            model_id: Model ID
            user_id: User ID making the change
            reason: Reason for archiving
            
        Returns:
            Dict: Stage change information
        """
        # Check if model exists
        if model_id not in self.model_stages:
            raise ValueError(f"Model not found: {model_id}")
        
        # Get current stage
        current_stage = self.model_stages[model_id]
        
        # Check if model is already archived
        if current_stage == "archived":
            raise ValueError("Model is already archived")
        
        # Check if transition is allowed
        if "archived" not in self.ALLOWED_TRANSITIONS[current_stage]:
            raise ValueError(f"Transition from {current_stage} to archived is not allowed")
        
        # Set stage to archived
        return await self.set_model_stage(
            model_id=model_id,
            stage="archived",
            user_id=user_id,
            comment=reason or "Model archived"
        )
