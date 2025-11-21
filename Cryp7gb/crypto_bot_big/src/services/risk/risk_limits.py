"""
Risk Limits for Institutional Crypto Trading System

This module implements functionality for managing risk limits.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union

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

# Risk Limit table definition
class RiskLimit(Base):
    __tablename__ = "risk_limits"
    
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(50), nullable=False)
    symbol = sa.Column(sa.String(20), nullable=True)
    value = sa.Column(sa.Float, nullable=False)
    created_at = sa.Column(sa.Float, nullable=False)
    updated_at = sa.Column(sa.Float, nullable=False)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "symbol": self.symbol,
            "value": self.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class RiskLimits:
    """
    Manager for risk limits.
    Handles storage and checking of risk limits.
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None
    ):
        """
        Initialize the risk limits manager.
        
        Args:
            db_url: Database URL for risk limit storage
        """
        self.db_url = db_url
        self.engine = None
        self.async_session = None
        
        # Default limits
        self.default_limits = {
            "portfolio_var_limit": 0.05,
            "portfolio_es_limit": 0.08,
            "portfolio_exposure_limit": 0.8,
            "portfolio_concentration_limit": 0.5,
            "position_limit": 1.0,
            "order_size_limit": 0.1,
            "volatility_limit": 0.05,
            "correlation_limit": 0.7
        }
        
        # Cache for limits
        self.limits_cache = {}
        self.cache_expiry = 60  # seconds
        self.last_cache_update = 0
    
    async def initialize(self):
        """Initialize the risk limits manager."""
        logger.info("Initializing risk limits manager...")
        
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
            
            # Initialize default limits
            await self._initialize_default_limits()
        
        logger.info("Risk limits manager initialized successfully")
    
    async def _initialize_default_limits(self):
        """Initialize default risk limits if they don't exist."""
        # Check if any limits exist
        limits = await self.get_all_limits()
        if limits:
            return
        
        # Initialize default limits
        for name, value in self.default_limits.items():
            await self.set_limit(name, value)
        
        logger.info("Initialized default risk limits")
    
    async def get_limit(
        self,
        name: str,
        symbol: Optional[str] = None
    ) -> float:
        """
        Get a risk limit.
        
        Args:
            name: Limit name
            symbol: Symbol (for symbol-specific limits)
            
        Returns:
            float: Limit value
        """
        # Check cache
        if time.time() - self.last_cache_update < self.cache_expiry and self.limits_cache:
            # Get from cache
            key = f"{name}:{symbol}" if symbol else name
            if key in self.limits_cache:
                return self.limits_cache[key]
        
        # Get from database
        if self.async_session:
            async with self.async_session() as session:
                query = select(RiskLimit).where(RiskLimit.name == name)
                
                if symbol:
                    query = query.where(RiskLimit.symbol == symbol)
                else:
                    query = query.where(RiskLimit.symbol == None)
                
                result = await session.execute(query)
                limit = result.scalars().first()
                
                if limit:
                    # Update cache
                    key = f"{name}:{symbol}" if symbol else name
                    self.limits_cache[key] = limit.value
                    
                    return limit.value
        
        # Return default limit if not found
        if name in self.default_limits:
            return self.default_limits[name]
        
        # Return a safe default
        return 1.0
    
    async def set_limit(
        self,
        name: str,
        value: float,
        symbol: Optional[str] = None
    ) -> bool:
        """
        Set a risk limit.
        
        Args:
            name: Limit name
            value: Limit value
            symbol: Symbol (for symbol-specific limits)
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            # Check if limit exists
            query = select(RiskLimit).where(RiskLimit.name == name)
            
            if symbol:
                query = query.where(RiskLimit.symbol == symbol)
            else:
                query = query.where(RiskLimit.symbol == None)
            
            result = await session.execute(query)
            limit = result.scalars().first()
            
            current_time = time.time()
            
            if limit:
                # Update existing limit
                limit.value = value
                limit.updated_at = current_time
            else:
                # Create new limit
                limit = RiskLimit(
                    name=name,
                    symbol=symbol,
                    value=value,
                    created_at=current_time,
                    updated_at=current_time
                )
                session.add(limit)
            
            # Commit changes
            await session.commit()
            
            # Update cache
            key = f"{name}:{symbol}" if symbol else name
            self.limits_cache[key] = value
            self.last_cache_update = time.time()
            
            logger.info(f"Set risk limit: {name} = {value}" + (f" for {symbol}" if symbol else ""))
            
            return True
    
    async def get_all_limits(self) -> List[Dict]:
        """
        Get all risk limits.
        
        Returns:
            List[Dict]: List of risk limits
        """
        if not self.async_session:
            return []
        
        async with self.async_session() as session:
            result = await session.execute(select(RiskLimit))
            limits = result.scalars().all()
            
            # Update cache
            self.limits_cache = {}
            for limit in limits:
                key = f"{limit.name}:{limit.symbol}" if limit.symbol else limit.name
                self.limits_cache[key] = limit.value
            
            self.last_cache_update = time.time()
            
            return [limit.to_dict() for limit in limits]
    
    async def update_limits(self, limits: Dict) -> bool:
        """
        Update multiple risk limits.
        
        Args:
            limits: Dictionary of limits to update
                - Keys can be limit names or "symbol:limit_name"
                - Values are limit values
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        for key, value in limits.items():
            # Parse key
            if ":" in key:
                symbol, name = key.split(":", 1)
            else:
                symbol = None
                name = key
            
            # Set limit
            await self.set_limit(name, value, symbol)
        
        return True
    
    async def check_limits(self, risk_metrics: Dict) -> List[Dict]:
        """
        Check if risk metrics exceed limits.
        
        Args:
            risk_metrics: Risk metrics
            
        Returns:
            List[Dict]: List of limit breaches
        """
        breaches = []
        
        # Check portfolio limits
        portfolio_metrics = risk_metrics.get("portfolio", {})
        
        # Check portfolio VaR limit
        portfolio_var = portfolio_metrics.get("var", 0)
        portfolio_value = portfolio_metrics.get("value", 0)
        if portfolio_value > 0:
            portfolio_var_ratio = portfolio_var / portfolio_value
            portfolio_var_limit = await self.get_limit("portfolio_var_limit")
            
            if portfolio_var_ratio > portfolio_var_limit:
                breaches.append({
                    "limit": "portfolio_var_limit",
                    "value": portfolio_var_ratio,
                    "threshold": portfolio_var_limit
                })
        
        # Check portfolio ES limit
        portfolio_es = portfolio_metrics.get("es", 0)
        if portfolio_value > 0:
            portfolio_es_ratio = portfolio_es / portfolio_value
            portfolio_es_limit = await self.get_limit("portfolio_es_limit")
            
            if portfolio_es_ratio > portfolio_es_limit:
                breaches.append({
                    "limit": "portfolio_es_limit",
                    "value": portfolio_es_ratio,
                    "threshold": portfolio_es_limit
                })
        
        # Check portfolio exposure limit
        portfolio_exposure_ratio = portfolio_metrics.get("exposure_ratio", 0)
        portfolio_exposure_limit = await self.get_limit("portfolio_exposure_limit")
        
        if portfolio_exposure_ratio > portfolio_exposure_limit:
            breaches.append({
                "limit": "portfolio_exposure_limit",
                "value": portfolio_exposure_ratio,
                "threshold": portfolio_exposure_limit
            })
        
        # Check portfolio concentration limit
        portfolio_concentration = portfolio_metrics.get("concentration", 0)
        portfolio_concentration_limit = await self.get_limit("portfolio_concentration_limit")
        
        if portfolio_concentration > portfolio_concentration_limit:
            breaches.append({
                "limit": "portfolio_concentration_limit",
                "value": portfolio_concentration,
                "threshold": portfolio_concentration_limit
            })
        
        # Check position limits
        position_metrics = risk_metrics.get("positions", {})
        
        for symbol, metrics in position_metrics.items():
            # Check position limit
            position_value = metrics.get("value", 0)
            position_limit = await self.get_limit("position_limit", symbol)
            
            if abs(position_value) > position_limit:
                breaches.append({
                    "limit": f"position_limit:{symbol}",
                    "value": abs(position_value),
                    "threshold": position_limit
                })
            
            # Check volatility limit
            volatility = metrics.get("volatility", 0)
            volatility_limit = await self.get_limit("volatility_limit", symbol)
            
            if volatility > volatility_limit:
                breaches.append({
                    "limit": f"volatility_limit:{symbol}",
                    "value": volatility,
                    "threshold": volatility_limit
                })
        
        return breaches
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up risk limits manager...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Risk limits manager cleaned up successfully")
