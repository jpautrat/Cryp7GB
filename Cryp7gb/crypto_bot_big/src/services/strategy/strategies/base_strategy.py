"""
Base Strategy for Institutional Crypto Trading System

This module provides a base class for all trading strategies.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Set, Tuple, Union

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseStrategy:
    """
    Base class for all trading strategies.
    Provides common functionality for strategy execution.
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
        self.strategy_id = strategy_id
        self.parameters = parameters
        self.symbols = symbols
        
        # Strategy state
        self.initialized = False
        self.last_execution = None
        self.execution_count = 0
        self.signals = []
    
    async def initialize(self):
        """Initialize the strategy."""
        logger.info(f"Initializing strategy: {self.strategy_id}")
        self.initialized = True
    
    async def execute(self, market_data: Dict) -> List[Dict]:
        """
        Execute the strategy and generate signals.
        
        Args:
            market_data: Market data for strategy symbols
            
        Returns:
            List[Dict]: List of trading signals
        """
        raise NotImplementedError("Subclasses must implement execute()")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info(f"Cleaning up strategy: {self.strategy_id}")
    
    def _create_signal(
        self,
        symbol: str,
        direction: str,
        confidence: float,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Create a trading signal.
        
        Args:
            symbol: Trading pair symbol
            direction: Signal direction ('buy', 'sell', 'close')
            confidence: Signal confidence (0.0 to 1.0)
            metadata: Additional signal metadata
            
        Returns:
            Dict: Trading signal
        """
        # Create signal
        signal = {
            "symbol": symbol,
            "direction": direction,
            "confidence": confidence,
            "strategy_id": self.strategy_id,
            "metadata": metadata or {}
        }
        
        return signal
