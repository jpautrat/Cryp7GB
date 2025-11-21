"""
Moving Average Crossover Strategy for Institutional Crypto Trading System

This module implements a moving average crossover strategy.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union

import numpy as np
import pandas as pd

from src.services.strategy.strategies.base_strategy import BaseStrategy

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MovingAverageCrossoverStrategy(BaseStrategy):
    """
    Moving average crossover strategy.
    Generates signals when fast MA crosses slow MA.
    """
    
    def __init__(
        self,
        strategy_id: str,
        parameters: Dict,
        symbols: List[str]
    ):
        """
        Initialize the strategy.
        
        Args:
            strategy_id: Strategy ID
            parameters: Strategy parameters
            symbols: Trading pair symbols
        """
        super().__init__(strategy_id, parameters, symbols)
        
        # Extract parameters
        self.fast_period = parameters.get("fast_period", 5)
        self.slow_period = parameters.get("slow_period", 20)
        self.signal_threshold = parameters.get("signal_threshold", 0.0)
        
        # Strategy state
        self.price_history = {}
        self.last_signal = {}
    
    async def initialize(self):
        """Initialize the strategy."""
        await super().initialize()
        
        # Initialize price history
        for symbol in self.symbols:
            self.price_history[symbol] = []
            self.last_signal[symbol] = None
        
        logger.info(f"Initialized moving average crossover strategy: {self.strategy_id}")
        logger.info(f"Parameters: fast_period={self.fast_period}, slow_period={self.slow_period}, signal_threshold={self.signal_threshold}")
    
    async def execute(self, market_data: Dict) -> List[Dict]:
        """
        Execute the strategy and generate signals.
        
        Args:
            market_data: Market data for strategy symbols
            
        Returns:
            List[Dict]: List of trading signals
        """
        signals = []
        
        for symbol in self.symbols:
            # Check if market data is available
            if symbol not in market_data:
                continue
            
            # Get ticker data
            ticker = market_data[symbol]["ticker"]
            
            # Update price history
            self.price_history[symbol].append({
                "timestamp": time.time(),
                "price": ticker["last"]
            })
            
            # Limit price history
            max_period = max(self.fast_period, self.slow_period) * 3
            if len(self.price_history[symbol]) > max_period:
                self.price_history[symbol] = self.price_history[symbol][-max_period:]
            
            # Check if we have enough data
            if len(self.price_history[symbol]) < self.slow_period:
                continue
            
            # Calculate moving averages
            prices = [p["price"] for p in self.price_history[symbol]]
            fast_ma = np.mean(prices[-self.fast_period:])
            slow_ma = np.mean(prices[-self.slow_period:])
            
            # Calculate signal
            signal_value = fast_ma - slow_ma
            
            # Generate signal if threshold is crossed
            if abs(signal_value) > self.signal_threshold:
                direction = "buy" if signal_value > 0 else "sell"
                
                # Check if signal is different from last signal
                if self.last_signal[symbol] != direction:
                    # Calculate confidence based on signal strength
                    confidence = min(1.0, abs(signal_value) / slow_ma)
                    
                    # Create signal
                    signal = self._create_signal(
                        symbol=symbol,
                        direction=direction,
                        confidence=confidence,
                        metadata={
                            "fast_ma": fast_ma,
                            "slow_ma": slow_ma,
                            "signal_value": signal_value
                        }
                    )
                    
                    signals.append(signal)
                    
                    # Update last signal
                    self.last_signal[symbol] = direction
                    
                    logger.debug(f"Generated signal for {symbol}: {direction} (confidence: {confidence:.2f})")
        
        return signals
    
    async def cleanup(self):
        """Clean up resources."""
        await super().cleanup()
        
        # Clear price history
        self.price_history = {}
