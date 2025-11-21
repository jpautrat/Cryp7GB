"""
Market Regime Detection for Institutional Crypto Trading System

This module implements advanced market regime detection using statistical methods
and machine learning techniques to identify different market conditions.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from enum import Enum
import time
from datetime import datetime
import asyncio

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

logger = logging.getLogger(__name__)

class MarketRegime(Enum):
    """Market regime types"""
    TRENDING_BULLISH = "trending_bullish"
    TRENDING_BEARISH = "trending_bearish"
    RANGING_LOW_VOL = "ranging_low_volatility"
    RANGING_HIGH_VOL = "ranging_high_volatility"
    BREAKOUT = "breakout"
    BREAKDOWN = "breakdown"
    EXTREME_VOLATILITY = "extreme_volatility"
    UNKNOWN = "unknown"


class MarketRegimeDetector:
    """
    Advanced market regime detection using statistical methods and machine learning.
    """

    def __init__(
        self,
        lookback_window: int = 100,
        volatility_window: int = 20,
        trend_window: int = 50,
        extreme_vol_percentile: float = 0.95,
        breakout_threshold: float = 2.0,
        update_interval_ms: int = 1000
    ):
        """
        Initialize the market regime detector.

        Args:
            lookback_window: Number of periods to use for regime detection
            volatility_window: Window for volatility calculation
            trend_window: Window for trend calculation
            extreme_vol_percentile: Percentile for extreme volatility detection
            breakout_threshold: Threshold for breakout/breakdown detection (in standard deviations)
            update_interval_ms: Update interval in milliseconds
        """
        self.lookback_window = lookback_window
        self.volatility_window = volatility_window
        self.trend_window = trend_window
        self.extreme_vol_percentile = extreme_vol_percentile
        self.breakout_threshold = breakout_threshold
        self.update_interval_ms = update_interval_ms

        # Market data storage
        self.price_history = {}
        self.volume_history = {}
        self.returns_history = {}

        # Regime history
        self.regime_history = {}
        self.current_regimes = {}

        # Volatility thresholds
        self.volatility_thresholds = {}

        # Clustering model for regime detection
        self.kmeans = None
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=2)

        # Last update time
        self.last_update = time.time()

        logger.info("Market regime detector initialized")

    async def initialize(self):
        """Initialize the market regime detector."""
        logger.info("Initializing market regime detector...")

        # Initialize clustering model
        self.kmeans = KMeans(n_clusters=4, random_state=42)

        # Verify we're using real data
        if not self.price_history:
            logger.warning("No historical price data available. Market regime detector requires real market data to function properly.")
            logger.warning("This is an institutional-grade system that only works with real market data.")

        logger.info("Market regime detector initialized successfully")

    async def update_market_data(
        self,
        symbol: str,
        price: float,
        volume: float,
        timestamp: Optional[float] = None
    ):
        """
        Update market data for a symbol.

        Args:
            symbol: Trading symbol
            price: Current price
            volume: Current volume
            timestamp: Timestamp (defaults to current time)
        """
        if timestamp is None:
            timestamp = time.time()

        # Initialize history for new symbols
        if symbol not in self.price_history:
            self.price_history[symbol] = []
            self.volume_history[symbol] = []
            self.returns_history[symbol] = []
            self.regime_history[symbol] = []

        # Add price and volume
        self.price_history[symbol].append({
            "price": price,
            "timestamp": timestamp
        })

        self.volume_history[symbol].append({
            "volume": volume,
            "timestamp": timestamp
        })

        # Calculate return if we have at least 2 prices
        if len(self.price_history[symbol]) >= 2:
            prev_price = self.price_history[symbol][-2]["price"]
            if prev_price > 0:
                ret = (price / prev_price) - 1
                self.returns_history[symbol].append({
                    "return": ret,
                    "timestamp": timestamp
                })

        # Trim history if too long
        if len(self.price_history[symbol]) > self.lookback_window * 2:
            self.price_history[symbol] = self.price_history[symbol][-self.lookback_window * 2:]
            self.volume_history[symbol] = self.volume_history[symbol][-self.lookback_window * 2:]
            self.returns_history[symbol] = self.returns_history[symbol][-self.lookback_window * 2:]
            self.regime_history[symbol] = self.regime_history[symbol][-self.lookback_window * 2:]

        # Update regimes if needed
        current_time = time.time()
        if current_time - self.last_update > self.update_interval_ms / 1000:
            await self.update_regimes()
            self.last_update = current_time

    async def update_regimes(self):
        """Update market regimes for all symbols."""
        for symbol in self.price_history:
            if len(self.price_history[symbol]) >= self.lookback_window:
                regime = await self.detect_regime(symbol)

                self.current_regimes[symbol] = regime

                self.regime_history[symbol].append({
                    "regime": regime,
                    "timestamp": time.time()
                })

    async def detect_regime(self, symbol: str) -> MarketRegime:
        """
        Detect market regime for a symbol.

        Args:
            symbol: Trading symbol

        Returns:
            MarketRegime: Detected market regime
        """
        try:
            # Check if we have enough data
            if len(self.price_history[symbol]) < self.lookback_window:
                return MarketRegime.UNKNOWN

            # Extract price and return data
            prices = [p["price"] for p in self.price_history[symbol][-self.lookback_window:]]

            if len(self.returns_history[symbol]) < self.volatility_window:
                return MarketRegime.UNKNOWN

            returns = [r["return"] for r in self.returns_history[symbol][-self.lookback_window:]]

            # Calculate key metrics
            current_price = prices[-1]
            current_volatility = np.std(returns[-self.volatility_window:]) * np.sqrt(252)  # Annualized

            # Calculate trend
            ma_short = np.mean(prices[-self.volatility_window:])
            ma_long = np.mean(prices[-self.trend_window:])
            trend_strength = (ma_short / ma_long) - 1

            # Calculate volatility threshold if not available
            if symbol not in self.volatility_thresholds:
                self._calculate_volatility_threshold(symbol)

            # Check for extreme volatility
            if current_volatility > self.volatility_thresholds.get(symbol, float('inf')):
                return MarketRegime.EXTREME_VOLATILITY

            # Check for breakout/breakdown
            if self._is_breakout(prices, self.breakout_threshold):
                return MarketRegime.BREAKOUT

            if self._is_breakdown(prices, self.breakout_threshold):
                return MarketRegime.BREAKDOWN

            # Determine trend or range
            if abs(trend_strength) > 0.02:  # 2% trend
                if trend_strength > 0:
                    return MarketRegime.TRENDING_BULLISH
                else:
                    return MarketRegime.TRENDING_BEARISH
            else:
                # Range-bound market
                if current_volatility > np.median(self.volatility_thresholds.values()) * 0.5:
                    return MarketRegime.RANGING_HIGH_VOL
                else:
                    return MarketRegime.RANGING_LOW_VOL

        except Exception as e:
            logger.error(f"Error detecting market regime for {symbol}: {e}")
            return MarketRegime.UNKNOWN

    def _calculate_volatility_threshold(self, symbol: str):
        """
        Calculate volatility threshold for extreme volatility detection.

        Args:
            symbol: Trading symbol
        """
        if len(self.returns_history[symbol]) < self.lookback_window:
            self.volatility_thresholds[symbol] = 0.5  # Default threshold
            return

        # Calculate rolling volatility
        returns = [r["return"] for r in self.returns_history[symbol]]
        rolling_vols = []

        for i in range(self.volatility_window, len(returns)):
            window = returns[i-self.volatility_window:i]
            vol = np.std(window) * np.sqrt(252)  # Annualized
            rolling_vols.append(vol)

        if not rolling_vols:
            self.volatility_thresholds[symbol] = 0.5  # Default threshold
            return

        # Set threshold at specified percentile
        threshold = np.percentile(rolling_vols, self.extreme_vol_percentile * 100)
        self.volatility_thresholds[symbol] = threshold

    def _is_breakout(self, prices: List[float], threshold: float) -> bool:
        """
        Detect if price is breaking out.

        Args:
            prices: List of prices
            threshold: Breakout threshold in standard deviations

        Returns:
            bool: True if breakout detected
        """
        if len(prices) < self.trend_window:
            return False

        # Calculate upper Bollinger Band
        ma = np.mean(prices[:-1])
        std = np.std(prices[:-1])
        upper_band = ma + threshold * std

        # Check if current price is above upper band
        return prices[-1] > upper_band

    def _is_breakdown(self, prices: List[float], threshold: float) -> bool:
        """
        Detect if price is breaking down.

        Args:
            prices: List of prices
            threshold: Breakdown threshold in standard deviations

        Returns:
            bool: True if breakdown detected
        """
        if len(prices) < self.trend_window:
            return False

        # Calculate lower Bollinger Band
        ma = np.mean(prices[:-1])
        std = np.std(prices[:-1])
        lower_band = ma - threshold * std

        # Check if current price is below lower band
        return prices[-1] < lower_band

    async def get_regime(self, symbol: str) -> MarketRegime:
        """
        Get current market regime for a symbol.

        Args:
            symbol: Trading symbol

        Returns:
            MarketRegime: Current market regime
        """
        if symbol not in self.current_regimes:
            return MarketRegime.UNKNOWN

        return self.current_regimes[symbol]

    async def get_regime_history(self, symbol: str) -> List[Dict]:
        """
        Get market regime history for a symbol.

        Args:
            symbol: Trading symbol

        Returns:
            List[Dict]: Market regime history
        """
        if symbol not in self.regime_history:
            return []

        return self.regime_history[symbol]

    async def get_volatility_threshold(self, symbol: str) -> float:
        """
        Get volatility threshold for a symbol.

        Args:
            symbol: Trading symbol

        Returns:
            float: Volatility threshold
        """
        if symbol not in self.volatility_thresholds:
            self._calculate_volatility_threshold(symbol)

        return self.volatility_thresholds[symbol]

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up market regime detector...")
