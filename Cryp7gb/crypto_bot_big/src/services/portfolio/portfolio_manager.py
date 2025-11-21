"""
Portfolio Manager for Institutional Crypto Trading System

This module implements functionality for managing portfolio state and performance.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
from datetime import datetime, timedelta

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

# Portfolio Snapshot table definition
class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"
    
    id = sa.Column(sa.Integer, primary_key=True)
    timestamp = sa.Column(sa.Float, nullable=False)
    total_value = sa.Column(sa.Float, nullable=False)
    cash_value = sa.Column(sa.Float, nullable=False)
    position_value = sa.Column(sa.Float, nullable=False)
    pnl = sa.Column(sa.Float, nullable=False)
    pnl_percentage = sa.Column(sa.Float, nullable=False)
    position_count = sa.Column(sa.Integer, nullable=False)
    metadata = sa.Column(sa.JSON, nullable=True)
    
    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "total_value": self.total_value,
            "cash_value": self.cash_value,
            "position_value": self.position_value,
            "pnl": self.pnl,
            "pnl_percentage": self.pnl_percentage,
            "position_count": self.position_count,
            "metadata": self.metadata
        }


class PortfolioManager:
    """
    Manager for portfolio state and performance.
    Handles portfolio tracking, performance analysis, and reporting.
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None
    ):
        """
        Initialize the portfolio manager.
        
        Args:
            db_url: Database URL for portfolio storage
        """
        self.db_url = db_url
        self.engine = None
        self.async_session = None
        
        # Portfolio state
        self.portfolio = {
            "total_value": 0.0,
            "cash_value": 0.0,
            "position_value": 0.0,
            "pnl": 0.0,
            "pnl_percentage": 0.0,
            "position_count": 0,
            "last_update": time.time()
        }
        
        # Snapshot settings
        self.snapshot_interval = 3600  # 1 hour
        self.last_snapshot = 0
    
    async def initialize(self):
        """Initialize the portfolio manager."""
        logger.info("Initializing portfolio manager...")
        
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
        
        # Set initial portfolio state
        self.portfolio["cash_value"] = config.get("portfolio.initial_cash", 10000.0)
        self.portfolio["total_value"] = self.portfolio["cash_value"]
        
        logger.info("Portfolio manager initialized successfully")
    
    async def update_portfolio(
        self,
        positions: List[Dict]
    ):
        """
        Update portfolio state with current positions.
        
        Args:
            positions: List of positions
        """
        # Calculate position value
        position_value = sum(position.get("value", 0) for position in positions)
        
        # Calculate PnL
        pnl = sum(position.get("unrealized_pnl", 0) for position in positions)
        
        # Update portfolio state
        self.portfolio["position_value"] = position_value
        self.portfolio["total_value"] = self.portfolio["cash_value"] + position_value
        self.portfolio["pnl"] = pnl
        self.portfolio["pnl_percentage"] = pnl / self.portfolio["total_value"] if self.portfolio["total_value"] > 0 else 0
        self.portfolio["position_count"] = len(positions)
        self.portfolio["last_update"] = time.time()
        
        # Check if we need to take a snapshot
        if time.time() - self.last_snapshot >= self.snapshot_interval:
            await self._take_snapshot()
    
    async def _take_snapshot(self):
        """Take a snapshot of the current portfolio state."""
        if not self.async_session:
            return
        
        try:
            # Create snapshot
            snapshot = PortfolioSnapshot(
                timestamp=time.time(),
                total_value=self.portfolio["total_value"],
                cash_value=self.portfolio["cash_value"],
                position_value=self.portfolio["position_value"],
                pnl=self.portfolio["pnl"],
                pnl_percentage=self.portfolio["pnl_percentage"],
                position_count=self.portfolio["position_count"],
                metadata={}
            )
            
            # Save snapshot
            async with self.async_session() as session:
                session.add(snapshot)
                await session.commit()
            
            # Update last snapshot time
            self.last_snapshot = time.time()
            
            logger.info(f"Took portfolio snapshot: total_value={self.portfolio['total_value']:.2f}, pnl={self.portfolio['pnl']:.2f}")
            
        except Exception as e:
            logger.error(f"Error taking portfolio snapshot: {e}")
    
    async def update_cash(self, amount: float):
        """
        Update portfolio cash value.
        
        Args:
            amount: Amount to add (positive) or subtract (negative)
        """
        self.portfolio["cash_value"] += amount
        self.portfolio["total_value"] = self.portfolio["cash_value"] + self.portfolio["position_value"]
    
    async def get_performance(
        self,
        timeframe: str = "1d"
    ) -> Dict:
        """
        Get portfolio performance for a specific timeframe.
        
        Args:
            timeframe: Timeframe (1h, 1d, 1w, 1m, all)
            
        Returns:
            Dict: Portfolio performance
        """
        if not self.async_session:
            return {
                "timeframe": timeframe,
                "start_value": self.portfolio["total_value"],
                "end_value": self.portfolio["total_value"],
                "change": 0.0,
                "change_percentage": 0.0
            }
        
        try:
            # Calculate start time based on timeframe
            now = time.time()
            if timeframe == "1h":
                start_time = now - 3600
            elif timeframe == "1d":
                start_time = now - 86400
            elif timeframe == "1w":
                start_time = now - 604800
            elif timeframe == "1m":
                start_time = now - 2592000
            else:  # all
                start_time = 0
            
            # Get snapshots
            async with self.async_session() as session:
                # Get start snapshot
                start_query = select(PortfolioSnapshot).where(
                    PortfolioSnapshot.timestamp >= start_time
                ).order_by(PortfolioSnapshot.timestamp).limit(1)
                
                start_result = await session.execute(start_query)
                start_snapshot = start_result.scalars().first()
                
                # Get end snapshot
                end_query = select(PortfolioSnapshot).order_by(
                    PortfolioSnapshot.timestamp.desc()
                ).limit(1)
                
                end_result = await session.execute(end_query)
                end_snapshot = end_result.scalars().first()
                
                # Calculate performance
                if start_snapshot and end_snapshot:
                    start_value = start_snapshot.total_value
                    end_value = end_snapshot.total_value
                    change = end_value - start_value
                    change_percentage = change / start_value if start_value > 0 else 0
                    
                    return {
                        "timeframe": timeframe,
                        "start_value": start_value,
                        "end_value": end_value,
                        "change": change,
                        "change_percentage": change_percentage,
                        "start_time": start_snapshot.timestamp,
                        "end_time": end_snapshot.timestamp
                    }
                else:
                    # No snapshots available
                    return {
                        "timeframe": timeframe,
                        "start_value": self.portfolio["total_value"],
                        "end_value": self.portfolio["total_value"],
                        "change": 0.0,
                        "change_percentage": 0.0
                    }
            
        except Exception as e:
            logger.error(f"Error getting portfolio performance: {e}")
            return {
                "timeframe": timeframe,
                "start_value": self.portfolio["total_value"],
                "end_value": self.portfolio["total_value"],
                "change": 0.0,
                "change_percentage": 0.0,
                "error": str(e)
            }
    
    async def reset_portfolio(self):
        """Reset portfolio state."""
        # Load configuration
        config = get_config()
        
        # Reset portfolio state
        self.portfolio["cash_value"] = config.get("portfolio.initial_cash", 10000.0)
        self.portfolio["position_value"] = 0.0
        self.portfolio["total_value"] = self.portfolio["cash_value"]
        self.portfolio["pnl"] = 0.0
        self.portfolio["pnl_percentage"] = 0.0
        self.portfolio["position_count"] = 0
        self.portfolio["last_update"] = time.time()
        
        logger.info("Reset portfolio state")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up portfolio manager...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Portfolio manager cleaned up successfully")
