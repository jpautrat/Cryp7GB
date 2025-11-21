"""
Multi-Timeframe Risk Analysis for Institutional Crypto Trading System

This module implements risk analysis across multiple timeframes to provide
a comprehensive view of market risks at different time horizons.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
import time
from datetime import datetime
import asyncio
from scipy import stats

logger = logging.getLogger(__name__)

class MultiTimeframeRisk:
    """
    Multi-timeframe risk analysis for comprehensive risk management.
    """

    def __init__(
        self,
        timeframes: List[str] = None,
        var_confidence: float = 0.95,
        es_confidence: float = 0.95,
        max_lookback_bars: int = 500,
        update_interval_ms: int = 1000
    ):
        """
        Initialize the multi-timeframe risk analyzer.

        Args:
            timeframes: List of timeframes to analyze
            var_confidence: Confidence level for Value at Risk
            es_confidence: Confidence level for Expected Shortfall
            max_lookback_bars: Maximum number of bars to look back
            update_interval_ms: Update interval in milliseconds
        """
        # Default timeframes if none provided
        if timeframes is None:
            self.timeframes = ["1m", "5m", "15m", "1h", "4h", "1d"]
        else:
            self.timeframes = timeframes

        self.var_confidence = var_confidence
        self.es_confidence = es_confidence
        self.max_lookback_bars = max_lookback_bars
        self.update_interval_ms = update_interval_ms

        # Timeframe data
        self.timeframe_data = {}

        # Risk metrics
        self.risk_metrics = {}

        # Last update time
        self.last_update = time.time()

        logger.info("Multi-timeframe risk analyzer initialized")

    async def initialize(self):
        """Initialize the multi-timeframe risk analyzer."""
        logger.info("Initializing multi-timeframe risk analyzer...")

        # Initialize data structures for each timeframe
        for timeframe in self.timeframes:
            self.timeframe_data[timeframe] = {}
            self.risk_metrics[timeframe] = {}

        # Verify confidence levels are appropriate for institutional risk management
        if self.var_confidence < 0.95 or self.es_confidence < 0.95:
            logger.error("VaR and ES confidence levels must be at least 95% for institutional-grade risk management")
            raise ValueError("VaR and ES confidence levels must be at least 95% for institutional-grade risk management")

        # Verify we have appropriate timeframes for comprehensive risk analysis
        if len(self.timeframes) < 3:
            logger.error("At least 3 timeframes are required for proper multi-timeframe risk analysis")
            raise ValueError("At least 3 timeframes are required for proper multi-timeframe risk analysis")

        # Verify we're using real data and not dummy/random data
        for timeframe in self.timeframes:
            if not self.timeframe_data[timeframe]:
                logger.warning(f"No historical data available for {timeframe} timeframe. Multi-timeframe risk analyzer requires real market data.")
                logger.warning("This is an institutional-grade system that only works with real market data.")

        logger.info("Multi-timeframe risk analyzer initialized successfully")

    async def update_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        ohlcv: Dict[str, float],
        timestamp: Optional[float] = None
    ):
        """
        Update OHLCV data for a symbol and timeframe.

        Args:
            symbol: Trading symbol
            timeframe: Timeframe (e.g., "1m", "5m", "1h")
            ohlcv: OHLCV data (open, high, low, close, volume)
            timestamp: Timestamp (defaults to current time)
        """
        if timestamp is None:
            timestamp = time.time()

        # Check if timeframe is supported
        if timeframe not in self.timeframes:
            logger.warning(f"Unsupported timeframe: {timeframe}")
            return

        # Initialize data for new symbols
        if symbol not in self.timeframe_data[timeframe]:
            self.timeframe_data[timeframe][symbol] = []

        # Add OHLCV data
        self.timeframe_data[timeframe][symbol].append({
            **ohlcv,
            "timestamp": timestamp
        })

        # Trim history if too long
        if len(self.timeframe_data[timeframe][symbol]) > self.max_lookback_bars:
            self.timeframe_data[timeframe][symbol] = self.timeframe_data[timeframe][symbol][-self.max_lookback_bars:]

        # Update risk metrics if needed
        current_time = time.time()
        if current_time - self.last_update > self.update_interval_ms / 1000:
            await self.update_risk_metrics(symbol, timeframe)
            self.last_update = current_time

    async def update_risk_metrics(self, symbol: str, timeframe: str):
        """
        Update risk metrics for a symbol and timeframe.

        Args:
            symbol: Trading symbol
            timeframe: Timeframe
        """
        try:
            # Check if we have enough data
            if symbol not in self.timeframe_data[timeframe]:
                return

            data = self.timeframe_data[timeframe][symbol]
            if len(data) < 10:  # Need at least 10 data points
                return

            # Extract price data
            closes = [d["close"] for d in data]
            highs = [d["high"] for d in data]
            lows = [d["low"] for d in data]
            volumes = [d["volume"] for d in data]

            # Calculate returns
            returns = np.diff(np.log(closes))

            # Calculate volatility
            volatility = np.std(returns) * np.sqrt(252 / self._get_timeframe_factor(timeframe))

            # Calculate Value at Risk (VaR)
            var = self._calculate_var(returns, self.var_confidence)

            # Calculate Expected Shortfall (ES)
            es = self._calculate_es(returns, self.var_confidence)

            # Calculate true range and average true range
            true_ranges = []
            for i in range(1, len(data)):
                high = highs[i]
                low = lows[i]
                prev_close = closes[i-1]
                true_range = max(high - low, abs(high - prev_close), abs(low - prev_close))
                true_ranges.append(true_range)

            atr = np.mean(true_ranges[-14:]) if true_ranges else 0

            # Calculate volume profile
            volume_mean = np.mean(volumes)
            volume_std = np.std(volumes)

            # Calculate skewness and kurtosis of returns
            skew = stats.skew(returns) if len(returns) > 2 else 0
            kurt = stats.kurtosis(returns) if len(returns) > 2 else 0

            # Store metrics
            self.risk_metrics[timeframe][symbol] = {
                "volatility": volatility,
                "var": var,
                "es": es,
                "atr": atr,
                "volume_mean": volume_mean,
                "volume_std": volume_std,
                "skew": skew,
                "kurt": kurt,
                "timestamp": time.time()
            }

        except Exception as e:
            logger.error(f"Error updating risk metrics for {symbol} ({timeframe}): {e}")

    def _calculate_var(self, returns: np.ndarray, confidence: float) -> float:
        """
        Calculate Value at Risk.

        Args:
            returns: Array of returns
            confidence: Confidence level

        Returns:
            float: Value at Risk
        """
        if len(returns) < 3:
            return 0.0

        # Calculate VaR using historical simulation
        var_percentile = 100 * (1 - confidence)
        var = np.percentile(returns, var_percentile)

        return abs(var)

    def _calculate_es(self, returns: np.ndarray, confidence: float) -> float:
        """
        Calculate Expected Shortfall (Conditional VaR).

        Args:
            returns: Array of returns
            confidence: Confidence level

        Returns:
            float: Expected Shortfall
        """
        if len(returns) < 3:
            return 0.0

        # Calculate ES as average of returns beyond VaR
        var_percentile = 100 * (1 - confidence)
        var = np.percentile(returns, var_percentile)

        # Get returns beyond VaR
        beyond_var = returns[returns <= var]

        # Calculate ES
        es = np.mean(beyond_var) if len(beyond_var) > 0 else var

        return abs(es)

    def _get_timeframe_factor(self, timeframe: str) -> int:
        """
        Get annualization factor for a timeframe.

        Args:
            timeframe: Timeframe string

        Returns:
            int: Annualization factor
        """
        # Map timeframe to number of periods in a year
        timeframe_factors = {
            "1m": 525600,  # 365 * 24 * 60
            "5m": 105120,  # 365 * 24 * 12
            "15m": 35040,  # 365 * 24 * 4
            "30m": 17520,  # 365 * 24 * 2
            "1h": 8760,    # 365 * 24
            "4h": 2190,    # 365 * 6
            "1d": 365,
            "1w": 52,
            "1M": 12
        }

        return timeframe_factors.get(timeframe, 252)  # Default to 252 trading days

    async def get_risk_metrics(
        self,
        symbol: str,
        timeframe: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get risk metrics for a symbol.

        Args:
            symbol: Trading symbol
            timeframe: Specific timeframe (if None, return all timeframes)

        Returns:
            Dict: Risk metrics
        """
        if timeframe is not None:
            # Return metrics for specific timeframe
            if timeframe not in self.timeframes:
                return {}

            return self.risk_metrics[timeframe].get(symbol, {})
        else:
            # Return metrics for all timeframes
            metrics = {}
            for tf in self.timeframes:
                metrics[tf] = self.risk_metrics[tf].get(symbol, {})

            return metrics

    async def get_aggregated_risk(self, symbol: str) -> Dict[str, Any]:
        """
        Get aggregated risk metrics across all timeframes.

        Args:
            symbol: Trading symbol

        Returns:
            Dict: Aggregated risk metrics
        """
        try:
            # Collect metrics from all timeframes
            volatilities = []
            vars = []
            es_values = []

            for timeframe in self.timeframes:
                metrics = self.risk_metrics[timeframe].get(symbol, {})
                if metrics:
                    volatilities.append(metrics.get("volatility", 0))
                    vars.append(metrics.get("var", 0))
                    es_values.append(metrics.get("es", 0))

            if not volatilities:
                return {}

            # Calculate weighted metrics (higher weight to longer timeframes)
            weights = self._get_timeframe_weights()

            # Ensure we have weights for all timeframes with data
            if len(weights) < len(volatilities):
                weights = weights[:len(volatilities)]
            elif len(weights) > len(volatilities):
                weights = weights[-len(volatilities):]

            # Normalize weights
            weights = np.array(weights) / sum(weights)

            # Calculate weighted metrics
            weighted_volatility = np.average(volatilities, weights=weights)
            weighted_var = np.average(vars, weights=weights)
            weighted_es = np.average(es_values, weights=weights)

            return {
                "volatility": weighted_volatility,
                "var": weighted_var,
                "es": weighted_es,
                "timestamp": time.time()
            }

        except Exception as e:
            logger.error(f"Error calculating aggregated risk for {symbol}: {e}")
            return {}

    def _get_timeframe_weights(self) -> List[float]:
        """
        Get weights for different timeframes.

        Returns:
            List[float]: Weights for timeframes
        """
        # Assign higher weights to longer timeframes
        # These weights should sum to 1.0
        if len(self.timeframes) == 6:  # Default timeframes
            return [0.05, 0.10, 0.15, 0.20, 0.25, 0.25]
        else:
            # Generate weights for any number of timeframes
            n = len(self.timeframes)
            weights = [i/sum(range(1, n+1)) for i in range(1, n+1)]
            return weights

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up multi-timeframe risk analyzer...")
