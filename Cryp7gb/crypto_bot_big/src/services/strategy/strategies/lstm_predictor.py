"""
LSTM Predictor Strategy for Institutional Crypto Trading System

This module implements a strategy that uses LSTM neural networks for price prediction.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union

import aiohttp
import numpy as np
import pandas as pd

from src.services.strategy.strategies.base_strategy import BaseStrategy

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LSTMPredictorStrategy(BaseStrategy):
    """
    LSTM predictor strategy.
    Uses LSTM neural networks to predict price movements.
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
        self.model_id = parameters.get("model_id", "lstm_btc_usd")
        self.confidence_threshold = parameters.get("confidence_threshold", 0.7)
        self.prediction_horizon = parameters.get("prediction_horizon", 5)
        
        # Strategy state
        self.price_history = {}
        self.last_signal = {}
        self.model_service_url = "http://localhost:8506"
    
    async def initialize(self):
        """Initialize the strategy."""
        await super().initialize()
        
        # Initialize price history
        for symbol in self.symbols:
            self.price_history[symbol] = []
            self.last_signal[symbol] = None
        
        logger.info(f"Initialized LSTM predictor strategy: {self.strategy_id}")
        logger.info(f"Parameters: model_id={self.model_id}, confidence_threshold={self.confidence_threshold}, prediction_horizon={self.prediction_horizon}")
    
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
                "price": ticker["last"],
                "volume": ticker["quoteVolume"] if "quoteVolume" in ticker else 0
            })
            
            # Limit price history
            max_period = 60  # Keep enough data for feature extraction
            if len(self.price_history[symbol]) > max_period:
                self.price_history[symbol] = self.price_history[symbol][-max_period:]
            
            # Check if we have enough data
            if len(self.price_history[symbol]) < 30:  # Need at least 30 data points
                continue
            
            # Extract features
            features = await self._extract_features(symbol)
            
            # Get prediction from model service
            try:
                prediction = await self._get_prediction(features)
                
                # Generate signal based on prediction
                if prediction:
                    direction = prediction["direction"]
                    confidence = prediction["confidence"]
                    
                    # Check if confidence is above threshold
                    if confidence >= self.confidence_threshold:
                        # Check if signal is different from last signal
                        if self.last_signal[symbol] != direction:
                            # Create signal
                            signal = self._create_signal(
                                symbol=symbol,
                                direction=direction,
                                confidence=confidence,
                                metadata={
                                    "prediction": prediction,
                                    "model_id": self.model_id
                                }
                            )
                            
                            signals.append(signal)
                            
                            # Update last signal
                            self.last_signal[symbol] = direction
                            
                            logger.debug(f"Generated signal for {symbol}: {direction} (confidence: {confidence:.2f})")
            
            except Exception as e:
                logger.error(f"Error getting prediction for {symbol}: {e}")
        
        return signals
    
    async def _extract_features(self, symbol: str) -> Dict:
        """
        Extract features for prediction.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Dict: Features for prediction
        """
        # Get price history
        history = self.price_history[symbol]
        
        # Extract prices and volumes
        prices = [p["price"] for p in history]
        volumes = [p["volume"] for p in history]
        
        # Calculate features
        features = {}
        
        # Price features
        features["price"] = prices[-1]
        features["price_change_1"] = prices[-1] / prices[-2] - 1 if len(prices) > 1 else 0
        features["price_change_5"] = prices[-1] / prices[-6] - 1 if len(prices) > 5 else 0
        features["price_change_10"] = prices[-1] / prices[-11] - 1 if len(prices) > 10 else 0
        
        # Moving averages
        features["ma_5"] = np.mean(prices[-5:]) if len(prices) >= 5 else prices[-1]
        features["ma_10"] = np.mean(prices[-10:]) if len(prices) >= 10 else features["ma_5"]
        features["ma_20"] = np.mean(prices[-20:]) if len(prices) >= 20 else features["ma_10"]
        
        # Volume features
        features["volume"] = volumes[-1]
        features["volume_change_1"] = volumes[-1] / volumes[-2] - 1 if len(volumes) > 1 and volumes[-2] > 0 else 0
        features["volume_change_5"] = volumes[-1] / np.mean(volumes[-6:-1]) - 1 if len(volumes) > 5 and np.mean(volumes[-6:-1]) > 0 else 0
        
        # Volatility
        features["volatility_5"] = np.std(prices[-5:]) / np.mean(prices[-5:]) if len(prices) >= 5 else 0
        features["volatility_10"] = np.std(prices[-10:]) / np.mean(prices[-10:]) if len(prices) >= 10 else 0
        
        return features
    
    async def _get_prediction(self, features: Dict) -> Optional[Dict]:
        """
        Get prediction from model service.
        
        Args:
            features: Features for prediction
            
        Returns:
            Dict: Prediction result or None if error
        """
        try:
            async with aiohttp.ClientSession() as session:
                # Prepare request data
                data = {
                    "model_id": self.model_id,
                    "features": features,
                    "batch": False
                }
                
                # Make prediction request
                async with session.post(f"{self.model_service_url}/models/predict", json=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        # Extract prediction
                        prediction = result.get("prediction", {})
                        
                        # Convert to direction and confidence
                        if isinstance(prediction, dict) and "value" in prediction:
                            value = prediction["value"]
                            direction = "buy" if value > 0 else "sell"
                            confidence = abs(value)
                            
                            return {
                                "direction": direction,
                                "confidence": confidence,
                                "value": value,
                                "horizon": self.prediction_horizon
                            }
                        
                        return None
                    else:
                        logger.warning(f"Error getting prediction: {response.status}")
                        return None
        
        except Exception as e:
            logger.error(f"Error getting prediction: {e}")
            return None
    
    async def cleanup(self):
        """Clean up resources."""
        await super().cleanup()
        
        # Clear price history
        self.price_history = {}
