"""
Execution Algorithms for Institutional Crypto Trading System

This module implements various execution algorithms for trading orders.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import numpy as np
import pandas as pd

from src.services.execution.order_manager import OrderManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseExecutionAlgorithm:
    """
    Base class for execution algorithms.
    Provides common functionality for order execution.
    """
    
    def __init__(self, order_manager: OrderManager):
        """
        Initialize the execution algorithm.
        
        Args:
            order_manager: Order manager instance
        """
        self.order_manager = order_manager
    
    async def execute(self, params: Dict) -> Dict:
        """
        Execute the algorithm.
        
        Args:
            params: Algorithm parameters
            
        Returns:
            Dict: Execution result
        """
        raise NotImplementedError("Subclasses must implement execute()")


class MarketOrderAlgorithm(BaseExecutionAlgorithm):
    """
    Market order execution algorithm.
    Executes a market order immediately.
    """
    
    async def execute(self, params: Dict) -> Dict:
        """
        Execute a market order.
        
        Args:
            params: Algorithm parameters
                - exchange: Exchange name
                - symbol: Trading pair symbol
                - side: Order side (buy, sell)
                - amount: Order amount
                
        Returns:
            Dict: Execution result
        """
        # Extract parameters
        exchange = params.get("exchange")
        symbol = params.get("symbol")
        side = params.get("side")
        amount = params.get("amount")
        
        # Validate parameters
        if not exchange or not symbol or not side or not amount:
            raise ValueError("Missing required parameters")
        
        # Get exchange
        exchange_instance = self.order_manager.exchanges.get(exchange)
        if not exchange_instance:
            raise ValueError(f"Exchange not found: {exchange}")
        
        # Execute market order
        try:
            # Create order
            result = await exchange_instance.create_market_order(
                symbol=symbol,
                side=side,
                amount=amount
            )
            
            # Get order ID
            order_id = result["id"]
            
            # Create order record
            order = {
                "id": order_id,
                "exchange": exchange,
                "symbol": symbol,
                "type": "market",
                "side": side,
                "amount": amount,
                "price": None,
                "status": result.get("status", "open"),
                "filled": result.get("filled", 0),
                "remaining": result.get("remaining", amount),
                "cost": result.get("cost", 0),
                "fee": result.get("fee", 0),
                "created_at": time.time(),
                "updated_at": time.time(),
                "simulated": False,
                "exchange_data": result
            }
            
            # Store order
            await self.order_manager.add_order(order)
            
            logger.info(f"Executed market order: {order_id} ({exchange}:{symbol} {side} {amount})")
            
            return {
                "order_id": order_id,
                "status": "success",
                "message": "Market order executed successfully"
            }
            
        except Exception as e:
            logger.error(f"Error executing market order: {e}")
            
            return {
                "status": "error",
                "message": f"Error executing market order: {str(e)}"
            }


class LimitOrderAlgorithm(BaseExecutionAlgorithm):
    """
    Limit order execution algorithm.
    Places a limit order at a specified price.
    """
    
    async def execute(self, params: Dict) -> Dict:
        """
        Execute a limit order.
        
        Args:
            params: Algorithm parameters
                - exchange: Exchange name
                - symbol: Trading pair symbol
                - side: Order side (buy, sell)
                - amount: Order amount
                - price: Order price
                
        Returns:
            Dict: Execution result
        """
        # Extract parameters
        exchange = params.get("exchange")
        symbol = params.get("symbol")
        side = params.get("side")
        amount = params.get("amount")
        price = params.get("price")
        
        # Validate parameters
        if not exchange or not symbol or not side or not amount or not price:
            raise ValueError("Missing required parameters")
        
        # Get exchange
        exchange_instance = self.order_manager.exchanges.get(exchange)
        if not exchange_instance:
            raise ValueError(f"Exchange not found: {exchange}")
        
        # Execute limit order
        try:
            # Create order
            result = await exchange_instance.create_limit_order(
                symbol=symbol,
                side=side,
                amount=amount,
                price=price
            )
            
            # Get order ID
            order_id = result["id"]
            
            # Create order record
            order = {
                "id": order_id,
                "exchange": exchange,
                "symbol": symbol,
                "type": "limit",
                "side": side,
                "amount": amount,
                "price": price,
                "status": result.get("status", "open"),
                "filled": result.get("filled", 0),
                "remaining": result.get("remaining", amount),
                "cost": result.get("cost", 0),
                "fee": result.get("fee", 0),
                "created_at": time.time(),
                "updated_at": time.time(),
                "simulated": False,
                "exchange_data": result
            }
            
            # Store order
            await self.order_manager.add_order(order)
            
            logger.info(f"Executed limit order: {order_id} ({exchange}:{symbol} {side} {amount} @ {price})")
            
            return {
                "order_id": order_id,
                "status": "success",
                "message": "Limit order executed successfully"
            }
            
        except Exception as e:
            logger.error(f"Error executing limit order: {e}")
            
            return {
                "status": "error",
                "message": f"Error executing limit order: {str(e)}"
            }


class TWAPAlgorithm(BaseExecutionAlgorithm):
    """
    Time-Weighted Average Price (TWAP) execution algorithm.
    Splits an order into smaller chunks and executes them over time.
    """
    
    async def execute(self, params: Dict) -> Dict:
        """
        Execute a TWAP order.
        
        Args:
            params: Algorithm parameters
                - exchange: Exchange name
                - symbol: Trading pair symbol
                - side: Order side (buy, sell)
                - amount: Total order amount
                - duration: Duration in seconds
                - num_slices: Number of order slices
                
        Returns:
            Dict: Execution result
        """
        # Extract parameters
        exchange = params.get("exchange")
        symbol = params.get("symbol")
        side = params.get("side")
        amount = params.get("amount")
        duration = params.get("duration", 3600)  # Default: 1 hour
        num_slices = params.get("num_slices", 10)  # Default: 10 slices
        
        # Validate parameters
        if not exchange or not symbol or not side or not amount:
            raise ValueError("Missing required parameters")
        
        # Get exchange
        exchange_instance = self.order_manager.exchanges.get(exchange)
        if not exchange_instance:
            raise ValueError(f"Exchange not found: {exchange}")
        
        # Calculate slice amount and interval
        slice_amount = amount / num_slices
        interval = duration / num_slices
        
        # Generate algorithm ID
        algorithm_id = str(uuid.uuid4())
        
        # Start execution task
        asyncio.create_task(self._execute_twap(
            algorithm_id=algorithm_id,
            exchange=exchange,
            exchange_instance=exchange_instance,
            symbol=symbol,
            side=side,
            slice_amount=slice_amount,
            interval=interval,
            num_slices=num_slices
        ))
        
        logger.info(f"Started TWAP execution: {algorithm_id} ({exchange}:{symbol} {side} {amount} over {duration}s in {num_slices} slices)")
        
        return {
            "algorithm_id": algorithm_id,
            "status": "started",
            "message": "TWAP execution started",
            "params": {
                "exchange": exchange,
                "symbol": symbol,
                "side": side,
                "amount": amount,
                "duration": duration,
                "num_slices": num_slices,
                "slice_amount": slice_amount,
                "interval": interval
            }
        }
    
    async def _execute_twap(
        self,
        algorithm_id: str,
        exchange: str,
        exchange_instance: object,
        symbol: str,
        side: str,
        slice_amount: float,
        interval: float,
        num_slices: int
    ):
        """
        Execute TWAP algorithm.
        
        Args:
            algorithm_id: Algorithm ID
            exchange: Exchange name
            exchange_instance: Exchange instance
            symbol: Trading pair symbol
            side: Order side
            slice_amount: Amount per slice
            interval: Interval between slices
            num_slices: Number of slices
        """
        order_ids = []
        
        try:
            for i in range(num_slices):
                # Execute market order for slice
                try:
                    # Create order
                    result = await exchange_instance.create_market_order(
                        symbol=symbol,
                        side=side,
                        amount=slice_amount
                    )
                    
                    # Get order ID
                    order_id = result["id"]
                    
                    # Create order record
                    order = {
                        "id": order_id,
                        "exchange": exchange,
                        "symbol": symbol,
                        "type": "market",
                        "side": side,
                        "amount": slice_amount,
                        "price": None,
                        "status": result.get("status", "open"),
                        "filled": result.get("filled", 0),
                        "remaining": result.get("remaining", slice_amount),
                        "cost": result.get("cost", 0),
                        "fee": result.get("fee", 0),
                        "created_at": time.time(),
                        "updated_at": time.time(),
                        "simulated": False,
                        "exchange_data": result,
                        "params": {
                            "algorithm": "twap",
                            "algorithm_id": algorithm_id,
                            "slice": i + 1,
                            "num_slices": num_slices
                        }
                    }
                    
                    # Store order
                    await self.order_manager.add_order(order)
                    
                    # Add order ID to list
                    order_ids.append(order_id)
                    
                    logger.info(f"TWAP slice {i+1}/{num_slices} executed: {order_id} ({exchange}:{symbol} {side} {slice_amount})")
                    
                except Exception as e:
                    logger.error(f"Error executing TWAP slice {i+1}/{num_slices}: {e}")
                
                # Wait for next slice
                if i < num_slices - 1:
                    await asyncio.sleep(interval)
            
            logger.info(f"TWAP execution completed: {algorithm_id} ({len(order_ids)}/{num_slices} slices executed)")
            
        except Exception as e:
            logger.error(f"Error in TWAP execution {algorithm_id}: {e}")


class VWAPAlgorithm(BaseExecutionAlgorithm):
    """
    Volume-Weighted Average Price (VWAP) execution algorithm.
    Executes an order based on historical volume profile.
    """
    
    async def execute(self, params: Dict) -> Dict:
        """
        Execute a VWAP order.
        
        Args:
            params: Algorithm parameters
                - exchange: Exchange name
                - symbol: Trading pair symbol
                - side: Order side (buy, sell)
                - amount: Total order amount
                - duration: Duration in seconds
                - num_slices: Number of order slices
                
        Returns:
            Dict: Execution result
        """
        # Extract parameters
        exchange = params.get("exchange")
        symbol = params.get("symbol")
        side = params.get("side")
        amount = params.get("amount")
        duration = params.get("duration", 3600)  # Default: 1 hour
        num_slices = params.get("num_slices", 10)  # Default: 10 slices
        
        # Validate parameters
        if not exchange or not symbol or not side or not amount:
            raise ValueError("Missing required parameters")
        
        # Get exchange
        exchange_instance = self.order_manager.exchanges.get(exchange)
        if not exchange_instance:
            raise ValueError(f"Exchange not found: {exchange}")
        
        # Get historical volume profile
        try:
            # Fetch historical OHLCV data
            timeframe = "1m"  # 1-minute candles
            since = int(time.time() * 1000) - 24 * 60 * 60 * 1000  # 24 hours ago
            ohlcv = await exchange_instance.fetch_ohlcv(symbol, timeframe, since)
            
            # Extract volumes
            volumes = [candle[5] for candle in ohlcv]
            
            # Calculate volume profile
            total_volume = sum(volumes)
            if total_volume == 0:
                # Fallback to equal distribution
                volume_profile = [1 / num_slices] * num_slices
            else:
                # Group volumes into num_slices buckets
                bucket_size = len(volumes) // num_slices
                if bucket_size == 0:
                    bucket_size = 1
                
                buckets = []
                for i in range(0, len(volumes), bucket_size):
                    bucket_volumes = volumes[i:i+bucket_size]
                    buckets.append(sum(bucket_volumes))
                
                # Ensure we have exactly num_slices buckets
                while len(buckets) > num_slices:
                    buckets[-2] += buckets[-1]
                    buckets.pop()
                
                while len(buckets) < num_slices:
                    buckets.append(0)
                
                # Calculate volume profile
                bucket_total = sum(buckets)
                if bucket_total == 0:
                    volume_profile = [1 / num_slices] * num_slices
                else:
                    volume_profile = [v / bucket_total for v in buckets]
            
        except Exception as e:
            logger.error(f"Error getting volume profile: {e}")
            # Fallback to equal distribution
            volume_profile = [1 / num_slices] * num_slices
        
        # Calculate slice amounts based on volume profile
        slice_amounts = [amount * profile for profile in volume_profile]
        
        # Calculate interval
        interval = duration / num_slices
        
        # Generate algorithm ID
        algorithm_id = str(uuid.uuid4())
        
        # Start execution task
        asyncio.create_task(self._execute_vwap(
            algorithm_id=algorithm_id,
            exchange=exchange,
            exchange_instance=exchange_instance,
            symbol=symbol,
            side=side,
            slice_amounts=slice_amounts,
            interval=interval,
            num_slices=num_slices
        ))
        
        logger.info(f"Started VWAP execution: {algorithm_id} ({exchange}:{symbol} {side} {amount} over {duration}s in {num_slices} slices)")
        
        return {
            "algorithm_id": algorithm_id,
            "status": "started",
            "message": "VWAP execution started",
            "params": {
                "exchange": exchange,
                "symbol": symbol,
                "side": side,
                "amount": amount,
                "duration": duration,
                "num_slices": num_slices,
                "slice_amounts": slice_amounts,
                "interval": interval,
                "volume_profile": volume_profile
            }
        }
    
    async def _execute_vwap(
        self,
        algorithm_id: str,
        exchange: str,
        exchange_instance: object,
        symbol: str,
        side: str,
        slice_amounts: List[float],
        interval: float,
        num_slices: int
    ):
        """
        Execute VWAP algorithm.
        
        Args:
            algorithm_id: Algorithm ID
            exchange: Exchange name
            exchange_instance: Exchange instance
            symbol: Trading pair symbol
            side: Order side
            slice_amounts: Amounts per slice
            interval: Interval between slices
            num_slices: Number of slices
        """
        order_ids = []
        
        try:
            for i in range(num_slices):
                # Get slice amount
                slice_amount = slice_amounts[i]
                
                # Skip if slice amount is too small
                if slice_amount < 0.00001:
                    logger.info(f"VWAP slice {i+1}/{num_slices} skipped: amount too small ({slice_amount})")
                    continue
                
                # Execute market order for slice
                try:
                    # Create order
                    result = await exchange_instance.create_market_order(
                        symbol=symbol,
                        side=side,
                        amount=slice_amount
                    )
                    
                    # Get order ID
                    order_id = result["id"]
                    
                    # Create order record
                    order = {
                        "id": order_id,
                        "exchange": exchange,
                        "symbol": symbol,
                        "type": "market",
                        "side": side,
                        "amount": slice_amount,
                        "price": None,
                        "status": result.get("status", "open"),
                        "filled": result.get("filled", 0),
                        "remaining": result.get("remaining", slice_amount),
                        "cost": result.get("cost", 0),
                        "fee": result.get("fee", 0),
                        "created_at": time.time(),
                        "updated_at": time.time(),
                        "simulated": False,
                        "exchange_data": result,
                        "params": {
                            "algorithm": "vwap",
                            "algorithm_id": algorithm_id,
                            "slice": i + 1,
                            "num_slices": num_slices
                        }
                    }
                    
                    # Store order
                    await self.order_manager.add_order(order)
                    
                    # Add order ID to list
                    order_ids.append(order_id)
                    
                    logger.info(f"VWAP slice {i+1}/{num_slices} executed: {order_id} ({exchange}:{symbol} {side} {slice_amount})")
                    
                except Exception as e:
                    logger.error(f"Error executing VWAP slice {i+1}/{num_slices}: {e}")
                
                # Wait for next slice
                if i < num_slices - 1:
                    await asyncio.sleep(interval)
            
            logger.info(f"VWAP execution completed: {algorithm_id} ({len(order_ids)}/{num_slices} slices executed)")
            
        except Exception as e:
            logger.error(f"Error in VWAP execution {algorithm_id}: {e}")
