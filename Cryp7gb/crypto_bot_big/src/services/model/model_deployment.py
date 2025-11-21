"""
Model Deployment for Institutional Crypto Trading System

This module implements model deployment and serving functionality.
"""

import asyncio
import json
import logging
import time
import os
from typing import Dict, List, Optional, Set, Tuple, Union, Any
import numpy as np
import pandas as pd
import torch
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelDeployment:
    """
    Model deployment and serving functionality.
    Handles model versioning, deployment, and serving.
    """
    
    def __init__(
        self,
        model_registry,
        model_loader,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model deployment.
        
        Args:
            model_registry: Model registry instance
            model_loader: Model loader instance
            config: Configuration dictionary
        """
        self.model_registry = model_registry
        self.model_loader = model_loader
        self.config = config or {}
        
        # Deployment state
        self.deployed_models = {}
        self.model_versions = {}
        self.deployment_history = {}
        self.active_deployments = {}
        
        # Deployment settings
        self.deployment_dir = self.config.get("deployment_dir", "deployments")
        self.max_concurrent_models = self.config.get("max_concurrent_models", 10)
        self.model_ttl = self.config.get("model_ttl", 3600)  # Time to live in seconds
        
        # Create deployment directory if it doesn't exist
        os.makedirs(self.deployment_dir, exist_ok=True)
    
    async def deploy_model(
        self,
        model_id: str,
        version: Optional[str] = None,
        metadata: Optional[Dict] = None,
        force: bool = False
    ) -> Dict:
        """
        Deploy a model.
        
        Args:
            model_id: Model ID
            version: Model version (if None, use latest)
            metadata: Deployment metadata
            force: Force deployment even if model is already deployed
            
        Returns:
            Dict: Deployment information
        """
        # Check if model exists
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if model is already deployed
        if model_id in self.deployed_models and not force:
            logger.info(f"Model {model_id} is already deployed")
            return self.deployed_models[model_id]
        
        # Generate deployment ID
        deployment_id = str(uuid.uuid4())
        
        # Generate version if not provided
        if version is None:
            version = f"v{int(time.time())}"
        
        # Load model
        try:
            model = await self.model_loader.load_model(
                model_id=model_id,
                model_type=model_info.get("model_type", "pytorch"),
                model_registry=self.model_registry
            )
        except Exception as e:
            logger.error(f"Error loading model {model_id}: {e}")
            raise
        
        # Create deployment info
        deployment_info = {
            "deployment_id": deployment_id,
            "model_id": model_id,
            "model_name": model_info.get("model_name"),
            "model_type": model_info.get("model_type"),
            "version": version,
            "status": "deployed",
            "metadata": metadata or {},
            "created_at": time.time(),
            "updated_at": time.time(),
            "metrics": model_info.get("metrics", {})
        }
        
        # Store deployment info
        self.deployed_models[model_id] = deployment_info
        
        # Store model version
        if model_id not in self.model_versions:
            self.model_versions[model_id] = []
        
        self.model_versions[model_id].append(version)
        
        # Store deployment history
        if model_id not in self.deployment_history:
            self.deployment_history[model_id] = []
        
        self.deployment_history[model_id].append(deployment_info)
        
        # Store active deployment
        self.active_deployments[deployment_id] = {
            "model": model,
            "info": deployment_info,
            "last_used": time.time()
        }
        
        # Check if we need to clean up old deployments
        if len(self.active_deployments) > self.max_concurrent_models:
            await self._cleanup_old_deployments()
        
        logger.info(f"Model {model_id} deployed with version {version}")
        
        return deployment_info
    
    async def undeploy_model(self, model_id: str) -> Dict:
        """
        Undeploy a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dict: Deployment information
        """
        # Check if model is deployed
        if model_id not in self.deployed_models:
            raise ValueError(f"Model not deployed: {model_id}")
        
        # Get deployment info
        deployment_info = self.deployed_models[model_id]
        deployment_id = deployment_info["deployment_id"]
        
        # Update deployment info
        deployment_info["status"] = "undeployed"
        deployment_info["updated_at"] = time.time()
        
        # Remove from deployed models
        del self.deployed_models[model_id]
        
        # Remove from active deployments
        if deployment_id in self.active_deployments:
            del self.active_deployments[deployment_id]
        
        logger.info(f"Model {model_id} undeployed")
        
        return deployment_info
    
    async def get_deployment(self, model_id: str) -> Optional[Dict]:
        """
        Get deployment information.
        
        Args:
            model_id: Model ID
            
        Returns:
            Optional[Dict]: Deployment information
        """
        return self.deployed_models.get(model_id)
    
    async def list_deployments(self) -> List[Dict]:
        """
        List all deployments.
        
        Returns:
            List[Dict]: List of deployment information
        """
        return list(self.deployed_models.values())
    
    async def get_deployment_history(self, model_id: str) -> List[Dict]:
        """
        Get deployment history for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            List[Dict]: Deployment history
        """
        return self.deployment_history.get(model_id, [])
    
    async def get_model_versions(self, model_id: str) -> List[str]:
        """
        Get versions for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            List[str]: Model versions
        """
        return self.model_versions.get(model_id, [])
    
    async def predict(
        self,
        model_id: str,
        features: Union[Dict, List[Dict]],
        version: Optional[str] = None,
        batch: bool = False
    ) -> Dict:
        """
        Make predictions with a deployed model.
        
        Args:
            model_id: Model ID
            features: Features for prediction
            version: Model version (if None, use latest)
            batch: Whether to process as a batch
            
        Returns:
            Dict: Prediction result
        """
        # Check if model is deployed
        if model_id not in self.deployed_models:
            # Try to deploy model
            try:
                await self.deploy_model(model_id)
            except Exception as e:
                logger.error(f"Error deploying model {model_id}: {e}")
                raise ValueError(f"Model not deployed and could not be deployed: {model_id}")
        
        # Get deployment info
        deployment_info = self.deployed_models[model_id]
        deployment_id = deployment_info["deployment_id"]
        
        # Check if version matches
        if version is not None and deployment_info["version"] != version:
            # Try to find deployment with matching version
            matching_deployment = None
            
            for dep_id, dep in self.active_deployments.items():
                if dep["info"]["model_id"] == model_id and dep["info"]["version"] == version:
                    matching_deployment = dep
                    break
            
            if matching_deployment is None:
                # Deploy specific version
                try:
                    await self.deploy_model(model_id, version=version, force=True)
                    deployment_info = self.deployed_models[model_id]
                    deployment_id = deployment_info["deployment_id"]
                except Exception as e:
                    logger.error(f"Error deploying model {model_id} with version {version}: {e}")
                    raise ValueError(f"Model version not found and could not be deployed: {model_id} {version}")
            else:
                # Use existing deployment
                deployment_id = matching_deployment["info"]["deployment_id"]
        
        # Get model
        if deployment_id not in self.active_deployments:
            raise ValueError(f"Deployment not found: {deployment_id}")
        
        model = self.active_deployments[deployment_id]["model"]
        
        # Update last used time
        self.active_deployments[deployment_id]["last_used"] = time.time()
        
        # Make prediction
        try:
            prediction = await self.model_loader.predict(
                model=model,
                model_type=deployment_info["model_type"],
                features=features,
                batch=batch
            )
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error making prediction with model {model_id}: {e}")
            raise
    
    async def _cleanup_old_deployments(self):
        """Clean up old deployments."""
        # Get current time
        current_time = time.time()
        
        # Find deployments to remove
        deployments_to_remove = []
        
        for deployment_id, deployment in self.active_deployments.items():
            # Check if deployment is old
            if current_time - deployment["last_used"] > self.model_ttl:
                deployments_to_remove.append(deployment_id)
        
        # If we still have too many deployments, remove the oldest ones
        if len(self.active_deployments) - len(deployments_to_remove) > self.max_concurrent_models:
            # Sort deployments by last used time
            sorted_deployments = sorted(
                self.active_deployments.items(),
                key=lambda x: x[1]["last_used"]
            )
            
            # Add oldest deployments to remove list
            num_to_remove = len(self.active_deployments) - self.max_concurrent_models
            
            for i in range(num_to_remove):
                if sorted_deployments[i][0] not in deployments_to_remove:
                    deployments_to_remove.append(sorted_deployments[i][0])
        
        # Remove deployments
        for deployment_id in deployments_to_remove:
            # Get model ID
            model_id = self.active_deployments[deployment_id]["info"]["model_id"]
            
            # Check if this is the currently deployed model
            if model_id in self.deployed_models and self.deployed_models[model_id]["deployment_id"] == deployment_id:
                # Don't remove currently deployed models
                continue
            
            # Remove from active deployments
            del self.active_deployments[deployment_id]
            
            logger.info(f"Cleaned up old deployment: {deployment_id}")
    
    async def export_model(
        self,
        model_id: str,
        export_format: str = "onnx",
        target_path: Optional[str] = None,
        version: Optional[str] = None
    ) -> str:
        """
        Export a model to a specific format.
        
        Args:
            model_id: Model ID
            export_format: Export format (onnx, torchscript, etc.)
            target_path: Target path for exported model
            version: Model version (if None, use latest)
            
        Returns:
            str: Path to exported model
        """
        # Check if model exists
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Load model
        try:
            model = await self.model_loader.load_model(
                model_id=model_id,
                model_type=model_info.get("model_type", "pytorch"),
                model_registry=self.model_registry
            )
        except Exception as e:
            logger.error(f"Error loading model {model_id}: {e}")
            raise
        
        # Generate target path if not provided
        if target_path is None:
            # Generate version if not provided
            if version is None:
                version = f"v{int(time.time())}"
            
            # Create target path
            target_path = os.path.join(
                self.deployment_dir,
                f"{model_id}_{version}.{export_format}"
            )
        
        # Export model
        if export_format == "onnx":
            # Export to ONNX format
            try:
                import onnx
                import torch.onnx
                
                # Check if model is a PyTorch model
                if not isinstance(model, torch.nn.Module):
                    raise ValueError(f"Model is not a PyTorch model: {model_id}")
                
                # Create dummy input
                dummy_input = torch.randn(1, 10)  # Adjust input shape as needed
                
                # Export model
                torch.onnx.export(
                    model,
                    dummy_input,
                    target_path,
                    export_params=True,
                    opset_version=11,
                    do_constant_folding=True,
                    input_names=["input"],
                    output_names=["output"],
                    dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}}
                )
                
                # Verify exported model
                onnx_model = onnx.load(target_path)
                onnx.checker.check_model(onnx_model)
                
                logger.info(f"Model {model_id} exported to ONNX format: {target_path}")
                
                return target_path
                
            except ImportError:
                logger.error("ONNX is not installed. Please install it with 'pip install onnx'.")
                raise
            except Exception as e:
                logger.error(f"Error exporting model {model_id} to ONNX format: {e}")
                raise
        
        elif export_format == "torchscript":
            # Export to TorchScript format
            try:
                # Check if model is a PyTorch model
                if not isinstance(model, torch.nn.Module):
                    raise ValueError(f"Model is not a PyTorch model: {model_id}")
                
                # Create dummy input
                dummy_input = torch.randn(1, 10)  # Adjust input shape as needed
                
                # Export model
                scripted_model = torch.jit.trace(model, dummy_input)
                scripted_model.save(target_path)
                
                logger.info(f"Model {model_id} exported to TorchScript format: {target_path}")
                
                return target_path
                
            except Exception as e:
                logger.error(f"Error exporting model {model_id} to TorchScript format: {e}")
                raise
        
        elif export_format == "pickle":
            # Export to pickle format
            try:
                import pickle
                
                # Export model
                with open(target_path, "wb") as f:
                    pickle.dump(model, f)
                
                logger.info(f"Model {model_id} exported to pickle format: {target_path}")
                
                return target_path
                
            except Exception as e:
                logger.error(f"Error exporting model {model_id} to pickle format: {e}")
                raise
        
        else:
            raise ValueError(f"Unsupported export format: {export_format}")
    
    async def import_model(
        self,
        model_path: str,
        model_name: str,
        model_type: str,
        description: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Import a model from a file.
        
        Args:
            model_path: Path to model file
            model_name: Model name
            model_type: Model type
            description: Model description
            metadata: Model metadata
            
        Returns:
            str: Model ID
        """
        # Check if model file exists
        if not os.path.exists(model_path):
            raise ValueError(f"Model file not found: {model_path}")
        
        # Read model file
        with open(model_path, "rb") as f:
            model_data = f.read()
        
        # Register model
        model_id = await self.model_registry.register_model(
            model_name=model_name,
            model_type=model_type,
            model_data=model_data,
            description=description,
            metadata=metadata
        )
        
        logger.info(f"Model imported: {model_id}")
        
        return model_id
    
    async def create_model_bundle(
        self,
        model_id: str,
        version: Optional[str] = None,
        include_data: bool = False
    ) -> str:
        """
        Create a model bundle for deployment.
        
        Args:
            model_id: Model ID
            version: Model version (if None, use latest)
            include_data: Whether to include training data
            
        Returns:
            str: Path to model bundle
        """
        # Check if model exists
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Generate version if not provided
        if version is None:
            version = f"v{int(time.time())}"
        
        # Create bundle directory
        bundle_dir = os.path.join(
            self.deployment_dir,
            f"{model_id}_{version}_bundle"
        )
        
        os.makedirs(bundle_dir, exist_ok=True)
        
        # Export model
        model_path = await self.export_model(
            model_id=model_id,
            export_format="onnx",
            target_path=os.path.join(bundle_dir, "model.onnx"),
            version=version
        )
        
        # Create metadata file
        metadata = {
            "model_id": model_id,
            "model_name": model_info.get("model_name"),
            "model_type": model_info.get("model_type"),
            "version": version,
            "created_at": time.time(),
            "metrics": model_info.get("metrics", {}),
            "metadata": model_info.get("metadata", {})
        }
        
        with open(os.path.join(bundle_dir, "metadata.json"), "w") as f:
            json.dump(metadata, f, indent=2)
        
        # Include training data if requested
        if include_data and "dataset_id" in model_info.get("metadata", {}):
            dataset_id = model_info["metadata"]["dataset_id"]
            
            # TODO: Implement dataset retrieval
            
            # For now, just create a placeholder
            with open(os.path.join(bundle_dir, "data.json"), "w") as f:
                json.dump({"dataset_id": dataset_id}, f, indent=2)
        
        # Create README file
        readme = f"""# Model Bundle: {model_info.get("model_name")}

## Model Information
- Model ID: {model_id}
- Model Name: {model_info.get("model_name")}
- Model Type: {model_info.get("model_type")}
- Version: {version}
- Created At: {time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time()))}

## Files
- model.onnx: Model in ONNX format
- metadata.json: Model metadata
"""
        
        if include_data:
            readme += "- data.json: Training data\n"
        
        with open(os.path.join(bundle_dir, "README.md"), "w") as f:
            f.write(readme)
        
        # Create zip file
        import shutil
        
        bundle_path = f"{bundle_dir}.zip"
        shutil.make_archive(bundle_dir, "zip", bundle_dir)
        
        # Clean up bundle directory
        shutil.rmtree(bundle_dir)
        
        logger.info(f"Model bundle created: {bundle_path}")
        
        return bundle_path
    
    async def deploy_model_bundle(
        self,
        bundle_path: str,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Deploy a model from a bundle.
        
        Args:
            bundle_path: Path to model bundle
            metadata: Deployment metadata
            
        Returns:
            Dict: Deployment information
        """
        # Check if bundle exists
        if not os.path.exists(bundle_path):
            raise ValueError(f"Model bundle not found: {bundle_path}")
        
        # Extract bundle
        import shutil
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Extract bundle
            shutil.unpack_archive(bundle_path, temp_dir, "zip")
            
            # Read metadata
            with open(os.path.join(temp_dir, "metadata.json"), "r") as f:
                bundle_metadata = json.load(f)
            
            # Import model
            model_id = await self.import_model(
                model_path=os.path.join(temp_dir, "model.onnx"),
                model_name=bundle_metadata.get("model_name"),
                model_type=bundle_metadata.get("model_type"),
                description=bundle_metadata.get("description"),
                metadata=bundle_metadata.get("metadata")
            )
            
            # Deploy model
            deployment_info = await self.deploy_model(
                model_id=model_id,
                version=bundle_metadata.get("version"),
                metadata=metadata,
                force=True
            )
            
            return deployment_info
