"""
Model Registry for Institutional Crypto Trading System

This module implements a registry for managing machine learning models.
It handles model storage, versioning, and metadata management.
"""

import asyncio
import json
import logging
import os
import time
from typing import Dict, List, Optional, Union
import uuid

import aiofiles
import aiohttp
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select

from src.infrastructure.config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()

# Model table definition
class Model(Base):
    __tablename__ = "models"

    id = sa.Column(sa.String(36), primary_key=True)
    name = sa.Column(sa.String(255), nullable=False)
    type = sa.Column(sa.String(50), nullable=False)
    version = sa.Column(sa.String(50), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    model_metadata = sa.Column(sa.JSON, nullable=True)
    path = sa.Column(sa.String(255), nullable=False)
    created_at = sa.Column(sa.Float, nullable=False)
    updated_at = sa.Column(sa.Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "version": self.version,
            "description": self.description,
            "metadata": self.model_metadata,
            "path": self.path,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class ModelRegistry:
    """
    Registry for managing machine learning models.
    Handles model storage, versioning, and metadata management.
    """

    def __init__(
        self,
        models_dir: str = "data/models",
        db_url: Optional[str] = None
    ):
        """
        Initialize the model registry.

        Args:
            models_dir: Directory for storing model files
            db_url: Database URL for model metadata
        """
        self.models_dir = models_dir
        self.db_url = db_url
        self.engine = None
        self.async_session = None

    async def initialize(self):
        """Initialize the model registry."""
        logger.info("Initializing model registry...")

        # Load configuration
        config = get_config()

        # Set models directory
        self.models_dir = config.get("services.model.models_dir", self.models_dir)

        # Set database URL
        if not self.db_url:
            self.db_url = config.get("databases.relational.url")
            if self.db_url and not self.db_url.startswith("postgresql+asyncpg://"):
                # Convert to asyncpg URL
                self.db_url = self.db_url.replace("postgresql://", "postgresql+asyncpg://")

        # Create models directory if it doesn't exist
        os.makedirs(self.models_dir, exist_ok=True)

        # Initialize database
        if self.db_url:
            self.engine = create_async_engine(self.db_url)
            self.async_session = sessionmaker(
                self.engine, expire_on_commit=False, class_=AsyncSession
            )

            # Create tables
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

        logger.info("Model registry initialized successfully")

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
        model = Model(
            id=model_id,
            name=model_name,
            type=model_type,
            version=version,
            description=description,
            model_metadata=metadata,
            path=model_path,
            created_at=current_time,
            updated_at=current_time
        )

        # Save model record
        if self.async_session:
            async with self.async_session() as session:
                session.add(model)
                await session.commit()

        logger.info(f"Registered model: {model_id} ({model_name})")

        return model_id

    async def get_model(self, model_id: str) -> Optional[Dict]:
        """
        Get model metadata.

        Args:
            model_id: Model ID

        Returns:
            Dict: Model metadata or None if not found
        """
        if self.async_session:
            async with self.async_session() as session:
                result = await session.execute(
                    select(Model).where(Model.id == model_id)
                )
                model = result.scalars().first()

                if model:
                    return model.to_dict()

        return None

    async def get_model_data(self, model_id: str) -> Optional[bytes]:
        """
        Get model data.

        Args:
            model_id: Model ID

        Returns:
            bytes: Model data or None if not found
        """
        # Get model metadata
        model_info = await self.get_model(model_id)
        if not model_info:
            return None

        # Get model path
        model_path = model_info["path"]

        # Read model data
        try:
            async with aiofiles.open(model_path, "rb") as f:
                model_data = await f.read()

            return model_data

        except Exception as e:
            logger.error(f"Error reading model data for {model_id}: {e}")
            return None

    async def list_models(self) -> List[Dict]:
        """
        List all models.

        Returns:
            List[Dict]: List of model metadata
        """
        if self.async_session:
            async with self.async_session() as session:
                result = await session.execute(select(Model))
                models = result.scalars().all()

                return [model.to_dict() for model in models]

        return []

    async def update_model(
        self,
        model_id: str,
        model_data: Optional[bytes] = None,
        metadata: Optional[Dict] = None,
        description: Optional[str] = None,
        version: Optional[str] = None
    ) -> bool:
        """
        Update a model.

        Args:
            model_id: Model ID
            model_data: New model data
            metadata: New metadata
            description: New description
            version: New version

        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False

        async with self.async_session() as session:
            result = await session.execute(
                select(Model).where(Model.id == model_id)
            )
            model = result.scalars().first()

            if not model:
                return False

            # Update model data if provided
            if model_data:
                try:
                    async with aiofiles.open(model.path, "wb") as f:
                        await f.write(model_data)
                except Exception as e:
                    logger.error(f"Error updating model data for {model_id}: {e}")
                    return False

            # Update metadata if provided
            if metadata:
                model.model_metadata = metadata

            # Update description if provided
            if description:
                model.description = description

            # Update version if provided
            if version:
                model.version = version

            # Update updated_at
            model.updated_at = time.time()

            # Commit changes
            await session.commit()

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
        if not self.async_session:
            return False

        async with self.async_session() as session:
            result = await session.execute(
                select(Model).where(Model.id == model_id)
            )
            model = result.scalars().first()

            if not model:
                return False

            # Delete model file
            try:
                os.remove(model.path)
            except Exception as e:
                logger.error(f"Error deleting model file for {model_id}: {e}")

            # Delete model record
            await session.delete(model)
            await session.commit()

            logger.info(f"Deleted model: {model_id}")

            return True

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up model registry...")

        # Close database connection
        if self.engine:
            await self.engine.dispose()

        logger.info("Model registry cleaned up successfully")
