"""
Strategy Evaluator for Institutional Crypto Trading System

This module implements functionality for evaluating trading strategies
and generating trading signals.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import numpy as np
import pandas as pd

from src.services.strategy.strategy_registry import StrategyRegistry
from src.services.strategy.strategies import (
    MovingAverageCrossoverStrategy,
    RSIOscillatorStrategy,
    LSTMPredictorStrategy
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StrategyEvaluator:
    """
    Evaluator for trading strategies.
    Handles strategy execution, signal generation, and performance tracking.
    """
    
    def __init__(
        self,
        strategy_registry: StrategyRegistry
    ):
        """
        Initialize the strategy evaluator.
        
        Args:
            strategy_registry: Strategy registry instance
        """
        self.strategy_registry = strategy_registry
        
        # Market data
        self.market_data = {}
        
        # Strategy instances
        self.strategies = {}
        
        # Signal history
        self.signals = {}
        self.max_signals = 1000
        
        # Performance metrics
        self.performance = {}
    
    async def initialize(self):
        """Initialize the strategy evaluator."""
        logger.info("Initializing strategy evaluator...")
        
        # Initialize market data
        self.market_data = {}
        
        # Initialize strategies
        self.strategies = {}
        
        # Initialize signal history
        self.signals = {}
        
        # Initialize performance metrics
        self.performance = {}
        
        logger.info("Strategy evaluator initialized successfully")
    
    async def create_strategy(self, strategy_id: str) -> Optional[object]:
        """
        Create a strategy instance.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            object: Strategy instance or None if not found
        """
        # Get strategy info
        strategy_info = await self.strategy_registry.get_strategy(strategy_id)
        if not strategy_info:
            logger.warning(f"Strategy not found: {strategy_id}")
            return None
        
        # Get strategy config
        config = strategy_info["config"]
        strategy_type = config.get("type")
        
        # Create strategy instance based on type
        if strategy_type == "moving_average_crossover":
            strategy = MovingAverageCrossoverStrategy(
                strategy_id=strategy_id,
                parameters=config.get("parameters", {}),
                symbols=config.get("symbols", [])
            )
        elif strategy_type == "rsi_oscillator":
            strategy = RSIOscillatorStrategy(
                strategy_id=strategy_id,
                parameters=config.get("parameters", {}),
                symbols=config.get("symbols", [])
            )
        elif strategy_type == "lstm_predictor":
            strategy = LSTMPredictorStrategy(
                strategy_id=strategy_id,
                parameters=config.get("parameters", {}),
                symbols=config.get("symbols", [])
            )
        else:
            logger.warning(f"Unsupported strategy type: {strategy_type}")
            return None
        
        # Initialize strategy
        await strategy.initialize()
        
        # Store strategy
        self.strategies[strategy_id] = strategy
        
        # Initialize signal history
        self.signals[strategy_id] = []
        
        # Initialize performance metrics
        self.performance[strategy_id] = {
            "signals_generated": 0,
            "signals_executed": 0,
            "win_rate": 0.0,
            "profit_factor": 0.0,
            "average_profit": 0.0,
            "average_loss": 0.0,
            "max_drawdown": 0.0
        }
        
        logger.info(f"Created strategy: {strategy_id} ({strategy_info['name']})")
        
        return strategy
    
    async def update_market_data(
        self,
        exchange: str,
        symbol: str,
        ticker: Dict
    ):
        """
        Update market data.
        
        Args:
            exchange: Exchange name
            symbol: Trading pair symbol
            ticker: Ticker data
        """
        key = f"{exchange}:{symbol}"
        
        # Store market data
        self.market_data[key] = {
            "exchange": exchange,
            "symbol": symbol,
            "ticker": ticker,
            "timestamp": time.time()
        }
    
    async def execute_strategy(self, strategy_id: str) -> List[Dict]:
        """
        Execute a strategy and generate signals.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            List[Dict]: List of trading signals
        """
        # Check if strategy exists
        if strategy_id not in self.strategies:
            logger.warning(f"Strategy not found: {strategy_id}")
            return []
        
        # Get strategy
        strategy = self.strategies[strategy_id]
        
        # Get market data for strategy symbols
        market_data = {}
        for symbol in strategy.symbols:
            for key, data in self.market_data.items():
                if data["symbol"] == symbol:
                    market_data[symbol] = data
                    break
        
        # Execute strategy
        signals = await strategy.execute(market_data)
        
        # Store signals
        for signal in signals:
            # Add timestamp and ID
            signal["timestamp"] = time.time()
            signal["id"] = str(uuid.uuid4())
            
            # Add to signal history
            self.signals[strategy_id].append(signal)
            
            # Limit signal history
            if len(self.signals[strategy_id]) > self.max_signals:
                self.signals[strategy_id] = self.signals[strategy_id][-self.max_signals:]
            
            # Update performance metrics
            self.performance[strategy_id]["signals_generated"] += 1
        
        return signals
    
    async def get_recent_signals(
        self,
        strategy_id: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get recent signals from a strategy.
        
        Args:
            strategy_id: Strategy ID
            limit: Number of signals to return
            
        Returns:
            List[Dict]: List of recent signals
        """
        if strategy_id not in self.signals:
            return []
        
        # Get recent signals
        signals = self.signals[strategy_id][-limit:]
        
        return signals
    
    async def get_performance(self, strategy_id: str) -> Dict:
        """
        Get strategy performance metrics.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            Dict: Performance metrics
        """
        if strategy_id not in self.performance:
            return {}
        
        return self.performance[strategy_id]
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up strategy evaluator...")
        
        # Clean up strategies
        for strategy_id, strategy in self.strategies.items():
            await strategy.cleanup()
        
        logger.info("Strategy evaluator cleaned up successfully")
