"""
Order Manager for Institutional Crypto Trading System

This module implements functionality for managing trading orders
and their lifecycle.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union

import aiohttp
import ccxt.async_support as ccxt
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

# Order table definition
class Order(Base):
    __tablename__ = "orders"
    
    id = sa.Column(sa.String(36), primary_key=True)
    exchange = sa.Column(sa.String(50), nullable=False)
    symbol = sa.Column(sa.String(20), nullable=False)
    type = sa.Column(sa.String(20), nullable=False)
    side = sa.Column(sa.String(10), nullable=False)
    amount = sa.Column(sa.Float, nullable=False)
    price = sa.Column(sa.Float, nullable=True)
    status = sa.Column(sa.String(20), nullable=False)
    filled = sa.Column(sa.Float, nullable=False)
    remaining = sa.Column(sa.Float, nullable=False)
    cost = sa.Column(sa.Float, nullable=False)
    fee = sa.Column(sa.Float, nullable=False)
    created_at = sa.Column(sa.Float, nullable=False)
    updated_at = sa.Column(sa.Float, nullable=False)
    simulated = sa.Column(sa.Boolean, nullable=False)
    params = sa.Column(sa.JSON, nullable=True)
    exchange_data = sa.Column(sa.JSON, nullable=True)
    
    def to_dict(self):
        return {
            "id": self.id,
            "exchange": self.exchange,
            "symbol": self.symbol,
            "type": self.type,
            "side": self.side,
            "amount": self.amount,
            "price": self.price,
            "status": self.status,
            "filled": self.filled,
            "remaining": self.remaining,
            "cost": self.cost,
            "fee": self.fee,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "simulated": self.simulated,
            "params": self.params,
            "exchange_data": self.exchange_data
        }


class OrderManager:
    """
    Manager for trading orders.
    Handles order storage, updates, and lifecycle management.
    """
    
    def __init__(
        self,
        exchanges: Dict[str, ccxt.Exchange],
        db_url: Optional[str] = None
    ):
        """
        Initialize the order manager.
        
        Args:
            exchanges: Dictionary of exchange instances
            db_url: Database URL for order storage
        """
        self.exchanges = exchanges
        self.db_url = db_url
        self.engine = None
        self.async_session = None
        
        # Order metrics
        self.metrics = {
            "orders_created": 0,
            "orders_filled": 0,
            "orders_cancelled": 0,
            "orders_failed": 0
        }
    
    async def initialize(self):
        """Initialize the order manager."""
        logger.info("Initializing order manager...")
        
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
        
        logger.info("Order manager initialized successfully")
    
    async def add_order(self, order_data: Dict) -> str:
        """
        Add a new order.
        
        Args:
            order_data: Order data
            
        Returns:
            str: Order ID
        """
        if not self.async_session:
            return order_data["id"]
        
        # Create order record
        order = Order(
            id=order_data["id"],
            exchange=order_data["exchange"],
            symbol=order_data["symbol"],
            type=order_data["type"],
            side=order_data["side"],
            amount=order_data["amount"],
            price=order_data.get("price"),
            status=order_data["status"],
            filled=order_data["filled"],
            remaining=order_data["remaining"],
            cost=order_data["cost"],
            fee=order_data["fee"],
            created_at=order_data["created_at"],
            updated_at=order_data["updated_at"],
            simulated=order_data["simulated"],
            params=order_data.get("params"),
            exchange_data=order_data.get("exchange_data")
        )
        
        # Save order record
        async with self.async_session() as session:
            session.add(order)
            await session.commit()
        
        # Update metrics
        self.metrics["orders_created"] += 1
        
        logger.info(f"Added order: {order_data['id']} ({order_data['exchange']}:{order_data['symbol']} {order_data['side']} {order_data['amount']} {order_data['type']})")
        
        return order_data["id"]
    
    async def get_order(self, order_id: str) -> Optional[Dict]:
        """
        Get order details.
        
        Args:
            order_id: Order ID
            
        Returns:
            Dict: Order details or None if not found
        """
        if not self.async_session:
            return None
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalars().first()
            
            if order:
                return order.to_dict()
        
        return None
    
    async def get_orders(
        self,
        status: Optional[str] = None,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get orders.
        
        Args:
            status: Filter by order status
            symbol: Filter by symbol
            limit: Number of orders to return
            
        Returns:
            List[Dict]: List of orders
        """
        if not self.async_session:
            return []
        
        async with self.async_session() as session:
            query = select(Order)
            
            # Apply filters
            if status:
                query = query.where(Order.status == status)
            if symbol:
                query = query.where(Order.symbol == symbol)
            
            # Apply limit and order by
            query = query.order_by(Order.created_at.desc()).limit(limit)
            
            result = await session.execute(query)
            orders = result.scalars().all()
            
            return [order.to_dict() for order in orders]
    
    async def update_order(
        self,
        order_id: str,
        status: Optional[str] = None,
        filled: Optional[float] = None,
        remaining: Optional[float] = None,
        cost: Optional[float] = None,
        fee: Optional[float] = None,
        exchange_data: Optional[Dict] = None
    ) -> bool:
        """
        Update order details.
        
        Args:
            order_id: Order ID
            status: New order status
            filled: New filled amount
            remaining: New remaining amount
            cost: New cost
            fee: New fee
            exchange_data: New exchange data
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(Order).where(Order.id == order_id)
            )
            order = result.scalars().first()
            
            if not order:
                return False
            
            # Update order fields
            if status:
                # Check if order was filled
                if order.status != "filled" and status == "filled":
                    self.metrics["orders_filled"] += 1
                
                # Check if order failed
                if order.status != "failed" and status == "failed":
                    self.metrics["orders_failed"] += 1
                
                order.status = status
            
            if filled is not None:
                order.filled = filled
            
            if remaining is not None:
                order.remaining = remaining
            
            if cost is not None:
                order.cost = cost
            
            if fee is not None:
                order.fee = fee
            
            if exchange_data:
                order.exchange_data = exchange_data
            
            # Update updated_at
            order.updated_at = time.time()
            
            # Commit changes
            await session.commit()
            
            logger.info(f"Updated order: {order_id}")
            
            return True
    
    async def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID
            
        Returns:
            bool: Success status
        """
        # Get order details
        order = await self.get_order(order_id)
        if not order:
            logger.warning(f"Order not found: {order_id}")
            return False
        
        # Check if order is already closed
        if order["status"] in ["filled", "canceled", "failed"]:
            logger.warning(f"Order already closed: {order_id} (status: {order['status']})")
            return False
        
        # Check if order is simulated
        if order["simulated"]:
            # Update order status
            await self.update_order(
                order_id=order_id,
                status="canceled"
            )
            
            # Update metrics
            self.metrics["orders_cancelled"] += 1
            
            logger.info(f"Cancelled simulated order: {order_id}")
            
            return True
        
        # Cancel real order
        try:
            # Get exchange
            exchange_name = order["exchange"]
            if exchange_name not in self.exchanges:
                logger.warning(f"Exchange not found: {exchange_name}")
                return False
            
            exchange = self.exchanges[exchange_name]
            
            # Cancel order
            await exchange.cancel_order(order_id, order["symbol"])
            
            # Update order status
            await self.update_order(
                order_id=order_id,
                status="canceled"
            )
            
            # Update metrics
            self.metrics["orders_cancelled"] += 1
            
            logger.info(f"Cancelled order: {order_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            return False
    
    async def cancel_all_orders(
        self,
        exchange: Optional[str] = None,
        symbol: Optional[str] = None
    ) -> int:
        """
        Cancel all open orders.
        
        Args:
            exchange: Filter by exchange
            symbol: Filter by symbol
            
        Returns:
            int: Number of orders cancelled
        """
        # Get open orders
        open_orders = await self.get_orders(status="open")
        
        # Filter orders
        if exchange:
            open_orders = [o for o in open_orders if o["exchange"] == exchange]
        if symbol:
            open_orders = [o for o in open_orders if o["symbol"] == symbol]
        
        # Cancel orders
        cancelled = 0
        for order in open_orders:
            success = await self.cancel_order(order["id"])
            if success:
                cancelled += 1
        
        logger.info(f"Cancelled {cancelled} orders")
        
        return cancelled
    
    def get_metrics(self) -> Dict:
        """
        Get order metrics.
        
        Returns:
            Dict: Order metrics
        """
        return {
            "orders_created": self.metrics["orders_created"],
            "orders_filled": self.metrics["orders_filled"],
            "orders_cancelled": self.metrics["orders_cancelled"],
            "orders_failed": self.metrics["orders_failed"]
        }
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up order manager...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Order manager cleaned up successfully")
