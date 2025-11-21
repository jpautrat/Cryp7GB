"""
Exchange Client for Institutional Crypto Trading System

This module implements a client for interacting with cryptocurrency exchanges.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import ccxt.async_support as ccxt
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExchangeClient:
    """
    Client for interacting with cryptocurrency exchanges.
    Handles exchange API calls and data normalization.
    """
    
    def __init__(
        self,
        exchange_id: str,
        api_key: str = "",
        api_secret: str = "",
        simulation_mode: bool = True
    ):
        """
        Initialize the exchange client.
        
        Args:
            exchange_id: Exchange ID
            api_key: API key
            api_secret: API secret
            simulation_mode: Whether to run in simulation mode
        """
        self.exchange_id = exchange_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.simulation_mode = simulation_mode
        
        # Exchange instance
        self.exchange = None
        
        # Exchange metadata
        self.markets = {}
        self.symbols = []
        self.timeframes = []
        
        # Simulation data
        self.sim_prices = {}
        self.sim_volatility = {}
        self.sim_last_update = {}
    
    async def initialize(self):
        """Initialize the exchange client."""
        logger.info(f"Initializing exchange client for {self.exchange_id}...")
        
        try:
            # Create exchange instance
            exchange_class = getattr(ccxt, self.exchange_id)
            
            self.exchange = exchange_class({
                'apiKey': self.api_key,
                'secret': self.api_secret,
                'enableRateLimit': True,
                'options': {
                    'adjustForTimeDifference': True
                }
            })
            
            # Load markets
            if not self.simulation_mode:
                self.markets = await self.exchange.load_markets()
                self.symbols = list(self.markets.keys())
                self.timeframes = list(self.exchange.timeframes.keys()) if hasattr(self.exchange, 'timeframes') else []
                
                logger.info(f"Loaded {len(self.symbols)} symbols for {self.exchange_id}")
            else:
                # In simulation mode, we don't need to load markets
                self.symbols = []
                self.timeframes = ['1m', '5m', '15m', '1h', '4h', '1d']
                
                logger.info(f"Running in simulation mode for {self.exchange_id}")
            
        except Exception as e:
            logger.error(f"Error initializing exchange client for {self.exchange_id}: {e}")
            raise
    
    async def fetch_ticker(self, symbol: str) -> Optional[Dict]:
        """
        Fetch ticker data for a symbol.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Dict: Ticker data or None if not available
        """
        try:
            if not self.simulation_mode:
                # Fetch ticker from exchange
                ticker = await self.exchange.fetch_ticker(symbol)
                
                # Normalize ticker
                normalized_ticker = {
                    'symbol': ticker['symbol'],
                    'last': ticker['last'],
                    'bid': ticker['bid'],
                    'ask': ticker['ask'],
                    'high': ticker['high'],
                    'low': ticker['low'],
                    'volume': ticker['volume'],
                    'timestamp': ticker['timestamp']
                }
                
                return normalized_ticker
            else:
                # Generate simulated ticker
                return await self._generate_simulated_ticker(symbol)
                
        except Exception as e:
            logger.error(f"Error fetching ticker for {symbol} on {self.exchange_id}: {e}")
            return None
    
    async def fetch_order_book(self, symbol: str, limit: int = 20) -> Optional[Dict]:
        """
        Fetch order book for a symbol.
        
        Args:
            symbol: Trading pair symbol
            limit: Order book depth
            
        Returns:
            Dict: Order book data or None if not available
        """
        try:
            if not self.simulation_mode:
                # Fetch order book from exchange
                orderbook = await self.exchange.fetch_order_book(symbol, limit)
                
                # Normalize order book
                normalized_orderbook = {
                    'symbol': symbol,
                    'bids': orderbook['bids'],
                    'asks': orderbook['asks'],
                    'timestamp': orderbook['timestamp'] if 'timestamp' in orderbook else int(time.time() * 1000)
                }
                
                return normalized_orderbook
            else:
                # Generate simulated order book
                return await self._generate_simulated_orderbook(symbol, limit)
                
        except Exception as e:
            logger.error(f"Error fetching order book for {symbol} on {self.exchange_id}: {e}")
            return None
    
    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = '1h',
        limit: int = 100
    ) -> Optional[List]:
        """
        Fetch OHLCV (candle) data for a symbol.
        
        Args:
            symbol: Trading pair symbol
            timeframe: Timeframe
            limit: Number of candles to fetch
            
        Returns:
            List: OHLCV data or None if not available
        """
        try:
            if not self.simulation_mode:
                # Fetch OHLCV from exchange
                ohlcv = await self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
                
                # Normalize OHLCV
                normalized_ohlcv = [
                    [
                        candle[0],  # timestamp
                        candle[1],  # open
                        candle[2],  # high
                        candle[3],  # low
                        candle[4],  # close
                        candle[5]   # volume
                    ]
                    for candle in ohlcv
                ]
                
                return normalized_ohlcv
            else:
                # Generate simulated OHLCV
                return await self._generate_simulated_ohlcv(symbol, timeframe, limit)
                
        except Exception as e:
            logger.error(f"Error fetching OHLCV for {symbol} ({timeframe}) on {self.exchange_id}: {e}")
            return None
    
    async def fetch_trades(self, symbol: str, limit: int = 100) -> Optional[List]:
        """
        Fetch recent trades for a symbol.
        
        Args:
            symbol: Trading pair symbol
            limit: Number of trades to fetch
            
        Returns:
            List: Trade data or None if not available
        """
        try:
            if not self.simulation_mode:
                # Fetch trades from exchange
                trades = await self.exchange.fetch_trades(symbol, limit=limit)
                
                # Normalize trades
                normalized_trades = [
                    {
                        'id': trade['id'],
                        'timestamp': trade['timestamp'],
                        'price': trade['price'],
                        'amount': trade['amount'],
                        'side': trade['side']
                    }
                    for trade in trades
                ]
                
                return normalized_trades
            else:
                # Generate simulated trades
                return await self._generate_simulated_trades(symbol, limit)
                
        except Exception as e:
            logger.error(f"Error fetching trades for {symbol} on {self.exchange_id}: {e}")
            return None
    
    async def _generate_simulated_ticker(self, symbol: str) -> Dict:
        """
        Generate simulated ticker data.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Dict: Simulated ticker data
        """
        # Initialize price if not exists
        if symbol not in self.sim_prices:
            if symbol == "BTC/USD":
                self.sim_prices[symbol] = 50000.0
                self.sim_volatility[symbol] = 0.001  # 0.1% volatility per update
            elif symbol == "ETH/USD":
                self.sim_prices[symbol] = 3000.0
                self.sim_volatility[symbol] = 0.0015  # 0.15% volatility per update
            else:
                self.sim_prices[symbol] = 1.0
                self.sim_volatility[symbol] = 0.002  # 0.2% volatility per update
            
            self.sim_last_update[symbol] = time.time()
        
        # Calculate time since last update
        current_time = time.time()
        time_diff = current_time - self.sim_last_update[symbol]
        
        # Update price based on random walk
        price_change = np.random.normal(0, self.sim_volatility[symbol] * np.sqrt(time_diff))
        self.sim_prices[symbol] *= (1 + price_change)
        
        # Update last update time
        self.sim_last_update[symbol] = current_time
        
        # Create ticker
        last_price = self.sim_prices[symbol]
        
        return {
            'symbol': symbol,
            'last': last_price,
            'bid': last_price * 0.999,
            'ask': last_price * 1.001,
            'high': last_price * 1.01,
            'low': last_price * 0.99,
            'volume': np.random.uniform(100, 1000) * last_price,
            'timestamp': int(current_time * 1000)
        }
    
    async def _generate_simulated_orderbook(self, symbol: str, limit: int = 20) -> Dict:
        """
        Generate simulated order book data.
        
        Args:
            symbol: Trading pair symbol
            limit: Order book depth
            
        Returns:
            Dict: Simulated order book data
        """
        # Get current price
        ticker = await self._generate_simulated_ticker(symbol)
        last_price = ticker['last']
        
        # Generate bids and asks
        bids = []
        asks = []
        
        # Generate bids (buy orders)
        for i in range(limit):
            price = last_price * (1 - 0.0001 * (i + 1))
            amount = np.random.uniform(0.1, 1.0) * 10
            bids.append([price, amount])
        
        # Generate asks (sell orders)
        for i in range(limit):
            price = last_price * (1 + 0.0001 * (i + 1))
            amount = np.random.uniform(0.1, 1.0) * 10
            asks.append([price, amount])
        
        return {
            'symbol': symbol,
            'bids': bids,
            'asks': asks,
            'timestamp': int(time.time() * 1000)
        }
    
    async def _generate_simulated_ohlcv(
        self,
        symbol: str,
        timeframe: str = '1h',
        limit: int = 100
    ) -> List:
        """
        Generate simulated OHLCV data.
        
        Args:
            symbol: Trading pair symbol
            timeframe: Timeframe
            limit: Number of candles
            
        Returns:
            List: Simulated OHLCV data
        """
        # Get current price
        ticker = await self._generate_simulated_ticker(symbol)
        last_price = ticker['last']
        
        # Calculate timeframe in seconds
        if timeframe == '1m':
            seconds = 60
        elif timeframe == '5m':
            seconds = 300
        elif timeframe == '15m':
            seconds = 900
        elif timeframe == '1h':
            seconds = 3600
        elif timeframe == '4h':
            seconds = 14400
        elif timeframe == '1d':
            seconds = 86400
        else:
            seconds = 3600  # Default to 1h
        
        # Generate OHLCV data
        ohlcv = []
        
        # Start from current time and go backwards
        current_time = int(time.time() / seconds) * seconds * 1000  # Round to timeframe
        
        # Set initial price
        price = last_price
        
        for i in range(limit):
            # Calculate timestamp
            timestamp = current_time - (i * seconds * 1000)
            
            # Generate random price movement
            price_change = np.random.normal(0, self.sim_volatility.get(symbol, 0.001) * np.sqrt(seconds / 3600))
            
            # Calculate OHLCV values
            close = price
            price = close / (1 + price_change)  # Going backwards in time
            high = max(price, close) * (1 + np.random.uniform(0, 0.005))
            low = min(price, close) * (1 - np.random.uniform(0, 0.005))
            volume = np.random.uniform(100, 1000) * price
            
            # Add candle
            ohlcv.append([
                timestamp,
                price,
                high,
                low,
                close,
                volume
            ])
        
        # Reverse to get chronological order
        ohlcv.reverse()
        
        return ohlcv
    
    async def _generate_simulated_trades(self, symbol: str, limit: int = 100) -> List:
        """
        Generate simulated trade data.
        
        Args:
            symbol: Trading pair symbol
            limit: Number of trades
            
        Returns:
            List: Simulated trade data
        """
        # Get current price
        ticker = await self._generate_simulated_ticker(symbol)
        last_price = ticker['last']
        
        # Generate trades
        trades = []
        
        # Start from current time and go backwards
        current_time = int(time.time() * 1000)
        
        for i in range(limit):
            # Calculate timestamp
            timestamp = current_time - (i * 1000)  # 1 second between trades
            
            # Generate random price
            price = last_price * (1 + np.random.normal(0, 0.0005))
            
            # Generate random amount
            amount = np.random.uniform(0.01, 1.0)
            
            # Generate random side
            side = 'buy' if np.random.random() < 0.5 else 'sell'
            
            # Add trade
            trades.append({
                'id': str(uuid.uuid4()),
                'timestamp': timestamp,
                'price': price,
                'amount': amount,
                'side': side
            })
        
        return trades
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info(f"Cleaning up exchange client for {self.exchange_id}...")
        
        if self.exchange:
            await self.exchange.close()
            
        logger.info(f"Exchange client for {self.exchange_id} cleaned up successfully")
