"""
Position Manager for Institutional Crypto Trading System

This module implements functionality for managing trading positions.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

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

# Position table definition
class Position(Base):
    __tablename__ = "positions"
    
    id = sa.Column(sa.String(36), primary_key=True)
    symbol = sa.Column(sa.String(20), nullable=False)
    exchange = sa.Column(sa.String(50), nullable=False)
    amount = sa.Column(sa.Float, nullable=False)
    entry_price = sa.Column(sa.Float, nullable=False)
    current_price = sa.Column(sa.Float, nullable=False)
    value = sa.Column(sa.Float, nullable=False)
    unrealized_pnl = sa.Column(sa.Float, nullable=False)
    unrealized_pnl_percentage = sa.Column(sa.Float, nullable=False)
    realized_pnl = sa.Column(sa.Float, nullable=False)
    status = sa.Column(sa.String(20), nullable=False)
    created_at = sa.Column(sa.Float, nullable=False)
    updated_at = sa.Column(sa.Float, nullable=False)
    closed_at = sa.Column(sa.Float, nullable=True)
    metadata = sa.Column(sa.JSON, nullable=True)
    
    def to_dict(self):
        return {
            "id": self.id,
            "symbol": self.symbol,
            "exchange": self.exchange,
            "amount": self.amount,
            "entry_price": self.entry_price,
            "current_price": self.current_price,
            "value": self.value,
            "unrealized_pnl": self.unrealized_pnl,
            "unrealized_pnl_percentage": self.unrealized_pnl_percentage,
            "realized_pnl": self.realized_pnl,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "closed_at": self.closed_at,
            "metadata": self.metadata
        }


class PositionManager:
    """
    Manager for trading positions.
    Handles position creation, updates, and lifecycle management.
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None
    ):
        """
        Initialize the position manager.
        
        Args:
            db_url: Database URL for position storage
        """
        self.db_url = db_url
        self.engine = None
        self.async_session = None
    
    async def initialize(self):
        """Initialize the position manager."""
        logger.info("Initializing position manager...")
        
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
        
        logger.info("Position manager initialized successfully")
    
    async def create_position(
        self,
        symbol: str,
        exchange: str,
        amount: float,
        entry_price: float,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Create a new position.
        
        Args:
            symbol: Trading pair symbol
            exchange: Exchange name
            amount: Position amount
            entry_price: Entry price
            metadata: Additional metadata
            
        Returns:
            str: Position ID
        """
        # Generate position ID
        position_id = str(uuid.uuid4())
        
        # Calculate position value
        value = amount * entry_price
        
        # Create position record
        position = Position(
            id=position_id,
            symbol=symbol,
            exchange=exchange,
            amount=amount,
            entry_price=entry_price,
            current_price=entry_price,
            value=value,
            unrealized_pnl=0.0,
            unrealized_pnl_percentage=0.0,
            realized_pnl=0.0,
            status="open",
            created_at=time.time(),
            updated_at=time.time(),
            metadata=metadata or {}
        )
        
        # Save position record
        if self.async_session:
            async with self.async_session() as session:
                session.add(position)
                await session.commit()
        
        logger.info(f"Created position: {position_id} ({exchange}:{symbol} {amount} @ {entry_price})")
        
        return position_id
    
    async def get_position(self, position_id: str) -> Optional[Dict]:
        """
        Get position details.
        
        Args:
            position_id: Position ID
            
        Returns:
            Dict: Position details or None if not found
        """
        if not self.async_session:
            return None
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Position).where(Position.id == position_id)
            )
            position = result.scalars().first()
            
            if position:
                return position.to_dict()
        
        return None
    
    async def get_positions(
        self,
        symbol: Optional[str] = None,
        status: str = "open"
    ) -> List[Dict]:
        """
        Get positions.
        
        Args:
            symbol: Filter by symbol
            status: Filter by status (open, closed, all)
            
        Returns:
            List[Dict]: List of positions
        """
        if not self.async_session:
            return []
        
        async with self.async_session() as session:
            query = select(Position)
            
            # Apply filters
            if symbol:
                query = query.where(Position.symbol == symbol)
            
            if status != "all":
                query = query.where(Position.status == status)
            
            # Order by creation time
            query = query.order_by(Position.created_at.desc())
            
            result = await session.execute(query)
            positions = result.scalars().all()
            
            return [position.to_dict() for position in positions]
    
    async def update_position(
        self,
        position_id: str,
        amount: Optional[float] = None,
        current_price: Optional[float] = None,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Update a position.
        
        Args:
            position_id: Position ID
            amount: New position amount
            current_price: New current price
            metadata: New metadata
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Position).where(Position.id == position_id)
            )
            position = result.scalars().first()
            
            if not position:
                return False
            
            # Update position fields
            if amount is not None:
                position.amount = amount
            
            if current_price is not None:
                position.current_price = current_price
            
            if metadata is not None:
                position.metadata = metadata
            
            # Recalculate position value and PnL
            position.value = position.amount * position.current_price
            position.unrealized_pnl = position.value - (position.amount * position.entry_price)
            position.unrealized_pnl_percentage = position.unrealized_pnl / (position.amount * position.entry_price) if position.amount > 0 else 0
            
            # Update updated_at
            position.updated_at = time.time()
            
            # Commit changes
            await session.commit()
            
            logger.info(f"Updated position: {position_id}")
            
            return True
    
    async def close_position(
        self,
        position_id: str,
        exit_price: float
    ) -> bool:
        """
        Close a position.
        
        Args:
            position_id: Position ID
            exit_price: Exit price
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Position).where(Position.id == position_id)
            )
            position = result.scalars().first()
            
            if not position:
                return False
            
            # Check if position is already closed
            if position.status == "closed":
                logger.warning(f"Position already closed: {position_id}")
                return False
            
            # Calculate realized PnL
            position.realized_pnl = (exit_price - position.entry_price) * position.amount
            
            # Update position
            position.current_price = exit_price
            position.value = position.amount * exit_price
            position.unrealized_pnl = 0.0
            position.unrealized_pnl_percentage = 0.0
            position.status = "closed"
            position.closed_at = time.time()
            position.updated_at = time.time()
            
            # Commit changes
            await session.commit()
            
            logger.info(f"Closed position: {position_id} (realized PnL: {position.realized_pnl:.2f})")
            
            return True
    
    async def update_positions_price(
        self,
        symbol: str,
        price: float
    ) -> int:
        """
        Update current price for all open positions of a symbol.
        
        Args:
            symbol: Trading pair symbol
            price: Current price
            
        Returns:
            int: Number of positions updated
        """
        if not self.async_session:
            return 0
        
        async with self.async_session() as session:
            # Get open positions for symbol
            result = await session.execute(
                select(Position).where(
                    Position.symbol == symbol,
                    Position.status == "open"
                )
            )
            positions = result.scalars().all()
            
            # Update positions
            for position in positions:
                # Update price
                position.current_price = price
                
                # Recalculate position value and PnL
                position.value = position.amount * price
                position.unrealized_pnl = position.value - (position.amount * position.entry_price)
                position.unrealized_pnl_percentage = position.unrealized_pnl / (position.amount * position.entry_price) if position.amount > 0 else 0
                
                # Update updated_at
                position.updated_at = time.time()
            
            # Commit changes
            if positions:
                await session.commit()
            
            return len(positions)
    
    async def add_to_position(
        self,
        symbol: str,
        exchange: str,
        amount: float,
        price: float,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add to an existing position or create a new one.
        
        Args:
            symbol: Trading pair symbol
            exchange: Exchange name
            amount: Amount to add
            price: Current price
            metadata: Additional metadata
            
        Returns:
            str: Position ID
        """
        if not self.async_session:
            # Create new position
            return await self.create_position(
                symbol=symbol,
                exchange=exchange,
                amount=amount,
                entry_price=price,
                metadata=metadata
            )
        
        async with self.async_session() as session:
            # Check if an open position exists for this symbol and exchange
            result = await session.execute(
                select(Position).where(
                    Position.symbol == symbol,
                    Position.exchange == exchange,
                    Position.status == "open"
                )
            )
            position = result.scalars().first()
            
            if position:
                # Calculate new average entry price
                total_value = (position.amount * position.entry_price) + (amount * price)
                new_amount = position.amount + amount
                new_entry_price = total_value / new_amount if new_amount > 0 else price
                
                # Update position
                position.amount = new_amount
                position.entry_price = new_entry_price
                position.current_price = price
                position.value = new_amount * price
                position.unrealized_pnl = position.value - (new_amount * new_entry_price)
                position.unrealized_pnl_percentage = position.unrealized_pnl / (new_amount * new_entry_price) if new_amount > 0 else 0
                position.updated_at = time.time()
                
                # Update metadata
                if metadata:
                    if not position.metadata:
                        position.metadata = {}
                    position.metadata.update(metadata)
                
                # Commit changes
                await session.commit()
                
                logger.info(f"Added to position: {position.id} ({exchange}:{symbol} +{amount} @ {price})")
                
                return position.id
            else:
                # Create new position
                return await self.create_position(
                    symbol=symbol,
                    exchange=exchange,
                    amount=amount,
                    entry_price=price,
                    metadata=metadata
                )
    
    async def reduce_position(
        self,
        symbol: str,
        exchange: str,
        amount: float,
        price: float,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Reduce an existing position or close it.
        
        Args:
            symbol: Trading pair symbol
            exchange: Exchange name
            amount: Amount to reduce
            price: Current price
            metadata: Additional metadata
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            # Check if an open position exists for this symbol and exchange
            result = await session.execute(
                select(Position).where(
                    Position.symbol == symbol,
                    Position.exchange == exchange,
                    Position.status == "open"
                )
            )
            position = result.scalars().first()
            
            if not position:
                logger.warning(f"No open position found for {exchange}:{symbol}")
                return False
            
            # Calculate realized PnL for this reduction
            realized_pnl = (price - position.entry_price) * amount
            
            # Update position
            if amount >= position.amount:
                # Close position
                position.realized_pnl += realized_pnl
                position.current_price = price
                position.value = 0
                position.unrealized_pnl = 0
                position.unrealized_pnl_percentage = 0
                position.status = "closed"
                position.closed_at = time.time()
                position.updated_at = time.time()
                
                logger.info(f"Closed position: {position.id} ({exchange}:{symbol} @ {price}, realized PnL: {position.realized_pnl:.2f})")
            else:
                # Reduce position
                new_amount = position.amount - amount
                
                position.amount = new_amount
                position.realized_pnl += realized_pnl
                position.current_price = price
                position.value = new_amount * price
                position.unrealized_pnl = position.value - (new_amount * position.entry_price)
                position.unrealized_pnl_percentage = position.unrealized_pnl / (new_amount * position.entry_price) if new_amount > 0 else 0
                position.updated_at = time.time()
                
                logger.info(f"Reduced position: {position.id} ({exchange}:{symbol} -{amount} @ {price}, realized PnL: {realized_pnl:.2f})")
            
            # Update metadata
            if metadata:
                if not position.metadata:
                    position.metadata = {}
                position.metadata.update(metadata)
            
            # Commit changes
            await session.commit()
            
            return True
    
    async def reset_positions(self):
        """Reset all positions (close all open positions)."""
        if not self.async_session:
            return
        
        async with self.async_session() as session:
            # Get all open positions
            result = await session.execute(
                select(Position).where(Position.status == "open")
            )
            positions = result.scalars().all()
            
            # Close positions
            for position in positions:
                position.status = "closed"
                position.closed_at = time.time()
                position.updated_at = time.time()
                position.unrealized_pnl = 0
                position.unrealized_pnl_percentage = 0
            
            # Commit changes
            if positions:
                await session.commit()
            
            logger.info(f"Reset {len(positions)} positions")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up position manager...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Position manager cleaned up successfully")
