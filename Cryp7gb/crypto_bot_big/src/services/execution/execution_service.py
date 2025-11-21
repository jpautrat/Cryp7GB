"""
Execution Service for Institutional Crypto Trading System

This module implements a microservice for executing trading orders
and managing order lifecycle.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import ccxt.async_support as ccxt
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Body

from src.infrastructure.microservice import Microservice
from src.infrastructure.config import get_config
from src.services.execution.order_manager import OrderManager
from src.services.execution.execution_algorithms import (
    MarketOrderAlgorithm,
    LimitOrderAlgorithm,
    TWAPAlgorithm,
    VWAPAlgorithm
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExecutionService(Microservice):
    """
    Execution service for executing trading orders.
    Handles order execution, smart order routing, and order lifecycle management.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8503,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the execution service.

        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="execution",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )

        # Execution state
        self.exchanges = {}
        self.order_manager = None
        self.execution_algorithms = {}
        self.order_count = 0

        # Execution settings
        self.max_open_orders = 100
        self.simulation_mode = False  # Always use real trading for institutional-grade system

        # Background tasks
        self.order_monitoring_task = None

        # Set up API routes
        self.setup_api_routes()

    def setup_api_routes(self):
        """Set up API routes for the execution service."""
        router = APIRouter(prefix="/execution", tags=["Execution"])

        @router.get("/orders")
        async def get_orders(
            status: Optional[str] = Query(None, description="Filter by order status"),
            symbol: Optional[str] = Query(None, description="Filter by symbol"),
            limit: int = Query(100, description="Number of orders to return")
        ):
            """Get orders."""
            orders = await self.order_manager.get_orders(status=status, symbol=symbol, limit=limit)
            return {"orders": orders}

        @router.get("/orders/{order_id}")
        async def get_order(order_id: str):
            """Get order details."""
            order = await self.order_manager.get_order(order_id)
            if not order:
                raise HTTPException(status_code=404, detail=f"Order not found: {order_id}")

            return order

        @router.post("/orders")
        async def create_order(order: Dict = Body(...)):
            """
            Create a new order.

            Args:
                order: Order definition
            """
            try:
                order_id = await self.execute_order(
                    exchange=order.get("exchange"),
                    symbol=order.get("symbol"),
                    order_type=order.get("type"),
                    side=order.get("side"),
                    amount=order.get("amount"),
                    price=order.get("price"),
                    params=order.get("params", {})
                )

                return {"order_id": order_id, "message": "Order created successfully"}

            except Exception as e:
                logger.error(f"Error creating order: {e}")
                raise HTTPException(status_code=500, detail=f"Error creating order: {str(e)}")

        @router.post("/orders/{order_id}/cancel")
        async def cancel_order(order_id: str):
            """
            Cancel an order.

            Args:
                order_id: Order ID
            """
            try:
                success = await self.order_manager.cancel_order(order_id)
                if not success:
                    raise HTTPException(status_code=500, detail=f"Failed to cancel order: {order_id}")

                return {"message": f"Order {order_id} cancelled successfully"}

            except Exception as e:
                logger.error(f"Error cancelling order: {e}")
                raise HTTPException(status_code=500, detail=f"Error cancelling order: {str(e)}")

        @router.post("/algorithms/{algorithm_id}")
        async def execute_algorithm(
            algorithm_id: str,
            params: Dict = Body(...)
        ):
            """
            Execute a trading algorithm.

            Args:
                algorithm_id: Algorithm ID
                params: Algorithm parameters
            """
            try:
                if algorithm_id not in self.execution_algorithms:
                    raise HTTPException(status_code=404, detail=f"Algorithm not found: {algorithm_id}")

                # Get algorithm
                algorithm = self.execution_algorithms[algorithm_id]

                # Execute algorithm
                result = await algorithm.execute(params)

                return result

            except Exception as e:
                logger.error(f"Error executing algorithm: {e}")
                raise HTTPException(status_code=500, detail=f"Error executing algorithm: {str(e)}")

        # Add router to app
        self.app.include_router(router)

    async def initialize(self):
        """Initialize the execution service."""
        logger.info("Initializing execution service...")

        # Load configuration
        config = get_config()
        self.max_open_orders = config.get("services.execution.max_open_orders", 100)

        # Check if we're in simulation or test mode
        simulation_mode = config.get("system.simulation_mode", False)
        test_mode = config.get("system.test_mode", False)

        # Ensure we're in live trading mode only - no simulation or test modes allowed
        if simulation_mode or test_mode:
            error_msg = "CRITICAL ERROR: Simulation and test modes are not allowed in this institutional-grade system. Only live trading with real data is supported."
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Always use real trading for institutional-grade system
        self.simulation_mode = False

        # Initialize exchanges
        await self.initialize_exchanges()

        # Initialize order manager
        self.order_manager = OrderManager(exchanges=self.exchanges)
        await self.order_manager.initialize()

        # Initialize execution algorithms
        self.execution_algorithms = {
            "market": MarketOrderAlgorithm(self.order_manager),
            "limit": LimitOrderAlgorithm(self.order_manager),
            "twap": TWAPAlgorithm(self.order_manager),
            "vwap": VWAPAlgorithm(self.order_manager)
        }

        # Start order monitoring task
        self.order_monitoring_task = asyncio.create_task(self._monitor_orders())

        # Subscribe to trading signals
        await self.subscribe_to_topic("trading_signals", self.handle_trading_signal)

        # Subscribe to control messages
        await self.subscribe_to_topic("execution_control", self.handle_control_message)

        logger.info("Execution service initialized successfully")

    async def initialize_exchanges(self):
        """Initialize exchange connections."""
        config = get_config()
        exchange_names = config.get("trading.exchanges", ["kraken"])

        for exchange_name in exchange_names:
            try:
                # Initialize exchange
                if exchange_name.lower() == "kraken":
                    exchange = ccxt.kraken({
                        'enableRateLimit': True,
                        'options': {
                            'fetchOrderBookLimit': 100,
                        }
                    })
                else:
                    # For future expansion to other exchanges
                    exchange = getattr(ccxt, exchange_name.lower())({
                        'enableRateLimit': True
                    })

                # Load markets
                await exchange.load_markets()

                # Set API credentials if not in simulation mode
                if not self.simulation_mode:
                    api_key = config.get(f"exchanges.{exchange_name}.api_key")
                    api_secret = config.get(f"exchanges.{exchange_name}.api_secret")

                    if api_key and api_secret:
                        exchange.apiKey = api_key
                        exchange.secret = api_secret
                        logger.info(f"Set API credentials for {exchange_name}")
                    else:
                        logger.warning(f"No API credentials found for {exchange_name}")

                # Store exchange instance
                self.exchanges[exchange_name] = exchange

                logger.info(f"Initialized exchange: {exchange_name}")

            except Exception as e:
                logger.error(f"Error initializing exchange {exchange_name}: {e}")

    async def execute_order(
        self,
        exchange: str,
        symbol: str,
        order_type: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        params: Optional[Dict] = None
    ) -> str:
        """
        Execute a trading order.

        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            order_type: Order type (market, limit, etc.)
            side: Order side (buy, sell)
            amount: Order amount
            price: Order price (for limit orders)
            params: Additional order parameters

        Returns:
            str: Order ID
        """
        # Check if exchange is available
        if exchange not in self.exchanges:
            raise ValueError(f"Exchange not found: {exchange}")

        # Check if we're in simulation mode
        if self.simulation_mode:
            # Create simulated order
            order_id = str(uuid.uuid4())

            # Create order record
            order = {
                "id": order_id,
                "exchange": exchange,
                "symbol": symbol,
                "type": order_type,
                "side": side,
                "amount": amount,
                "price": price,
                "params": params or {},
                "status": "open",
                "filled": 0,
                "remaining": amount,
                "cost": 0,
                "fee": 0,
                "created_at": time.time(),
                "updated_at": time.time(),
                "simulated": True
            }

            # Store order
            await self.order_manager.add_order(order)

            logger.info(f"Created simulated order: {order_id} ({exchange}:{symbol} {side} {amount} {order_type})")

            # Update order count
            self.order_count += 1

            return order_id
        else:
            # Execute real order
            try:
                # Get exchange instance
                exchange_instance = self.exchanges[exchange]

                # Create order
                if order_type == "market":
                    result = await exchange_instance.create_market_order(
                        symbol=symbol,
                        side=side,
                        amount=amount,
                        params=params or {}
                    )
                elif order_type == "limit":
                    if not price:
                        raise ValueError("Price is required for limit orders")

                    result = await exchange_instance.create_limit_order(
                        symbol=symbol,
                        side=side,
                        amount=amount,
                        price=price,
                        params=params or {}
                    )
                else:
                    raise ValueError(f"Unsupported order type: {order_type}")

                # Get order ID
                order_id = result["id"]

                # Create order record
                order = {
                    "id": order_id,
                    "exchange": exchange,
                    "symbol": symbol,
                    "type": order_type,
                    "side": side,
                    "amount": amount,
                    "price": price,
                    "params": params or {},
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

                logger.info(f"Created order: {order_id} ({exchange}:{symbol} {side} {amount} {order_type})")

                # Update order count
                self.order_count += 1

                return order_id

            except Exception as e:
                logger.error(f"Error executing order: {e}")
                raise

    async def _monitor_orders(self):
        """Monitor open orders and update their status."""
        while self.running:
            try:
                # Get open orders
                open_orders = await self.order_manager.get_orders(status="open")

                for order in open_orders:
                    # Skip simulated orders
                    if order.get("simulated", False):
                        continue

                    # Get exchange and order ID
                    exchange_name = order["exchange"]
                    order_id = order["id"]
                    symbol = order["symbol"]

                    # Check if exchange is available
                    if exchange_name not in self.exchanges:
                        continue

                    # Get exchange instance
                    exchange = self.exchanges[exchange_name]

                    try:
                        # Fetch order status
                        order_status = await exchange.fetch_order(order_id, symbol)

                        # Update order
                        await self.order_manager.update_order(
                            order_id=order_id,
                            status=order_status.get("status", order["status"]),
                            filled=order_status.get("filled", order["filled"]),
                            remaining=order_status.get("remaining", order["remaining"]),
                            cost=order_status.get("cost", order["cost"]),
                            fee=order_status.get("fee", order["fee"]),
                            exchange_data=order_status
                        )

                    except Exception as e:
                        logger.error(f"Error updating order {order_id}: {e}")

                # Sleep for a while
                await asyncio.sleep(5)

            except Exception as e:
                logger.error(f"Error in order monitoring: {e}")
                await asyncio.sleep(10)

    async def handle_trading_signal(self, message: Dict):
        """
        Handle trading signals.

        Args:
            message: Trading signal message
        """
        try:
            # Extract signal data
            strategy_id = message.get("strategy_id")
            signal_id = message.get("signal_id")
            timestamp = message.get("timestamp")
            signal = message.get("signal")

            if not strategy_id or not signal_id or not signal:
                logger.warning(f"Invalid trading signal message: {message}")
                return

            # Extract signal details
            symbol = signal.get("symbol")
            direction = signal.get("direction")
            confidence = signal.get("confidence", 0.0)

            if not symbol or not direction:
                logger.warning(f"Invalid signal data: {signal}")
                return

            # Determine order parameters
            exchange = "kraken"  # Default to Kraken
            order_type = "market"  # Default to market orders
            side = "buy" if direction == "buy" else "sell"

            # Determine order amount based on confidence
            # This is a simple example - in a real system, you would use a more sophisticated position sizing algorithm
            base_amount = 0.001  # 0.001 BTC
            amount = base_amount * confidence

            # Execute order
            try:
                order_id = await self.execute_order(
                    exchange=exchange,
                    symbol=symbol,
                    order_type=order_type,
                    side=side,
                    amount=amount
                )

                logger.info(f"Executed order {order_id} based on signal {signal_id} from strategy {strategy_id}")

                # Publish order execution event
                await self.publish_message(
                    topic="order_executions",
                    message={
                        "order_id": order_id,
                        "signal_id": signal_id,
                        "strategy_id": strategy_id,
                        "timestamp": time.time(),
                        "exchange": exchange,
                        "symbol": symbol,
                        "type": order_type,
                        "side": side,
                        "amount": amount
                    }
                )

            except Exception as e:
                logger.error(f"Error executing order for signal {signal_id}: {e}")

                # Publish order execution failure event
                await self.publish_message(
                    topic="order_execution_failures",
                    message={
                        "signal_id": signal_id,
                        "strategy_id": strategy_id,
                        "timestamp": time.time(),
                        "error": str(e)
                    }
                )

        except Exception as e:
            logger.error(f"Error handling trading signal: {e}")

    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the execution service.

        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return

            action = message["action"]

            if action == "cancel_order":
                # Cancel an order
                order_id = message.get("order_id")

                if not order_id:
                    logger.warning(f"Invalid cancel_order message: {message}")
                    return

                await self.order_manager.cancel_order(order_id)

            elif action == "cancel_all_orders":
                # Cancel all orders
                exchange = message.get("exchange")
                symbol = message.get("symbol")

                await self.order_manager.cancel_all_orders(exchange, symbol)

            elif action == "set_simulation_mode":
                # Set simulation mode
                simulation_mode = message.get("simulation_mode")

                if simulation_mode is None:
                    logger.warning(f"Invalid set_simulation_mode message: {message}")
                    return

                self.simulation_mode = simulation_mode
                logger.info(f"Set simulation mode to {simulation_mode}")

            else:
                logger.warning(f"Unknown control action: {action}")

        except Exception as e:
            logger.error(f"Error handling control message: {e}")

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up execution service...")

        # Cancel order monitoring task
        if self.order_monitoring_task:
            self.order_monitoring_task.cancel()
            try:
                await self.order_monitoring_task
            except asyncio.CancelledError:
                pass

        # Close exchange connections
        for exchange_name, exchange in self.exchanges.items():
            try:
                await exchange.close()
                logger.info(f"Closed exchange connection: {exchange_name}")
            except Exception as e:
                logger.error(f"Error closing exchange connection {exchange_name}: {e}")

        # Clean up order manager
        if self.order_manager:
            await self.order_manager.cleanup()

    def get_metrics(self) -> Dict:
        """
        Get service metrics.

        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()

        # Add execution service specific metrics
        metrics.update({
            "order_count": self.order_count,
            "simulation_mode": self.simulation_mode,
            "exchanges": list(self.exchanges.keys())
        })

        # Add order manager metrics
        if self.order_manager:
            order_metrics = self.order_manager.get_metrics()
            metrics.update(order_metrics)

        return metrics


async def main():
    """Run the execution service."""
    service = ExecutionService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
