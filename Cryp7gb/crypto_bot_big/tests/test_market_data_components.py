"""
Test script for market data components.

This script tests the market data service components.
"""

import asyncio
import json
import logging
import time
from typing import Dict

from services.market_data.exchange_client import ExchangeClient
from services.market_data.market_data_store import MarketDataStore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_exchange_client():
    """Test the exchange client."""
    logger.info("Testing exchange client...")
    
    # Create exchange client
    client = ExchangeClient(
        exchange_id="kraken",
        simulation_mode=True
    )
    
    # Initialize client
    await client.initialize()
    
    # Test ticker
    symbol = "BTC/USD"
    ticker = await client.fetch_ticker(symbol)
    logger.info(f"Ticker for {symbol}: {json.dumps(ticker, indent=2)}")
    
    # Test order book
    orderbook = await client.fetch_order_book(symbol)
    logger.info(f"Order book for {symbol}: {json.dumps(orderbook, indent=2)}")
    
    # Test OHLCV
    ohlcv = await client.fetch_ohlcv(symbol, timeframe="1h", limit=5)
    logger.info(f"OHLCV for {symbol} (1h): {json.dumps(ohlcv, indent=2)}")
    
    # Test trades
    trades = await client.fetch_trades(symbol, limit=5)
    logger.info(f"Trades for {symbol}: {json.dumps(trades, indent=2)}")
    
    # Clean up
    await client.cleanup()
    
    logger.info("Exchange client test completed")

async def test_market_data_store():
    """Test the market data store."""
    logger.info("Testing market data store...")
    
    # Create market data store
    store = MarketDataStore()
    
    # Initialize store
    await store.initialize()
    
    # Create exchange client
    client = ExchangeClient(
        exchange_id="kraken",
        simulation_mode=True
    )
    
    # Initialize client
    await client.initialize()
    
    # Test storing and retrieving ticker
    symbol = "BTC/USD"
    exchange = "kraken"
    
    ticker = await client.fetch_ticker(symbol)
    await store.store_ticker(exchange, symbol, ticker)
    
    retrieved_ticker = await store.get_ticker(exchange, symbol)
    logger.info(f"Retrieved ticker for {exchange}:{symbol}: {json.dumps(retrieved_ticker, indent=2)}")
    
    # Test storing and retrieving order book
    orderbook = await client.fetch_order_book(symbol)
    await store.store_orderbook(exchange, symbol, orderbook)
    
    retrieved_orderbook = await store.get_orderbook(exchange, symbol)
    logger.info(f"Retrieved order book for {exchange}:{symbol}: {json.dumps(retrieved_orderbook, indent=2)}")
    
    # Test storing and retrieving OHLCV
    timeframe = "1h"
    ohlcv = await client.fetch_ohlcv(symbol, timeframe=timeframe, limit=10)
    await store.store_ohlcv(exchange, symbol, timeframe, ohlcv)
    
    retrieved_ohlcv = await store.get_ohlcv(exchange, symbol, timeframe, limit=5)
    logger.info(f"Retrieved OHLCV for {exchange}:{symbol}:{timeframe}: {json.dumps(retrieved_ohlcv, indent=2)}")
    
    # Test storing and retrieving trades
    trades = await client.fetch_trades(symbol, limit=10)
    await store.store_trades(exchange, symbol, trades)
    
    retrieved_trades = await store.get_trades(exchange, symbol, limit=5)
    logger.info(f"Retrieved trades for {exchange}:{symbol}: {json.dumps(retrieved_trades, indent=2)}")
    
    # Clean up
    await client.cleanup()
    await store.cleanup()
    
    logger.info("Market data store test completed")

async def test_simulated_data_generation():
    """Test simulated data generation."""
    logger.info("Testing simulated data generation...")
    
    # Create exchange client
    client = ExchangeClient(
        exchange_id="kraken",
        simulation_mode=True
    )
    
    # Initialize client
    await client.initialize()
    
    # Test multiple symbols
    symbols = ["BTC/USD", "ETH/USD", "XRP/USD"]
    
    for symbol in symbols:
        # Get initial ticker
        ticker1 = await client.fetch_ticker(symbol)
        logger.info(f"Initial ticker for {symbol}: {ticker1['last']}")
        
        # Wait a bit
        await asyncio.sleep(1)
        
        # Get updated ticker
        ticker2 = await client.fetch_ticker(symbol)
        logger.info(f"Updated ticker for {symbol}: {ticker2['last']}")
        
        # Calculate price change
        price_change = (ticker2['last'] - ticker1['last']) / ticker1['last'] * 100
        logger.info(f"Price change for {symbol}: {price_change:.4f}%")
    
    # Test OHLCV for different timeframes
    symbol = "BTC/USD"
    timeframes = ["1m", "5m", "15m", "1h", "4h", "1d"]
    
    for timeframe in timeframes:
        ohlcv = await client.fetch_ohlcv(symbol, timeframe=timeframe, limit=5)
        logger.info(f"OHLCV for {symbol} ({timeframe}): {json.dumps(ohlcv, indent=2)}")
    
    # Clean up
    await client.cleanup()
    
    logger.info("Simulated data generation test completed")

async def main():
    """Run all tests."""
    await test_exchange_client()
    await test_market_data_store()
    await test_simulated_data_generation()

if __name__ == "__main__":
    asyncio.run(main())
