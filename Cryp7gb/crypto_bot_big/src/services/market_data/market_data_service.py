"""
Market Data Service for Institutional Crypto Trading System

This module implements a microservice for collecting, processing, and distributing
market data from cryptocurrency exchanges, with a focus on Kraken.
"""

import asyncio
import json
import logging
import sys
import time
import os
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import ccxt.async_support as ccxt
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from src.infrastructure.microservice import Microservice
from src.infrastructure.config import get_config
from src.infrastructure.event_loop_patch import ensure_patched

# Apply event loop patch for Windows
ensure_patched()
logging.info("Ensured event loop is properly configured for Windows")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarketDataService(Microservice):
    """
    Market data service for collecting and distributing market data.
    Focuses on real-time data collection from Kraken.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8501,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the market data service.

        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="market_data",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )

        # Market data state
        self.exchanges = {}
        self.market_data = {}
        self.order_books = {}
        self.trading_pairs = {}
        self.last_update = {}
        self.update_count = 0

        # Cache settings
        self.cache_size = 1000
        self.update_interval_ms = 100

        # Background tasks
        self.data_collection_tasks = []

        # Set up API routes
        self.setup_api_routes()

    def setup_api_routes(self):
        """Set up API routes for the market data service."""
        router = APIRouter(prefix="/market-data", tags=["Market Data"])

        @router.get("/exchanges")
        async def get_exchanges():
            """Get available exchanges."""
            return {"exchanges": list(self.exchanges.keys())}

        @router.get("/pairs")
        async def get_trading_pairs(exchange: str = Query(..., description="Exchange name")):
            """Get available trading pairs for an exchange."""
            if exchange not in self.trading_pairs:
                raise HTTPException(status_code=404, detail=f"Exchange not found: {exchange}")

            return {"pairs": self.trading_pairs[exchange]}

        @router.get("/ticker")
        async def get_ticker(
            exchange: str = Query(..., description="Exchange name"),
            symbol: str = Query(..., description="Trading pair symbol")
        ):
            """Get current ticker data for a trading pair."""
            key = f"{exchange}:{symbol}"
            if key not in self.market_data:
                raise HTTPException(status_code=404, detail=f"Market data not found for {key}")

            return self.market_data[key].get("ticker", {})

        @router.get("/orderbook")
        async def get_order_book(
            exchange: str = Query(..., description="Exchange name"),
            symbol: str = Query(..., description="Trading pair symbol"),
            depth: int = Query(10, description="Order book depth")
        ):
            """Get current order book for a trading pair."""
            key = f"{exchange}:{symbol}"
            if key not in self.order_books:
                raise HTTPException(status_code=404, detail=f"Order book not found for {key}")

            order_book = self.order_books[key]

            # Limit depth
            limited_order_book = {
                "bids": order_book["bids"][:depth],
                "asks": order_book["asks"][:depth],
                "timestamp": order_book["timestamp"],
                "datetime": order_book["datetime"],
                "nonce": order_book.get("nonce")
            }

            return limited_order_book

        @router.get("/ohlcv")
        async def get_ohlcv(
            exchange: str = Query(..., description="Exchange name"),
            symbol: str = Query(..., description="Trading pair symbol"),
            timeframe: str = Query("1m", description="Timeframe (e.g., 1m, 5m, 1h)"),
            limit: int = Query(100, description="Number of candles")
        ):
            """Get OHLCV (candle) data for a trading pair."""
            try:
                if exchange not in self.exchanges:
                    raise HTTPException(status_code=404, detail=f"Exchange not found: {exchange}")

                exchange_instance = self.exchanges[exchange]
                candles = await exchange_instance.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)

                # Convert to DataFrame for easier processing
                df = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])
                df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms")

                # Convert to list of dictionaries for JSON response
                candles_json = df.to_dict(orient="records")

                return {"candles": candles_json}

            except Exception as e:
                logger.error(f"Error fetching OHLCV data: {e}")
                raise HTTPException(status_code=500, detail=f"Error fetching OHLCV data: {str(e)}")

        # Add router to app
        self.app.include_router(router)

    async def initialize(self):
        """Initialize the market data service for institutional-grade operation."""
        logger.info("=" * 80)
        logger.info("INITIALIZING MARKET DATA SERVICE FOR INSTITUTIONAL-GRADE OPERATION")
        logger.info("=" * 80)

        # Load configuration
        config = get_config()
        self.cache_size = config.get("services.market_data.cache_size", 1000)
        self.update_interval_ms = config.get("services.market_data.update_interval_ms", 100)

        # Check if we're in simulation or test mode
        simulation_mode = config.get("system.simulation_mode", False)
        test_mode = config.get("system.test_mode", False)
        use_real_data = config.get("system.use_real_data", True)

        # Enforce institutional-grade requirements
        # Override any config settings to ensure we're always using real data
        config.set("system.simulation_mode", False)
        config.set("system.test_mode", False)
        config.set("system.use_real_data", True)

        # Log the institutional-grade configuration
        logger.info("INSTITUTIONAL-GRADE MARKET DATA CONFIGURATION:")
        logger.info(f"  - Simulation Mode: DISABLED")
        logger.info(f"  - Test Mode: DISABLED")
        logger.info(f"  - Use Real Data: ENFORCED")
        logger.info(f"  - Cache Size: {self.cache_size} entries")
        logger.info(f"  - Update Interval: {self.update_interval_ms} ms")

        # Ensure we're in live trading mode only with real data
        if simulation_mode or test_mode or not use_real_data:
            error_msg = "CRITICAL ERROR: Non-institutional-grade settings detected. This system requires:"
            error_msg += "\n  - No simulation mode"
            error_msg += "\n  - No test mode"
            error_msg += "\n  - Real market data only"
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Initialize exchanges
        await self.initialize_exchanges()

        # Validate that we have real market data
        await self._validate_real_market_data()

        # Start data collection tasks
        await self.start_data_collection()

        # Subscribe to control messages
        await self.subscribe_to_topic("market_data_control", self.handle_control_message)

        logger.info("=" * 80)
        logger.info("MARKET DATA SERVICE INITIALIZED SUCCESSFULLY WITH REAL MARKET DATA")
        logger.info("=" * 80)

    async def _validate_real_market_data(self):
        """Validate that we're using real market data from exchanges."""
        logger.info("Validating real market data...")

        if not self.exchanges:
            error_msg = "CRITICAL ERROR: No exchanges initialized. Cannot operate without real market data."
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Track validation success
        validation_success = False
        validation_errors = []

        # Check each exchange
        for exchange_name, exchange in self.exchanges.items():
            try:
                # Verify exchange connection
                logger.info(f"Validating connection to {exchange_name}...")

                # Markets should already be loaded during initialization
                if not exchange.markets or len(exchange.markets) == 0:
                    logger.warning(f"No markets available from {exchange_name}, attempting to load markets...")
                    await exchange.load_markets()

                if not exchange.markets or len(exchange.markets) == 0:
                    error_msg = f"No markets available from {exchange_name}."
                    logger.error(error_msg)
                    validation_errors.append(error_msg)
                    continue

                # Verify we can fetch real ticker data
                logger.info(f"Validating real ticker data from {exchange_name}...")
                symbols = self.trading_pairs.get(exchange_name, [])
                if not symbols:
                    error_msg = f"No trading pairs configured for {exchange_name}."
                    logger.error(error_msg)
                    validation_errors.append(error_msg)
                    continue

                # Test fetch ticker for first symbol
                test_symbol = symbols[0]
                logger.info(f"Testing ticker data fetch for {exchange_name}:{test_symbol}...")

                # Try to fetch ticker with retry
                max_retries = 3
                retry_delay = 2  # seconds
                ticker = None

                for retry in range(max_retries):
                    try:
                        ticker = await exchange.fetch_ticker(test_symbol)
                        break
                    except Exception as e:
                        if retry < max_retries - 1:
                            logger.warning(f"Retry {retry+1}/{max_retries} fetching ticker for {exchange_name}:{test_symbol}: {e}")
                            await asyncio.sleep(retry_delay)
                        else:
                            raise

                # Validate ticker data
                if not ticker or 'last' not in ticker or not ticker['last']:
                    error_msg = f"Invalid ticker data from {exchange_name} for {test_symbol}."
                    logger.error(error_msg)
                    validation_errors.append(error_msg)
                    continue

                logger.info(f"Successfully validated real market data from {exchange_name}")
                logger.info(f"Current price of {test_symbol} on {exchange_name}: {ticker['last']}")

                # Mark validation as successful for at least one exchange
                validation_success = True

            except Exception as e:
                error_msg = f"Failed to validate real market data from {exchange_name}: {e}"
                logger.error(error_msg)
                validation_errors.append(error_msg)

        # If no exchanges were successfully validated, raise an error
        if not validation_success:
            error_msg = "CRITICAL ERROR: Failed to validate real market data from any exchange. Cannot operate without real market data."
            error_msg += "\nErrors: " + "; ".join(validation_errors)
            logger.error(error_msg)
            raise ValueError(error_msg)

        logger.info("Real market data validation completed successfully")

    async def initialize_exchanges(self):
        """Initialize exchange connections."""
        logger.info("Initializing exchange connections...")

        # Ensure event loop is properly configured for Windows
        from src.infrastructure.event_loop_patch import ensure_patched
        ensure_patched()

        config = get_config()
        exchange_names = config.get("trading.exchanges", ["kraken"])

        # Default trading pairs if none are specified in config
        default_pairs = {
            "kraken": ["BTC/USD", "ETH/USD", "XRP/USD", "LTC/USD", "ADA/USD"],
            "binance": ["BTC/USDT", "ETH/USDT", "XRP/USDT", "LTC/USDT", "ADA/USDT"],
            "coinbase": ["BTC/USD", "ETH/USD", "XRP/USD", "LTC/USD", "ADA/USD"]
        }

        # Initialize at least one exchange
        exchange_initialized = False

        for exchange_name in exchange_names:
            try:
                logger.info(f"Initializing exchange: {exchange_name}")

                # Initialize exchange with proper configuration
                if exchange_name.lower() == "kraken":
                    exchange = ccxt.kraken({
                        'enableRateLimit': True,
                        'timeout': 30000,  # 30 seconds timeout
                        'options': {
                            'fetchOrderBookLimit': 100,
                            'adjustForTimeDifference': True
                        }
                    })
                else:
                    # For future expansion to other exchanges
                    exchange = getattr(ccxt, exchange_name.lower())({
                        'enableRateLimit': True,
                        'timeout': 30000  # 30 seconds timeout
                    })

                # Set user agent to avoid being blocked
                exchange.userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

                logger.info(f"Loading markets for {exchange_name}...")

                # Load markets with retry
                max_retries = 3
                retry_delay = 2  # seconds

                for retry in range(max_retries):
                    try:
                        await exchange.load_markets()
                        break
                    except Exception as e:
                        if retry < max_retries - 1:
                            logger.warning(f"Retry {retry+1}/{max_retries} loading markets for {exchange_name}: {e}")
                            await asyncio.sleep(retry_delay)
                        else:
                            raise

                # Store exchange instance
                self.exchanges[exchange_name] = exchange

                # Store trading pairs
                trading_pairs_config = config.get(f"trading.trading_pairs.{exchange_name}", [])

                if trading_pairs_config:
                    # Use configured trading pairs
                    self.trading_pairs[exchange_name] = trading_pairs_config
                elif exchange_name.lower() in default_pairs:
                    # Use default trading pairs for this exchange
                    self.trading_pairs[exchange_name] = [
                        pair for pair in default_pairs[exchange_name.lower()]
                        if pair in exchange.markets
                    ]
                else:
                    # Use a limited subset of available pairs (top 5 by volume if available)
                    all_pairs = list(exchange.markets.keys())
                    self.trading_pairs[exchange_name] = all_pairs[:5] if len(all_pairs) > 5 else all_pairs

                logger.info(f"Initialized exchange: {exchange_name} with {len(self.trading_pairs[exchange_name])} trading pairs")
                logger.info(f"Trading pairs: {self.trading_pairs[exchange_name]}")

                exchange_initialized = True

            except Exception as e:
                logger.error(f"Error initializing exchange {exchange_name}: {e}")

        # Ensure at least one exchange is initialized
        if not exchange_initialized:
            error_msg = "Failed to initialize any exchanges. The system requires at least one working exchange connection."
            logger.error(error_msg)
            raise ValueError(error_msg)

    async def start_data_collection(self):
        """Start data collection tasks for all exchanges and trading pairs."""
        for exchange_name, exchange in self.exchanges.items():
            for symbol in self.trading_pairs[exchange_name]:
                # Start ticker collection task
                ticker_task = asyncio.create_task(
                    self.collect_ticker_data(exchange_name, exchange, symbol)
                )
                self.data_collection_tasks.append(ticker_task)

                # Start order book collection task
                order_book_task = asyncio.create_task(
                    self.collect_order_book_data(exchange_name, exchange, symbol)
                )
                self.data_collection_tasks.append(order_book_task)

                logger.info(f"Started data collection for {exchange_name}:{symbol}")

        logger.info(f"Started {len(self.data_collection_tasks)} data collection tasks")

    async def collect_ticker_data(self, exchange_name: str, exchange: ccxt.Exchange, symbol: str):
        """
        Collect ticker data for a trading pair.

        Args:
            exchange_name: Name of the exchange
            exchange: Exchange instance
            symbol: Trading pair symbol
        """
        key = f"{exchange_name}:{symbol}"

        while self.running:
            try:
                # Fetch ticker data
                ticker = await exchange.fetch_ticker(symbol)

                # Store ticker data
                if key not in self.market_data:
                    self.market_data[key] = {}

                self.market_data[key]["ticker"] = ticker
                self.last_update[key] = time.time()

                # Publish ticker data to message bus
                await self.publish_message(
                    topic="market_data.ticker",
                    message={
                        "exchange": exchange_name,
                        "symbol": symbol,
                        "ticker": ticker
                    },
                    key=key
                )

                # Update metrics
                self.update_count += 1

                # Sleep for update interval
                await asyncio.sleep(self.update_interval_ms / 1000)

            except Exception as e:
                logger.error(f"Error collecting ticker data for {key}: {e}")
                await asyncio.sleep(1)  # Longer sleep on error

    async def collect_order_book_data(self, exchange_name: str, exchange: ccxt.Exchange, symbol: str):
        """
        Collect order book data for a trading pair.

        Args:
            exchange_name: Name of the exchange
            exchange: Exchange instance
            symbol: Trading pair symbol
        """
        key = f"{exchange_name}:{symbol}"

        while self.running:
            try:
                # Fetch order book data
                order_book = await exchange.fetch_order_book(symbol)

                # Store order book data
                self.order_books[key] = order_book

                # Publish order book data to message bus
                await self.publish_message(
                    topic="market_data.orderbook",
                    message={
                        "exchange": exchange_name,
                        "symbol": symbol,
                        "orderbook": order_book
                    },
                    key=key
                )

                # Update metrics
                self.update_count += 1

                # Sleep for update interval
                await asyncio.sleep(self.update_interval_ms / 1000)

            except Exception as e:
                logger.error(f"Error collecting order book data for {key}: {e}")
                await asyncio.sleep(1)  # Longer sleep on error

    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the market data service.

        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return

            action = message["action"]

            if action == "add_pair":
                # Add a new trading pair
                exchange_name = message.get("exchange")
                symbol = message.get("symbol")

                if not exchange_name or not symbol:
                    logger.warning(f"Invalid add_pair message: {message}")
                    return

                if exchange_name not in self.exchanges:
                    logger.warning(f"Exchange not found: {exchange_name}")
                    return

                if exchange_name not in self.trading_pairs:
                    self.trading_pairs[exchange_name] = []

                if symbol not in self.trading_pairs[exchange_name]:
                    self.trading_pairs[exchange_name].append(symbol)

                    # Start data collection for new pair
                    exchange = self.exchanges[exchange_name]

                    ticker_task = asyncio.create_task(
                        self.collect_ticker_data(exchange_name, exchange, symbol)
                    )
                    self.data_collection_tasks.append(ticker_task)

                    order_book_task = asyncio.create_task(
                        self.collect_order_book_data(exchange_name, exchange, symbol)
                    )
                    self.data_collection_tasks.append(order_book_task)

                    logger.info(f"Added trading pair: {exchange_name}:{symbol}")

            elif action == "remove_pair":
                # Remove a trading pair
                exchange_name = message.get("exchange")
                symbol = message.get("symbol")

                if not exchange_name or not symbol:
                    logger.warning(f"Invalid remove_pair message: {message}")
                    return

                if exchange_name in self.trading_pairs and symbol in self.trading_pairs[exchange_name]:
                    self.trading_pairs[exchange_name].remove(symbol)

                    # Remove market data
                    key = f"{exchange_name}:{symbol}"
                    if key in self.market_data:
                        del self.market_data[key]
                    if key in self.order_books:
                        del self.order_books[key]
                    if key in self.last_update:
                        del self.last_update[key]

                    logger.info(f"Removed trading pair: {exchange_name}:{symbol}")

            elif action == "update_interval":
                # Update data collection interval
                interval_ms = message.get("interval_ms")

                if not interval_ms or not isinstance(interval_ms, int):
                    logger.warning(f"Invalid update_interval message: {message}")
                    return

                self.update_interval_ms = interval_ms
                logger.info(f"Updated data collection interval to {interval_ms} ms")

            else:
                logger.warning(f"Unknown control action: {action}")

        except Exception as e:
            logger.error(f"Error handling control message: {e}")

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up market data service...")

        # Cancel data collection tasks
        for task in self.data_collection_tasks:
            task.cancel()

        # Close exchange connections
        for exchange_name, exchange in self.exchanges.items():
            try:
                await exchange.close()
                logger.info(f"Closed exchange connection: {exchange_name}")
            except Exception as e:
                logger.error(f"Error closing exchange connection {exchange_name}: {e}")

    def get_metrics(self) -> Dict:
        """
        Get service metrics.

        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()

        # Add market data specific metrics
        metrics.update({
            "exchanges": len(self.exchanges),
            "trading_pairs": sum(len(pairs) for pairs in self.trading_pairs.values()),
            "update_count": self.update_count,
            "update_interval_ms": self.update_interval_ms
        })

        return metrics


async def main():
    """Run the market data service."""
    service = MarketDataService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
