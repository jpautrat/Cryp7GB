"""
Model Versioning for Institutional Crypto Trading System

This module implements model versioning functionality.
"""

import asyncio
import json
import logging
import time
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Union, Any, Set

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelVersioning:
    """
    Model versioning functionality.
    Manages model versions, tags, and version history.
    """
    
    def __init__(
        self,
        model_registry,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model versioning.
        
        Args:
            model_registry: Model registry instance
            config: Configuration dictionary
        """
        self.model_registry = model_registry
        self.config = config or {}
        
        # Versioning state
        self.version_history = {}
        self.model_tags = {}
        self.model_versions = {}
        self.version_metadata = {}
        
        # Versioning settings
        self.version_dir = self.config.get("version_dir", "versions")
        self.max_versions_per_model = self.config.get("max_versions_per_model", 10)
        self.auto_version = self.config.get("auto_version", True)
        
        # Create version directory if it doesn't exist
        os.makedirs(self.version_dir, exist_ok=True)
    
    async def initialize(self):
        """Initialize the model versioning."""
        # Load existing models
        models = await self.model_registry.list_models()
        
        # Initialize version history for each model
        for model in models:
            model_id = model.get("model_id")
            
            if model_id:
                # Initialize version history
                self.version_history[model_id] = []
                
                # Initialize model tags
                self.model_tags[model_id] = {}
                
                # Initialize model versions
                self.model_versions[model_id] = {}
                
                # Load version history if available
                version_file = os.path.join(self.version_dir, f"{model_id}_versions.json")
                
                if os.path.exists(version_file):
                    try:
                        with open(version_file, "r") as f:
                            version_data = json.load(f)
                            
                            self.version_history[model_id] = version_data.get("history", [])
                            self.model_tags[model_id] = version_data.get("tags", {})
                            self.model_versions[model_id] = version_data.get("versions", {})
                            
                            # Load version metadata
                            for version_id, version_info in version_data.get("versions", {}).items():
                                self.version_metadata[version_id] = version_info.get("metadata", {})
                    
                    except Exception as e:
                        logger.error(f"Error loading version history for model {model_id}: {e}")
        
        logger.info(f"Initialized model versioning with {len(self.version_history)} models")
    
    async def create_version(
        self,
        model_id: str,
        version_name: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Create a new version of a model.
        
        Args:
            model_id: Model ID
            version_name: Version name (if None, generate automatically)
            description: Version description
            tags: Version tags
            metadata: Version metadata
            
        Returns:
            Dict: Version information
        """
        # Check if model exists
        model_info = await self.model_registry.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model not found: {model_id}")
        
        # Generate version ID
        version_id = str(uuid.uuid4())
        
        # Generate version name if not provided
        if version_name is None:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            version_name = f"v{timestamp}"
        
        # Create version info
        version_info = {
            "version_id": version_id,
            "version_name": version_name,
            "model_id": model_id,
            "model_name": model_info.get("model_name"),
            "description": description,
            "tags": tags or [],
            "metadata": metadata or {},
            "created_at": time.time(),
            "created_by": self.config.get("user_id", "unknown"),
            "status": "created"
        }
        
        # Initialize version history if not exists
        if model_id not in self.version_history:
            self.version_history[model_id] = []
            self.model_tags[model_id] = {}
            self.model_versions[model_id] = {}
        
        # Add version to history
        self.version_history[model_id].append(version_info)
        
        # Add version to versions
        self.model_versions[model_id][version_id] = version_info
        
        # Add version metadata
        self.version_metadata[version_id] = metadata or {}
        
        # Add tags
        if tags:
            for tag in tags:
                self.model_tags[model_id][tag] = version_id
        
        # Save version history
        await self._save_version_history(model_id)
        
        logger.info(f"Created version {version_name} ({version_id}) for model {model_id}")
        
        return version_info
    
    async def get_version(
        self,
        model_id: str,
        version_id: str
    ) -> Optional[Dict]:
        """
        Get version information.
        
        Args:
            model_id: Model ID
            version_id: Version ID
            
        Returns:
            Optional[Dict]: Version information
        """
        # Check if model exists
        if model_id not in self.model_versions:
            return None
        
        # Check if version exists
        if version_id not in self.model_versions[model_id]:
            return None
        
        return self.model_versions[model_id][version_id]
    
    async def get_version_by_name(
        self,
        model_id: str,
        version_name: str
    ) -> Optional[Dict]:
        """
        Get version information by name.
        
        Args:
            model_id: Model ID
            version_name: Version name
            
        Returns:
            Optional[Dict]: Version information
        """
        # Check if model exists
        if model_id not in self.model_versions:
            return None
        
        # Find version by name
        for version_id, version_info in self.model_versions[model_id].items():
            if version_info.get("version_name") == version_name:
                return version_info
        
        return None
    
    async def get_version_by_tag(
        self,
        model_id: str,
        tag: str
    ) -> Optional[Dict]:
        """
        Get version information by tag.
        
        Args:
            model_id: Model ID
            tag: Tag name
            
        Returns:
            Optional[Dict]: Version information
        """
        # Check if model exists
        if model_id not in self.model_tags:
            return None
        
        # Check if tag exists
        if tag not in self.model_tags[model_id]:
            return None
        
        # Get version ID
        version_id = self.model_tags[model_id][tag]
        
        # Get version info
        return await self.get_version(model_id, version_id)
    
    async def list_versions(
        self,
        model_id: str,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[Dict]:
        """
        List versions for a model.
        
        Args:
            model_id: Model ID
            limit: Maximum number of versions to return
            offset: Offset for pagination
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)
            
        Returns:
            List[Dict]: List of version information
        """
        # Check if model exists
        if model_id not in self.version_history:
            return []
        
        # Get versions
        versions = list(self.model_versions[model_id].values())
        
        # Sort versions
        if sort_by in versions[0] if versions else {}:
            reverse = sort_order.lower() == "desc"
            versions.sort(key=lambda v: v.get(sort_by), reverse=reverse)
        
        # Apply pagination
        versions = versions[offset:offset+limit]
        
        return versions
    
    async def update_version(
        self,
        model_id: str,
        version_id: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None,
        status: Optional[str] = None
    ) -> Dict:
        """
        Update version information.
        
        Args:
            model_id: Model ID
            version_id: Version ID
            description: Version description
            tags: Version tags
            metadata: Version metadata
            status: Version status
            
        Returns:
            Dict: Updated version information
        """
        # Check if model exists
        if model_id not in self.model_versions:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if version exists
        if version_id not in self.model_versions[model_id]:
            raise ValueError(f"Version not found: {version_id}")
        
        # Get version info
        version_info = self.model_versions[model_id][version_id]
        
        # Update version info
        if description is not None:
            version_info["description"] = description
        
        if tags is not None:
            # Remove old tags
            for tag, vid in list(self.model_tags[model_id].items()):
                if vid == version_id:
                    del self.model_tags[model_id][tag]
            
            # Add new tags
            version_info["tags"] = tags
            for tag in tags:
                self.model_tags[model_id][tag] = version_id
        
        if metadata is not None:
            # Update metadata
            version_info["metadata"] = metadata
            self.version_metadata[version_id] = metadata
        
        if status is not None:
            version_info["status"] = status
        
        # Update timestamp
        version_info["updated_at"] = time.time()
        
        # Save version history
        await self._save_version_history(model_id)
        
        logger.info(f"Updated version {version_id} for model {model_id}")
        
        return version_info
    
    async def delete_version(
        self,
        model_id: str,
        version_id: str
    ) -> bool:
        """
        Delete a version.
        
        Args:
            model_id: Model ID
            version_id: Version ID
            
        Returns:
            bool: True if version was deleted, False otherwise
        """
        # Check if model exists
        if model_id not in self.model_versions:
            return False
        
        # Check if version exists
        if version_id not in self.model_versions[model_id]:
            return False
        
        # Get version info
        version_info = self.model_versions[model_id][version_id]
        
        # Remove version from versions
        del self.model_versions[model_id][version_id]
        
        # Remove version from history
        self.version_history[model_id] = [
            v for v in self.version_history[model_id]
            if v.get("version_id") != version_id
        ]
        
        # Remove version metadata
        if version_id in self.version_metadata:
            del self.version_metadata[version_id]
        
        # Remove tags
        for tag, vid in list(self.model_tags[model_id].items()):
            if vid == version_id:
                del self.model_tags[model_id][tag]
        
        # Save version history
        await self._save_version_history(model_id)
        
        logger.info(f"Deleted version {version_id} for model {model_id}")
        
        return True
    
    async def tag_version(
        self,
        model_id: str,
        version_id: str,
        tag: str
    ) -> Dict:
        """
        Tag a version.
        
        Args:
            model_id: Model ID
            version_id: Version ID
            tag: Tag name
            
        Returns:
            Dict: Version information
        """
        # Check if model exists
        if model_id not in self.model_versions:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if version exists
        if version_id not in self.model_versions[model_id]:
            raise ValueError(f"Version not found: {version_id}")
        
        # Get version info
        version_info = self.model_versions[model_id][version_id]
        
        # Add tag
        if tag not in version_info["tags"]:
            version_info["tags"].append(tag)
        
        # Update tag mapping
        self.model_tags[model_id][tag] = version_id
        
        # Save version history
        await self._save_version_history(model_id)
        
        logger.info(f"Tagged version {version_id} with {tag} for model {model_id}")
        
        return version_info
    
    async def untag_version(
        self,
        model_id: str,
        tag: str
    ) -> bool:
        """
        Remove a tag from a version.
        
        Args:
            model_id: Model ID
            tag: Tag name
            
        Returns:
            bool: True if tag was removed, False otherwise
        """
        # Check if model exists
        if model_id not in self.model_tags:
            return False
        
        # Check if tag exists
        if tag not in self.model_tags[model_id]:
            return False
        
        # Get version ID
        version_id = self.model_tags[model_id][tag]
        
        # Remove tag from version
        if version_id in self.model_versions[model_id]:
            version_info = self.model_versions[model_id][version_id]
            if tag in version_info["tags"]:
                version_info["tags"].remove(tag)
        
        # Remove tag from mapping
        del self.model_tags[model_id][tag]
        
        # Save version history
        await self._save_version_history(model_id)
        
        logger.info(f"Removed tag {tag} from model {model_id}")
        
        return True
    
    async def get_latest_version(
        self,
        model_id: str
    ) -> Optional[Dict]:
        """
        Get the latest version of a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Optional[Dict]: Version information
        """
        # Check if model exists
        if model_id not in self.version_history:
            return None
        
        # Get versions
        versions = list(self.model_versions[model_id].values())
        
        if not versions:
            return None
        
        # Sort versions by creation time
        versions.sort(key=lambda v: v.get("created_at", 0), reverse=True)
        
        return versions[0]
    
    async def compare_versions(
        self,
        model_id: str,
        version_id_1: str,
        version_id_2: str
    ) -> Dict:
        """
        Compare two versions of a model.
        
        Args:
            model_id: Model ID
            version_id_1: First version ID
            version_id_2: Second version ID
            
        Returns:
            Dict: Comparison result
        """
        # Check if model exists
        if model_id not in self.model_versions:
            raise ValueError(f"Model not found: {model_id}")
        
        # Check if versions exist
        if version_id_1 not in self.model_versions[model_id]:
            raise ValueError(f"Version not found: {version_id_1}")
        
        if version_id_2 not in self.model_versions[model_id]:
            raise ValueError(f"Version not found: {version_id_2}")
        
        # Get version info
        version_1 = self.model_versions[model_id][version_id_1]
        version_2 = self.model_versions[model_id][version_id_2]
        
        # Compare versions
        comparison = {
            "model_id": model_id,
            "version_1": {
                "version_id": version_id_1,
                "version_name": version_1.get("version_name"),
                "created_at": version_1.get("created_at"),
                "status": version_1.get("status")
            },
            "version_2": {
                "version_id": version_id_2,
                "version_name": version_2.get("version_name"),
                "created_at": version_2.get("created_at"),
                "status": version_2.get("status")
            },
            "differences": {}
        }
        
        # Compare metadata
        metadata_1 = version_1.get("metadata", {})
        metadata_2 = version_2.get("metadata", {})
        
        # Find differences in metadata
        metadata_diff = {}
        
        # Keys in both
        for key in set(metadata_1.keys()) & set(metadata_2.keys()):
            if metadata_1[key] != metadata_2[key]:
                metadata_diff[key] = {
                    "version_1": metadata_1[key],
                    "version_2": metadata_2[key]
                }
        
        # Keys only in version 1
        for key in set(metadata_1.keys()) - set(metadata_2.keys()):
            metadata_diff[key] = {
                "version_1": metadata_1[key],
                "version_2": None
            }
        
        # Keys only in version 2
        for key in set(metadata_2.keys()) - set(metadata_1.keys()):
            metadata_diff[key] = {
                "version_1": None,
                "version_2": metadata_2[key]
            }
        
        comparison["differences"]["metadata"] = metadata_diff
        
        # Compare tags
        tags_1 = set(version_1.get("tags", []))
        tags_2 = set(version_2.get("tags", []))
        
        comparison["differences"]["tags"] = {
            "common": list(tags_1 & tags_2),
            "only_in_version_1": list(tags_1 - tags_2),
            "only_in_version_2": list(tags_2 - tags_1)
        }
        
        return comparison
    
    async def _save_version_history(self, model_id: str):
        """
        Save version history to disk.
        
        Args:
            model_id: Model ID
        """
        # Create version data
        version_data = {
            "model_id": model_id,
            "history": self.version_history.get(model_id, []),
            "tags": self.model_tags.get(model_id, {}),
            "versions": self.model_versions.get(model_id, {})
        }
        
        # Save to file
        version_file = os.path.join(self.version_dir, f"{model_id}_versions.json")
        
        try:
            with open(version_file, "w") as f:
                json.dump(version_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving version history for model {model_id}: {e}")
    
    async def auto_create_version(
        self,
        model_id: str,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Automatically create a new version of a model.
        
        Args:
            model_id: Model ID
            description: Version description
            tags: Version tags
            metadata: Version metadata
            
        Returns:
            Dict: Version information
        """
        # Check if auto versioning is enabled
        if not self.auto_version:
            raise ValueError("Auto versioning is disabled")
        
        # Generate version name
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        version_name = f"v{timestamp}"
        
        # Create version
        return await self.create_version(
            model_id=model_id,
            version_name=version_name,
            description=description or f"Auto-created version {version_name}",
            tags=tags,
            metadata=metadata
        )
    
    async def get_version_history(
        self,
        model_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """
        Get version history for a model.
        
        Args:
            model_id: Model ID
            limit: Maximum number of versions to return
            offset: Offset for pagination
            
        Returns:
            List[Dict]: Version history
        """
        # Check if model exists
        if model_id not in self.version_history:
            return []
        
        # Get history
        history = self.version_history[model_id]
        
        # Sort by creation time
        history.sort(key=lambda v: v.get("created_at", 0), reverse=True)
        
        # Apply pagination
        history = history[offset:offset+limit]
        
        return history
    
    async def get_version_tags(
        self,
        model_id: str
    ) -> Dict[str, str]:
        """
        Get tags for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dict[str, str]: Tags mapping (tag name -> version ID)
        """
        # Check if model exists
        if model_id not in self.model_tags:
            return {}
        
        return self.model_tags[model_id]
