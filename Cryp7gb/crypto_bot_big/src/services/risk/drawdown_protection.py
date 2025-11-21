"""
Advanced Drawdown Protection for Institutional Crypto Trading System

This module implements advanced drawdown protection mechanisms including
dynamic position sizing, circuit breakers, and recovery strategies.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
import time
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)

class CircuitBreakerState(Enum):
    """Circuit breaker states"""
    NORMAL = "normal"
    WARNING = "warning"
    TRIGGERED = "triggered"
    COOLDOWN = "cooldown"


class DrawdownProtection:
    """
    Advanced drawdown protection and circuit breakers for risk management.
    """

    def __init__(
        self,
        max_drawdown_pct: float = 0.25,
        warning_drawdown_pct: float = 0.15,
        circuit_breaker_levels: Dict[str, float] = None,
        cooldown_period_s: int = 3600,
        recovery_threshold_pct: float = 0.05,
        position_scale_factor: float = 0.5,
        update_interval_ms: int = 1000
    ):
        """
        Initialize the drawdown protection system.

        Args:
            max_drawdown_pct: Maximum allowed drawdown percentage
            warning_drawdown_pct: Warning level drawdown percentage
            circuit_breaker_levels: Circuit breaker levels for different timeframes
            cooldown_period_s: Cooldown period after circuit breaker in seconds
            recovery_threshold_pct: Recovery threshold percentage
            position_scale_factor: Factor to scale positions during drawdown
            update_interval_ms: Update interval in milliseconds
        """
        self.max_drawdown_pct = max_drawdown_pct
        self.warning_drawdown_pct = warning_drawdown_pct
        self.cooldown_period_s = cooldown_period_s
        self.recovery_threshold_pct = recovery_threshold_pct
        self.position_scale_factor = position_scale_factor
        self.update_interval_ms = update_interval_ms

        # Default circuit breaker levels if none provided
        if circuit_breaker_levels is None:
            self.circuit_breaker_levels = {
                "1m": 0.05,   # 5% in 1 minute
                "5m": 0.08,   # 8% in 5 minutes
                "15m": 0.12,  # 12% in 15 minutes
                "1h": 0.15,   # 15% in 1 hour
                "4h": 0.20,   # 20% in 4 hours
                "1d": 0.25    # 25% in 1 day
            }
        else:
            self.circuit_breaker_levels = circuit_breaker_levels

        # Portfolio tracking
        self.portfolio_history = []
        self.portfolio_peak = 0.0
        self.current_drawdown = 0.0
        self.max_historical_drawdown = 0.0

        # Circuit breaker state
        self.circuit_breaker_state = CircuitBreakerState.NORMAL
        self.circuit_breaker_triggered_time = 0
        self.circuit_breaker_triggered_reason = ""

        # Price movement tracking
        self.price_history = {}
        self.price_changes = {}

        # Last update time
        self.last_update = time.time()

        logger.info("Drawdown protection initialized")

    async def initialize(self):
        """Initialize the drawdown protection system."""
        logger.info("Initializing drawdown protection...")

        # Verify we're using real data and not dummy/random data
        if not self.portfolio_history:
            logger.warning("No portfolio history available. Drawdown protection requires real portfolio data to function properly.")
            logger.warning("This is an institutional-grade system that only works with real market data.")

        # Verify circuit breaker configuration
        if not self.circuit_breaker_levels:
            logger.error("No circuit breaker levels defined. This is required for institutional-grade risk management.")
            raise ValueError("Circuit breaker levels must be defined for institutional-grade risk management")

        logger.info("Drawdown protection initialized successfully")

    async def update_portfolio_value(
        self,
        portfolio_value: float,
        timestamp: Optional[float] = None
    ):
        """
        Update portfolio value.

        Args:
            portfolio_value: Current portfolio value
            timestamp: Timestamp (defaults to current time)
        """
        if timestamp is None:
            timestamp = time.time()

        # Add portfolio value to history
        self.portfolio_history.append({
            "value": portfolio_value,
            "timestamp": timestamp
        })

        # Update portfolio peak
        if portfolio_value > self.portfolio_peak:
            self.portfolio_peak = portfolio_value

        # Calculate drawdown
        if self.portfolio_peak > 0:
            self.current_drawdown = (self.portfolio_peak - portfolio_value) / self.portfolio_peak
            self.max_historical_drawdown = max(self.max_historical_drawdown, self.current_drawdown)

        # Trim history if too long
        if len(self.portfolio_history) > 1000:
            self.portfolio_history = self.portfolio_history[-1000:]

        # Update circuit breaker state if needed
        current_time = time.time()
        if current_time - self.last_update > self.update_interval_ms / 1000:
            await self.update_circuit_breaker_state()
            self.last_update = current_time

    async def update_price(
        self,
        symbol: str,
        price: float,
        timestamp: Optional[float] = None
    ):
        """
        Update price for a symbol.

        Args:
            symbol: Trading symbol
            price: Current price
            timestamp: Timestamp (defaults to current time)
        """
        if timestamp is None:
            timestamp = time.time()

        # Initialize history for new symbols
        if symbol not in self.price_history:
            self.price_history[symbol] = []
            self.price_changes[symbol] = {}

        # Add price
        self.price_history[symbol].append({
            "price": price,
            "timestamp": timestamp
        })

        # Calculate price changes for different timeframes
        await self._calculate_price_changes(symbol)

        # Trim history if too long
        if len(self.price_history[symbol]) > 1000:
            self.price_history[symbol] = self.price_history[symbol][-1000:]

    async def _calculate_price_changes(self, symbol: str):
        """
        Calculate price changes for different timeframes.

        Args:
            symbol: Trading symbol
        """
        if len(self.price_history[symbol]) < 2:
            return

        current_price = self.price_history[symbol][-1]["price"]
        current_time = self.price_history[symbol][-1]["timestamp"]

        # Calculate price changes for different timeframes
        timeframes = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400
        }

        for timeframe, seconds in timeframes.items():
            # Find price at the start of the timeframe
            start_price = None
            for entry in reversed(self.price_history[symbol]):
                if current_time - entry["timestamp"] >= seconds:
                    start_price = entry["price"]
                    break

            # If we have a start price, calculate change
            if start_price is not None and start_price > 0:
                change = (current_price - start_price) / start_price
                self.price_changes[symbol][timeframe] = change

    async def update_circuit_breaker_state(self):
        """Update circuit breaker state based on drawdown and price changes."""
        try:
            current_time = time.time()

            # Check if we're in cooldown period
            if self.circuit_breaker_state == CircuitBreakerState.COOLDOWN:
                if current_time - self.circuit_breaker_triggered_time >= self.cooldown_period_s:
                    # Cooldown period over
                    self.circuit_breaker_state = CircuitBreakerState.NORMAL
                    logger.info("Circuit breaker cooldown period ended, returning to normal state")
                return

            # Check if circuit breaker is already triggered
            if self.circuit_breaker_state == CircuitBreakerState.TRIGGERED:
                # Check if we've recovered enough to enter cooldown
                if self.current_drawdown < self.max_drawdown_pct - self.recovery_threshold_pct:
                    self.circuit_breaker_state = CircuitBreakerState.COOLDOWN
                    logger.info(f"Circuit breaker entering cooldown state (drawdown: {self.current_drawdown:.2%})")
                return

            # Check drawdown circuit breaker
            if self.current_drawdown >= self.max_drawdown_pct:
                self.circuit_breaker_state = CircuitBreakerState.TRIGGERED
                self.circuit_breaker_triggered_time = current_time
                self.circuit_breaker_triggered_reason = f"Max drawdown exceeded: {self.current_drawdown:.2%}"
                logger.warning(f"Circuit breaker triggered: {self.circuit_breaker_triggered_reason}")
                return

            # Check warning level
            if self.current_drawdown >= self.warning_drawdown_pct:
                self.circuit_breaker_state = CircuitBreakerState.WARNING
                logger.info(f"Circuit breaker warning: drawdown at {self.current_drawdown:.2%}")
                return

            # Check price change circuit breakers
            for symbol, changes in self.price_changes.items():
                for timeframe, change in changes.items():
                    threshold = self.circuit_breaker_levels.get(timeframe)
                    if threshold is not None and abs(change) >= threshold:
                        self.circuit_breaker_state = CircuitBreakerState.TRIGGERED
                        self.circuit_breaker_triggered_time = current_time
                        self.circuit_breaker_triggered_reason = (
                            f"Price change circuit breaker: {symbol} {change:.2%} in {timeframe}"
                        )
                        logger.warning(f"Circuit breaker triggered: {self.circuit_breaker_triggered_reason}")
                        return

            # If we get here, everything is normal
            self.circuit_breaker_state = CircuitBreakerState.NORMAL

        except Exception as e:
            logger.error(f"Error updating circuit breaker state: {e}")

    async def get_position_scaling(self) -> float:
        """
        Get position scaling factor based on drawdown.

        Returns:
            float: Position scaling factor (0.0-1.0)
        """
        # If circuit breaker is triggered, no new positions
        if self.circuit_breaker_state == CircuitBreakerState.TRIGGERED:
            return 0.0

        # If in cooldown, use reduced position size
        if self.circuit_breaker_state == CircuitBreakerState.COOLDOWN:
            return self.position_scale_factor * 0.5

        # If in warning state, scale down positions
        if self.circuit_breaker_state == CircuitBreakerState.WARNING:
            # Linear scaling from 1.0 at warning threshold to scale_factor at max threshold
            warning_range = self.max_drawdown_pct - self.warning_drawdown_pct
            if warning_range <= 0:
                return self.position_scale_factor

            drawdown_above_warning = self.current_drawdown - self.warning_drawdown_pct
            scale_factor = 1.0 - (1.0 - self.position_scale_factor) * (drawdown_above_warning / warning_range)
            return max(self.position_scale_factor, scale_factor)

        # Normal state
        return 1.0

    async def should_close_positions(self) -> bool:
        """
        Check if positions should be closed due to circuit breaker.

        Returns:
            bool: True if positions should be closed
        """
        return self.circuit_breaker_state == CircuitBreakerState.TRIGGERED

    async def get_circuit_breaker_state(self) -> Dict[str, Any]:
        """
        Get current circuit breaker state.

        Returns:
            Dict: Circuit breaker state information
        """
        return {
            "state": self.circuit_breaker_state.value,
            "triggered_time": self.circuit_breaker_triggered_time,
            "triggered_reason": self.circuit_breaker_triggered_reason,
            "current_drawdown": self.current_drawdown,
            "max_historical_drawdown": self.max_historical_drawdown,
            "position_scaling": await self.get_position_scaling()
        }

    async def get_drawdown_metrics(self) -> Dict[str, float]:
        """
        Get drawdown metrics.

        Returns:
            Dict: Drawdown metrics
        """
        return {
            "current_drawdown": self.current_drawdown,
            "max_historical_drawdown": self.max_historical_drawdown,
            "portfolio_peak": self.portfolio_peak,
            "current_value": self.portfolio_history[-1]["value"] if self.portfolio_history else 0.0
        }

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up drawdown protection...")
