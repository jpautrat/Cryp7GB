"""
Strategy Registry for Institutional Crypto Trading System

This module implements a registry for managing trading strategies.
It handles strategy storage, versioning, and metadata management.
"""

import asyncio
import json
import logging
import os
import time
from typing import Dict, List, Optional, Union
import uuid

import aiofiles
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

# Strategy table definition
class Strategy(Base):
    __tablename__ = "strategies"
    
    id = sa.Column(sa.String(36), primary_key=True)
    name = sa.Column(sa.String(255), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    config = sa.Column(sa.JSON, nullable=False)
    metadata = sa.Column(sa.JSON, nullable=True)
    created_at = sa.Column(sa.Float, nullable=False)
    updated_at = sa.Column(sa.Float, nullable=False)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "config": self.config,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class StrategyRegistry:
    """
    Registry for managing trading strategies.
    Handles strategy storage, versioning, and metadata management.
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None
    ):
        """
        Initialize the strategy registry.
        
        Args:
            db_url: Database URL for strategy metadata
        """
        self.db_url = db_url
        self.engine = None
        self.async_session = None
    
    async def initialize(self):
        """Initialize the strategy registry."""
        logger.info("Initializing strategy registry...")
        
        # Load configuration
        config = get_config()
        
        # Set database URL
        if not self.db_url:
            self.db_url = config.get("databases.relational.url")
            if self.db_url and not self.db_url.startswith("postgresql+asyncpg://"):
                # Convert to asyncpg URL
                self.db_url = self.db_url.replace("postgresql://", "postgresql+asyncpg://")
        
        # Initialize database
        if self.db_url:
            self.engine = create_async_engine(self.db_url)
            self.async_session = sessionmaker(
                self.engine, expire_on_commit=False, class_=AsyncSession
            )
            
            # Create tables
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            
            # Register default strategies
            await self._register_default_strategies()
        
        logger.info("Strategy registry initialized successfully")
    
    async def _register_default_strategies(self):
        """Register default strategies if they don't exist."""
        # Check if any strategies exist
        strategies = await self.list_strategies()
        if strategies:
            return
        
        # Register default strategies
        default_strategies = [
            {
                "name": "Moving Average Crossover",
                "description": "Simple moving average crossover strategy",
                "config": {
                    "type": "moving_average_crossover",
                    "parameters": {
                        "fast_period": 5,
                        "slow_period": 20,
                        "signal_threshold": 0.0
                    },
                    "symbols": ["BTC/USD", "ETH/USD"]
                },
                "metadata": {
                    "default": True,
                    "category": "trend_following",
                    "risk_level": "medium"
                }
            },
            {
                "name": "RSI Oscillator",
                "description": "Relative Strength Index oscillator strategy",
                "config": {
                    "type": "rsi_oscillator",
                    "parameters": {
                        "period": 14,
                        "overbought": 70,
                        "oversold": 30
                    },
                    "symbols": ["BTC/USD", "ETH/USD"]
                },
                "metadata": {
                    "default": True,
                    "category": "mean_reversion",
                    "risk_level": "medium"
                }
            },
            {
                "name": "LSTM Price Predictor",
                "description": "LSTM neural network for price prediction",
                "config": {
                    "type": "lstm_predictor",
                    "parameters": {
                        "model_id": "lstm_btc_usd",
                        "confidence_threshold": 0.7,
                        "prediction_horizon": 5
                    },
                    "symbols": ["BTC/USD"]
                },
                "metadata": {
                    "default": True,
                    "category": "machine_learning",
                    "risk_level": "high"
                }
            }
        ]
        
        for strategy in default_strategies:
            await self.register_strategy(
                name=strategy["name"],
                description=strategy["description"],
                config=strategy["config"],
                metadata=strategy["metadata"]
            )
    
    async def register_strategy(
        self,
        name: str,
        config: Dict,
        description: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Register a new strategy.
        
        Args:
            name: Name of the strategy
            config: Strategy configuration
            description: Strategy description
            metadata: Strategy metadata
            
        Returns:
            str: Strategy ID
        """
        # Generate strategy ID
        strategy_id = str(uuid.uuid4())
        
        # Set metadata if not provided
        if not metadata:
            metadata = {}
        
        # Set current time
        current_time = time.time()
        
        # Create strategy record
        strategy = Strategy(
            id=strategy_id,
            name=name,
            description=description,
            config=config,
            metadata=metadata,
            created_at=current_time,
            updated_at=current_time
        )
        
        # Save strategy record
        if self.async_session:
            async with self.async_session() as session:
                session.add(strategy)
                await session.commit()
        
        logger.info(f"Registered strategy: {strategy_id} ({name})")
        
        return strategy_id
    
    async def get_strategy(self, strategy_id: str) -> Optional[Dict]:
        """
        Get strategy metadata.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            Dict: Strategy metadata or None if not found
        """
        if self.async_session:
            async with self.async_session() as session:
                result = await session.execute(
                    select(Strategy).where(Strategy.id == strategy_id)
                )
                strategy = result.scalars().first()
                
                if strategy:
                    return strategy.to_dict()
        
        return None
    
    async def list_strategies(self) -> List[Dict]:
        """
        List all strategies.
        
        Returns:
            List[Dict]: List of strategy metadata
        """
        if self.async_session:
            async with self.async_session() as session:
                result = await session.execute(select(Strategy))
                strategies = result.scalars().all()
                
                return [strategy.to_dict() for strategy in strategies]
        
        return []
    
    async def update_strategy(
        self,
        strategy_id: str,
        config: Optional[Dict] = None,
        metadata: Optional[Dict] = None,
        description: Optional[str] = None
    ) -> bool:
        """
        Update a strategy.
        
        Args:
            strategy_id: Strategy ID
            config: New configuration
            metadata: New metadata
            description: New description
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Strategy).where(Strategy.id == strategy_id)
            )
            strategy = result.scalars().first()
            
            if not strategy:
                return False
            
            # Update config if provided
            if config:
                strategy.config = config
            
            # Update metadata if provided
            if metadata:
                strategy.metadata = metadata
            
            # Update description if provided
            if description:
                strategy.description = description
            
            # Update updated_at
            strategy.updated_at = time.time()
            
            # Commit changes
            await session.commit()
            
            logger.info(f"Updated strategy: {strategy_id}")
            
            return True
    
    async def delete_strategy(self, strategy_id: str) -> bool:
        """
        Delete a strategy.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Strategy).where(Strategy.id == strategy_id)
            )
            strategy = result.scalars().first()
            
            if not strategy:
                return False
            
            # Delete strategy record
            await session.delete(strategy)
            await session.commit()
            
            logger.info(f"Deleted strategy: {strategy_id}")
            
            return True
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up strategy registry...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Strategy registry cleaned up successfully")
