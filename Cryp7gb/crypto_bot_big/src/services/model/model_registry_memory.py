"""
In-Memory Model Registry for Institutional Crypto Trading System

This module provides an in-memory implementation of the model registry
for use when a database is not available.
"""

import os
import time
import uuid
import logging
import json
import aiofiles
from typing import Dict, List, Optional, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InMemoryModelRegistry:
    """
    In-memory implementation of the model registry.
    """
    
    def __init__(self, models_dir: str = "data/models"):
        """
        Initialize the in-memory model registry.
        
        Args:
            models_dir: Directory for storing model files
        """
        self.models_dir = models_dir
        self.models = {}
        
    async def initialize(self):
        """Initialize the model registry."""
        logger.info("Initializing in-memory model registry...")
        
        # Create models directory if it doesn't exist
        os.makedirs(self.models_dir, exist_ok=True)
        
        # Load existing models from disk
        await self._load_models_from_disk()
        
        logger.info("In-memory model registry initialized successfully")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up in-memory model registry...")
        
        # Save models to disk
        await self._save_models_to_disk()
        
        logger.info("In-memory model registry cleaned up successfully")
    
    async def _load_models_from_disk(self):
        """Load models from disk."""
        # Check if models.json exists
        models_json_path = os.path.join(self.models_dir, "models.json")
        if os.path.exists(models_json_path):
            try:
                async with aiofiles.open(models_json_path, "r") as f:
                    content = await f.read()
                    self.models = json.loads(content)
                logger.info(f"Loaded {len(self.models)} models from disk")
            except Exception as e:
                logger.error(f"Error loading models from disk: {e}")
                self.models = {}
    
    async def _save_models_to_disk(self):
        """Save models to disk."""
        # Save models.json
        models_json_path = os.path.join(self.models_dir, "models.json")
        try:
            async with aiofiles.open(models_json_path, "w") as f:
                await f.write(json.dumps(self.models, indent=2))
            logger.info(f"Saved {len(self.models)} models to disk")
        except Exception as e:
            logger.error(f"Error saving models to disk: {e}")
    
    async def register_model(
        self,
        model_name: str,
        model_type: str,
        model_data: bytes,
        description: Optional[str] = None,
        metadata: Optional[Dict] = None,
        version: Optional[str] = None
    ) -> str:
        """
        Register a new model.
        
        Args:
            model_name: Name of the model
            model_type: Type of the model (e.g., pytorch, tensorflow, sklearn)
            model_data: Model data as bytes
            description: Model description
            metadata: Model metadata
            version: Model version
            
        Returns:
            str: Model ID
        """
        # Generate model ID
        model_id = str(uuid.uuid4())
        
        # Set version if not provided
        if not version:
            version = "1.0.0"
        
        # Set metadata if not provided
        if not metadata:
            metadata = {}
        
        # Set current time
        current_time = time.time()
        
        # Create model path
        model_path = os.path.join(self.models_dir, f"{model_id}.model")
        
        # Save model data
        async with aiofiles.open(model_path, "wb") as f:
            await f.write(model_data)
        
        # Create model record
        model = {
            "id": model_id,
            "name": model_name,
            "type": model_type,
            "version": version,
            "description": description,
            "metadata": metadata,
            "path": model_path,
            "created_at": current_time,
            "updated_at": current_time
        }
        
        # Add model to registry
        self.models[model_id] = model
        
        # Save models to disk
        await self._save_models_to_disk()
        
        logger.info(f"Registered model: {model_id} ({model_name})")
        
        return model_id
    
    async def get_model(self, model_id: str) -> Optional[Dict]:
        """
        Get model information.
        
        Args:
            model_id: Model ID
            
        Returns:
            Optional[Dict]: Model information or None if not found
        """
        return self.models.get(model_id)
    
    async def get_model_data(self, model_id: str) -> Optional[bytes]:
        """
        Get model data.
        
        Args:
            model_id: Model ID
            
        Returns:
            Optional[bytes]: Model data or None if not found
        """
        model = self.models.get(model_id)
        if not model:
            return None
        
        model_path = model["path"]
        if not os.path.exists(model_path):
            logger.error(f"Model file not found: {model_path}")
            return None
        
        try:
            async with aiofiles.open(model_path, "rb") as f:
                return await f.read()
        except Exception as e:
            logger.error(f"Error reading model data: {e}")
            return None
    
    async def list_models(self) -> List[Dict]:
        """
        List all models.
        
        Returns:
            List[Dict]: List of model information
        """
        return list(self.models.values())
    
    async def update_model(
        self,
        model_id: str,
        **kwargs
    ) -> bool:
        """
        Update model information.
        
        Args:
            model_id: Model ID
            **kwargs: Fields to update
            
        Returns:
            bool: Success status
        """
        model = self.models.get(model_id)
        if not model:
            return False
        
        # Update fields
        for key, value in kwargs.items():
            if key in model:
                model[key] = value
        
        # Update timestamp
        model["updated_at"] = time.time()
        
        # Save models to disk
        await self._save_models_to_disk()
        
        logger.info(f"Updated model: {model_id}")
        
        return True
    
    async def delete_model(self, model_id: str) -> bool:
        """
        Delete a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            bool: Success status
        """
        model = self.models.get(model_id)
        if not model:
            return False
        
        # Delete model file
        model_path = model["path"]
        if os.path.exists(model_path):
            try:
                os.remove(model_path)
            except Exception as e:
                logger.error(f"Error deleting model file: {e}")
        
        # Remove model from registry
        del self.models[model_id]
        
        # Save models to disk
        await self._save_models_to_disk()
        
        logger.info(f"Deleted model: {model_id}")
        
        return True
