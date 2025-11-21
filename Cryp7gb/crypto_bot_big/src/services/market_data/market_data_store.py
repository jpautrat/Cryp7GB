"""
Market Data Store for Institutional Crypto Trading System

This module implements a store for market data.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aioredis
from influxdb_client.client.influxdb_client_async import InfluxDBClientAsync

from src.infrastructure.config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarketDataStore:
    """
    Store for market data.
    Handles storage and retrieval of market data.
    """
    
    def __init__(self):
        """Initialize the market data store."""
        # Redis client
        self.redis = None
        
        # InfluxDB client
        self.influxdb = None
        self.influxdb_org = None
        self.influxdb_bucket = None
        self.influxdb_token = None
        
        # Cache settings
        self.cache_enabled = True
        self.cache_ttl = 3600  # 1 hour
        
        # In-memory cache for simulation mode
        self.memory_cache = {
            "ticker": {},
            "orderbook": {},
            "ohlcv": {},
            "trades": {}
        }
    
    async def initialize(self):
        """Initialize the market data store."""
        logger.info("Initializing market data store...")
        
        # Load configuration
        config = get_config()
        
        # Initialize Redis
        redis_url = config.get("databases.cache.url")
        self.cache_ttl = config.get("databases.cache.ttl", 3600)
        
        if redis_url:
            try:
                self.redis = await aioredis.from_url(redis_url)
                logger.info("Connected to Redis")
            except Exception as e:
                logger.error(f"Error connecting to Redis: {e}")
                self.redis = None
        
        # Initialize InfluxDB
        influxdb_url = config.get("databases.time_series.url")
        self.influxdb_org = config.get("databases.time_series.org")
        self.influxdb_bucket = config.get("databases.time_series.bucket")
        self.influxdb_token = config.get("databases.time_series.token")
        
        if influxdb_url and self.influxdb_org and self.influxdb_bucket and self.influxdb_token:
            try:
                self.influxdb = InfluxDBClientAsync(
                    url=influxdb_url,
                    token=self.influxdb_token,
                    org=self.influxdb_org
                )
                logger.info("Connected to InfluxDB")
            except Exception as e:
                logger.error(f"Error connecting to InfluxDB: {e}")
                self.influxdb = None
        
        logger.info("Market data store initialized successfully")
    
    async def store_ticker(self, exchange: str, symbol: str, ticker: Dict):
        """
        Store ticker data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            ticker: Ticker data
        """
        # Store in Redis
        if self.redis:
            key = f"ticker:{exchange}:{symbol}"
            await self.redis.set(key, json.dumps(ticker), ex=self.cache_ttl)
        
        # Store in InfluxDB
        if self.influxdb:
            try:
                async with self.influxdb.write_api() as write_api:
                    point = {
                        "measurement": "ticker",
                        "tags": {
                            "exchange": exchange,
                            "symbol": symbol
                        },
                        "fields": {
                            "last": float(ticker["last"]),
                            "bid": float(ticker["bid"]),
                            "ask": float(ticker["ask"]),
                            "high": float(ticker["high"]) if "high" in ticker else None,
                            "low": float(ticker["low"]) if "low" in ticker else None,
                            "volume": float(ticker["volume"]) if "volume" in ticker else None
                        },
                        "time": int(ticker["timestamp"]) if "timestamp" in ticker else int(time.time() * 1000)
                    }
                    
                    await write_api.write(bucket=self.influxdb_bucket, record=point)
            except Exception as e:
                logger.error(f"Error storing ticker in InfluxDB: {e}")
        
        # Store in memory cache
        key = f"{exchange}:{symbol}"
        self.memory_cache["ticker"][key] = ticker
    
    async def store_orderbook(self, exchange: str, symbol: str, orderbook: Dict):
        """
        Store order book data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            orderbook: Order book data
        """
        # Store in Redis
        if self.redis:
            key = f"orderbook:{exchange}:{symbol}"
            await self.redis.set(key, json.dumps(orderbook), ex=self.cache_ttl)
        
        # Store in memory cache
        key = f"{exchange}:{symbol}"
        self.memory_cache["orderbook"][key] = orderbook
    
    async def store_ohlcv(self, exchange: str, symbol: str, timeframe: str, ohlcv: List):
        """
        Store OHLCV data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            timeframe: Timeframe
            ohlcv: OHLCV data
        """
        # Store in Redis
        if self.redis:
            key = f"ohlcv:{exchange}:{symbol}:{timeframe}"
            await self.redis.set(key, json.dumps(ohlcv), ex=self.cache_ttl)
        
        # Store in InfluxDB
        if self.influxdb and ohlcv:
            try:
                async with self.influxdb.write_api() as write_api:
                    points = []
                    
                    for candle in ohlcv:
                        point = {
                            "measurement": "ohlcv",
                            "tags": {
                                "exchange": exchange,
                                "symbol": symbol,
                                "timeframe": timeframe
                            },
                            "fields": {
                                "open": float(candle[1]),
                                "high": float(candle[2]),
                                "low": float(candle[3]),
                                "close": float(candle[4]),
                                "volume": float(candle[5])
                            },
                            "time": int(candle[0])
                        }
                        
                        points.append(point)
                    
                    await write_api.write(bucket=self.influxdb_bucket, record=points)
            except Exception as e:
                logger.error(f"Error storing OHLCV in InfluxDB: {e}")
        
        # Store in memory cache
        key = f"{exchange}:{symbol}:{timeframe}"
        self.memory_cache["ohlcv"][key] = ohlcv
    
    async def store_trades(self, exchange: str, symbol: str, trades: List):
        """
        Store trade data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            trades: Trade data
        """
        # Store in Redis
        if self.redis:
            key = f"trades:{exchange}:{symbol}"
            await self.redis.set(key, json.dumps(trades), ex=self.cache_ttl)
        
        # Store in InfluxDB
        if self.influxdb and trades:
            try:
                async with self.influxdb.write_api() as write_api:
                    points = []
                    
                    for trade in trades:
                        point = {
                            "measurement": "trades",
                            "tags": {
                                "exchange": exchange,
                                "symbol": symbol,
                                "side": trade["side"]
                            },
                            "fields": {
                                "price": float(trade["price"]),
                                "amount": float(trade["amount"])
                            },
                            "time": int(trade["timestamp"])
                        }
                        
                        points.append(point)
                    
                    await write_api.write(bucket=self.influxdb_bucket, record=points)
            except Exception as e:
                logger.error(f"Error storing trades in InfluxDB: {e}")
        
        # Store in memory cache
        key = f"{exchange}:{symbol}"
        self.memory_cache["trades"][key] = trades
    
    async def get_ticker(self, exchange: str, symbol: str) -> Optional[Dict]:
        """
        Get ticker data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            
        Returns:
            Dict: Ticker data or None if not found
        """
        # Try Redis
        if self.redis:
            key = f"ticker:{exchange}:{symbol}"
            data = await self.redis.get(key)
            
            if data:
                return json.loads(data)
        
        # Try memory cache
        key = f"{exchange}:{symbol}"
        if key in self.memory_cache["ticker"]:
            return self.memory_cache["ticker"][key]
        
        return None
    
    async def get_orderbook(self, exchange: str, symbol: str) -> Optional[Dict]:
        """
        Get order book data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            
        Returns:
            Dict: Order book data or None if not found
        """
        # Try Redis
        if self.redis:
            key = f"orderbook:{exchange}:{symbol}"
            data = await self.redis.get(key)
            
            if data:
                return json.loads(data)
        
        # Try memory cache
        key = f"{exchange}:{symbol}"
        if key in self.memory_cache["orderbook"]:
            return self.memory_cache["orderbook"][key]
        
        return None
    
    async def get_ohlcv(
        self,
        exchange: str,
        symbol: str,
        timeframe: str,
        limit: int = 100
    ) -> Optional[List]:
        """
        Get OHLCV data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            timeframe: Timeframe
            limit: Number of candles to return
            
        Returns:
            List: OHLCV data or None if not found
        """
        # Try Redis
        if self.redis:
            key = f"ohlcv:{exchange}:{symbol}:{timeframe}"
            data = await self.redis.get(key)
            
            if data:
                ohlcv = json.loads(data)
                return ohlcv[-limit:] if len(ohlcv) > limit else ohlcv
        
        # Try memory cache
        key = f"{exchange}:{symbol}:{timeframe}"
        if key in self.memory_cache["ohlcv"]:
            ohlcv = self.memory_cache["ohlcv"][key]
            return ohlcv[-limit:] if len(ohlcv) > limit else ohlcv
        
        # Try InfluxDB
        if self.influxdb:
            try:
                query = f'''
                from(bucket: "{self.influxdb_bucket}")
                    |> range(start: -30d)
                    |> filter(fn: (r) => r._measurement == "ohlcv")
                    |> filter(fn: (r) => r.exchange == "{exchange}")
                    |> filter(fn: (r) => r.symbol == "{symbol}")
                    |> filter(fn: (r) => r.timeframe == "{timeframe}")
                    |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
                    |> sort(columns: ["_time"], desc: false)
                    |> limit(n: {limit})
                '''
                
                result = []
                
                async with self.influxdb.query_api() as query_api:
                    tables = await query_api.query(query=query, org=self.influxdb_org)
                    
                    for table in tables:
                        for record in table.records:
                            result.append([
                                int(record.get_time().timestamp() * 1000),
                                record.values.get("open", 0),
                                record.values.get("high", 0),
                                record.values.get("low", 0),
                                record.values.get("close", 0),
                                record.values.get("volume", 0)
                            ])
                
                if result:
                    return result
            except Exception as e:
                logger.error(f"Error querying OHLCV from InfluxDB: {e}")
        
        return None
    
    async def get_trades(
        self,
        exchange: str,
        symbol: str,
        limit: int = 100
    ) -> Optional[List]:
        """
        Get trade data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            limit: Number of trades to return
            
        Returns:
            List: Trade data or None if not found
        """
        # Try Redis
        if self.redis:
            key = f"trades:{exchange}:{symbol}"
            data = await self.redis.get(key)
            
            if data:
                trades = json.loads(data)
                return trades[-limit:] if len(trades) > limit else trades
        
        # Try memory cache
        key = f"{exchange}:{symbol}"
        if key in self.memory_cache["trades"]:
            trades = self.memory_cache["trades"][key]
            return trades[-limit:] if len(trades) > limit else trades
        
        return None
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up market data store...")
        
        # Close Redis connection
        if self.redis:
            await self.redis.close()
        
        # Close InfluxDB connection
        if self.influxdb:
            await self.influxdb.close()
            
        logger.info("Market data store cleaned up successfully")
