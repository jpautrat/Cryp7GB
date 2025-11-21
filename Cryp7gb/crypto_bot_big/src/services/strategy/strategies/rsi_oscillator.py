"""
RSI Oscillator Strategy for Institutional Crypto Trading System

This module implements a Relative Strength Index (RSI) oscillator strategy.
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

class RSIOscillatorStrategy(BaseStrategy):
    """
    RSI oscillator strategy.
    Generates signals when RSI crosses overbought/oversold thresholds.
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
        self.period = parameters.get("period", 14)
        self.overbought = parameters.get("overbought", 70)
        self.oversold = parameters.get("oversold", 30)
        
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
        
        logger.info(f"Initialized RSI oscillator strategy: {self.strategy_id}")
        logger.info(f"Parameters: period={self.period}, overbought={self.overbought}, oversold={self.oversold}")
    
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
            max_period = self.period * 3
            if len(self.price_history[symbol]) > max_period:
                self.price_history[symbol] = self.price_history[symbol][-max_period:]
            
            # Check if we have enough data
            if len(self.price_history[symbol]) < self.period + 1:
                continue
            
            # Calculate RSI
            prices = [p["price"] for p in self.price_history[symbol]]
            rsi = self._calculate_rsi(prices)
            
            # Generate signal based on RSI
            if rsi <= self.oversold:
                direction = "buy"
                
                # Check if signal is different from last signal
                if self.last_signal[symbol] != direction:
                    # Calculate confidence based on RSI value
                    confidence = min(1.0, (self.oversold - rsi) / self.oversold)
                    
                    # Create signal
                    signal = self._create_signal(
                        symbol=symbol,
                        direction=direction,
                        confidence=confidence,
                        metadata={
                            "rsi": rsi,
                            "threshold": self.oversold
                        }
                    )
                    
                    signals.append(signal)
                    
                    # Update last signal
                    self.last_signal[symbol] = direction
                    
                    logger.debug(f"Generated signal for {symbol}: {direction} (confidence: {confidence:.2f})")
            
            elif rsi >= self.overbought:
                direction = "sell"
                
                # Check if signal is different from last signal
                if self.last_signal[symbol] != direction:
                    # Calculate confidence based on RSI value
                    confidence = min(1.0, (rsi - self.overbought) / (100 - self.overbought))
                    
                    # Create signal
                    signal = self._create_signal(
                        symbol=symbol,
                        direction=direction,
                        confidence=confidence,
                        metadata={
                            "rsi": rsi,
                            "threshold": self.overbought
                        }
                    )
                    
                    signals.append(signal)
                    
                    # Update last signal
                    self.last_signal[symbol] = direction
                    
                    logger.debug(f"Generated signal for {symbol}: {direction} (confidence: {confidence:.2f})")
        
        return signals
    
    def _calculate_rsi(self, prices: List[float]) -> float:
        """
        Calculate Relative Strength Index.
        
        Args:
            prices: List of prices
            
        Returns:
            float: RSI value
        """
        # Calculate price changes
        deltas = np.diff(prices)
        
        # Calculate gains and losses
        gains = np.clip(deltas, 0, None)
        losses = -np.clip(deltas, None, 0)
        
        # Calculate average gains and losses
        avg_gain = np.mean(gains[-self.period:])
        avg_loss = np.mean(losses[-self.period:])
        
        # Calculate RS and RSI
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    async def cleanup(self):
        """Clean up resources."""
        await super().cleanup()
        
        # Clear price history
        self.price_history = {}
