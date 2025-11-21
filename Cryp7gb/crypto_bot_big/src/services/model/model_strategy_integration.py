"""
Model Strategy Integration for Institutional Crypto Trading System

This module implements integration between ML models and trading strategies.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Union, Any
import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelStrategyIntegration:
    """
    Integration between ML models and trading strategies.
    Handles data preparation, model inference, and signal generation.
    """
    
    def __init__(
        self,
        model_service_client,
        market_data_client=None,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model strategy integration.
        
        Args:
            model_service_client: Client for the model service
            market_data_client: Client for the market data service
            config: Configuration dictionary
        """
        self.model_service_client = model_service_client
        self.market_data_client = market_data_client
        self.config = config or {}
        
        # Model cache
        self.model_cache = {}
        
        # Feature engineering functions
        self.feature_engineering_funcs = {
            "price_prediction": self._prepare_price_prediction_features,
            "volatility_prediction": self._prepare_volatility_prediction_features,
            "sentiment_analysis": self._prepare_sentiment_features,
            "anomaly_detection": self._prepare_anomaly_detection_features
        }
        
        # Signal generation functions
        self.signal_generation_funcs = {
            "price_prediction": self._generate_price_prediction_signals,
            "volatility_prediction": self._generate_volatility_prediction_signals,
            "sentiment_analysis": self._generate_sentiment_signals,
            "anomaly_detection": self._generate_anomaly_signals
        }
    
    async def get_model_prediction(
        self,
        model_id: str,
        data: Union[pd.DataFrame, Dict, List],
        model_type: str = "price_prediction",
        batch: bool = False
    ) -> Dict:
        """
        Get prediction from a model.
        
        Args:
            model_id: Model ID
            data: Input data (DataFrame, Dict, or List)
            model_type: Type of model (price_prediction, volatility_prediction, etc.)
            batch: Whether to process as a batch
            
        Returns:
            Dict: Prediction result
        """
        # Prepare features
        if model_type in self.feature_engineering_funcs:
            features = self.feature_engineering_funcs[model_type](data, batch)
        else:
            # Use data as is
            features = data
        
        # Get prediction from model service
        try:
            prediction = await self.model_service_client.predict(
                model_id=model_id,
                features=features,
                batch=batch
            )
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error getting prediction from model {model_id}: {e}")
            return {"error": str(e)}
    
    async def generate_trading_signals(
        self,
        model_id: str,
        data: Union[pd.DataFrame, Dict, List],
        model_type: str = "price_prediction",
        parameters: Optional[Dict] = None
    ) -> Dict:
        """
        Generate trading signals from model predictions.
        
        Args:
            model_id: Model ID
            data: Input data
            model_type: Type of model
            parameters: Additional parameters for signal generation
            
        Returns:
            Dict: Trading signals
        """
        # Get prediction
        prediction = await self.get_model_prediction(
            model_id=model_id,
            data=data,
            model_type=model_type,
            batch=isinstance(data, list)
        )
        
        # Generate signals
        if model_type in self.signal_generation_funcs:
            signals = self.signal_generation_funcs[model_type](prediction, parameters)
        else:
            # Return prediction as is
            signals = prediction
        
        return signals
    
    def _prepare_price_prediction_features(
        self,
        data: Union[pd.DataFrame, Dict, List],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Prepare features for price prediction models.
        
        Args:
            data: Input data
            batch: Whether to process as a batch
            
        Returns:
            Union[Dict, List[Dict]]: Prepared features
        """
        if isinstance(data, pd.DataFrame):
            # Convert DataFrame to dict or list of dicts
            if batch:
                features = data.to_dict('records')
            else:
                features = data.iloc[-1].to_dict()
        else:
            # Use data as is
            features = data
        
        return features
    
    def _prepare_volatility_prediction_features(
        self,
        data: Union[pd.DataFrame, Dict, List],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Prepare features for volatility prediction models.
        
        Args:
            data: Input data
            batch: Whether to process as a batch
            
        Returns:
            Union[Dict, List[Dict]]: Prepared features
        """
        if isinstance(data, pd.DataFrame):
            # Calculate volatility features
            df = data.copy()
            
            # Calculate returns
            if 'close' in df.columns:
                df['returns'] = df['close'].pct_change()
                
                # Calculate rolling volatility
                df['volatility_5'] = df['returns'].rolling(5).std()
                df['volatility_10'] = df['returns'].rolling(10).std()
                df['volatility_20'] = df['returns'].rolling(20).std()
                
                # Drop NaN values
                df = df.dropna()
            
            # Convert DataFrame to dict or list of dicts
            if batch:
                features = df.to_dict('records')
            else:
                features = df.iloc[-1].to_dict()
        else:
            # Use data as is
            features = data
        
        return features
    
    def _prepare_sentiment_features(
        self,
        data: Union[pd.DataFrame, Dict, List, str],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Prepare features for sentiment analysis models.
        
        Args:
            data: Input data
            batch: Whether to process as a batch
            
        Returns:
            Union[Dict, List[Dict]]: Prepared features
        """
        if isinstance(data, pd.DataFrame):
            # Extract text column
            if 'text' in data.columns:
                if batch:
                    features = [{'text': text} for text in data['text'].tolist()]
                else:
                    features = {'text': data['text'].iloc[-1]}
            else:
                # Use first string column
                text_col = next((col for col in data.columns if data[col].dtype == 'object'), None)
                
                if text_col:
                    if batch:
                        features = [{'text': text} for text in data[text_col].tolist()]
                    else:
                        features = {'text': data[text_col].iloc[-1]}
                else:
                    # No text column found
                    features = data.to_dict('records') if batch else data.iloc[-1].to_dict()
        elif isinstance(data, str):
            # Single text string
            features = {'text': data}
        elif isinstance(data, list) and all(isinstance(item, str) for item in data):
            # List of text strings
            features = [{'text': text} for text in data]
        else:
            # Use data as is
            features = data
        
        return features
    
    def _prepare_anomaly_detection_features(
        self,
        data: Union[pd.DataFrame, Dict, List],
        batch: bool
    ) -> Union[Dict, List[Dict]]:
        """
        Prepare features for anomaly detection models.
        
        Args:
            data: Input data
            batch: Whether to process as a batch
            
        Returns:
            Union[Dict, List[Dict]]: Prepared features
        """
        if isinstance(data, pd.DataFrame):
            # Use numerical columns only
            num_cols = data.select_dtypes(include=[np.number]).columns.tolist()
            df = data[num_cols].copy()
            
            # Normalize data
            for col in num_cols:
                mean = df[col].mean()
                std = df[col].std()
                if std > 0:
                    df[col] = (df[col] - mean) / std
            
            # Convert DataFrame to dict or list of dicts
            if batch:
                features = df.to_dict('records')
            else:
                features = df.iloc[-1].to_dict()
        else:
            # Use data as is
            features = data
        
        return features
    
    def _generate_price_prediction_signals(
        self,
        prediction: Dict,
        parameters: Optional[Dict] = None
    ) -> Dict:
        """
        Generate trading signals from price prediction.
        
        Args:
            prediction: Model prediction
            parameters: Additional parameters
            
        Returns:
            Dict: Trading signals
        """
        params = parameters or {}
        
        # Default thresholds
        buy_threshold = params.get('buy_threshold', 0.01)  # 1% increase
        sell_threshold = params.get('sell_threshold', -0.01)  # 1% decrease
        
        # Extract prediction value
        if isinstance(prediction, list):
            # Batch prediction
            signals = []
            
            for pred in prediction:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    # Generate signal
                    if pred_value > buy_threshold:
                        signal = 'buy'
                    elif pred_value < sell_threshold:
                        signal = 'sell'
                    else:
                        signal = 'hold'
                    
                    signals.append({
                        'prediction': pred_value,
                        'signal': signal,
                        'confidence': abs(pred_value) / max(buy_threshold, abs(sell_threshold))
                    })
                else:
                    signals.append({'error': 'No prediction value found'})
            
            return {'signals': signals}
        else:
            # Single prediction
            pred_value = next((v for k, v in prediction.items() if 'prediction' in k), None)
            
            if pred_value is not None:
                # Generate signal
                if pred_value > buy_threshold:
                    signal = 'buy'
                elif pred_value < sell_threshold:
                    signal = 'sell'
                else:
                    signal = 'hold'
                
                return {
                    'prediction': pred_value,
                    'signal': signal,
                    'confidence': abs(pred_value) / max(buy_threshold, abs(sell_threshold))
                }
            else:
                return {'error': 'No prediction value found'}
    
    def _generate_volatility_prediction_signals(
        self,
        prediction: Dict,
        parameters: Optional[Dict] = None
    ) -> Dict:
        """
        Generate trading signals from volatility prediction.
        
        Args:
            prediction: Model prediction
            parameters: Additional parameters
            
        Returns:
            Dict: Trading signals
        """
        params = parameters or {}
        
        # Default thresholds
        high_vol_threshold = params.get('high_vol_threshold', 0.02)  # 2% volatility
        low_vol_threshold = params.get('low_vol_threshold', 0.005)  # 0.5% volatility
        
        # Extract prediction value
        if isinstance(prediction, list):
            # Batch prediction
            signals = []
            
            for pred in prediction:
                pred_value = next((v for k, v in pred.items() if 'prediction' in k), None)
                
                if pred_value is not None:
                    # Generate signal
                    if pred_value > high_vol_threshold:
                        signal = 'high_volatility'
                    elif pred_value < low_vol_threshold:
                        signal = 'low_volatility'
                    else:
                        signal = 'normal_volatility'
                    
                    signals.append({
                        'prediction': pred_value,
                        'signal': signal,
                        'confidence': pred_value / high_vol_threshold
                    })
                else:
                    signals.append({'error': 'No prediction value found'})
            
            return {'signals': signals}
        else:
            # Single prediction
            pred_value = next((v for k, v in prediction.items() if 'prediction' in k), None)
            
            if pred_value is not None:
                # Generate signal
                if pred_value > high_vol_threshold:
                    signal = 'high_volatility'
                elif pred_value < low_vol_threshold:
                    signal = 'low_volatility'
                else:
                    signal = 'normal_volatility'
                
                return {
                    'prediction': pred_value,
                    'signal': signal,
                    'confidence': pred_value / high_vol_threshold
                }
            else:
                return {'error': 'No prediction value found'}
    
    def _generate_sentiment_signals(
        self,
        prediction: Dict,
        parameters: Optional[Dict] = None
    ) -> Dict:
        """
        Generate trading signals from sentiment analysis.
        
        Args:
            prediction: Model prediction
            parameters: Additional parameters
            
        Returns:
            Dict: Trading signals
        """
        params = parameters or {}
        
        # Default thresholds
        confidence_threshold = params.get('confidence_threshold', 0.7)
        
        # Extract prediction value
        if isinstance(prediction, list):
            # Batch prediction
            signals = []
            
            for pred in prediction:
                # Check for probability values
                probs = {k: v for k, v in pred.items() if 'probability' in k}
                
                if probs:
                    # Get highest probability class
                    max_prob_key = max(probs, key=probs.get)
                    max_prob = probs[max_prob_key]
                    class_idx = int(max_prob_key.split('_')[-1])
                    
                    # Map class index to sentiment
                    if class_idx == 0:
                        sentiment = 'negative'
                    elif class_idx == 1:
                        sentiment = 'neutral'
                    else:
                        sentiment = 'positive'
                    
                    # Generate signal
                    if sentiment == 'positive' and max_prob > confidence_threshold:
                        signal = 'buy'
                    elif sentiment == 'negative' and max_prob > confidence_threshold:
                        signal = 'sell'
                    else:
                        signal = 'hold'
                    
                    signals.append({
                        'sentiment': sentiment,
                        'confidence': max_prob,
                        'signal': signal
                    })
                else:
                    signals.append({'error': 'No probability values found'})
            
            return {'signals': signals}
        else:
            # Single prediction
            # Check for probability values
            probs = {k: v for k, v in prediction.items() if 'probability' in k}
            
            if probs:
                # Get highest probability class
                max_prob_key = max(probs, key=probs.get)
                max_prob = probs[max_prob_key]
                class_idx = int(max_prob_key.split('_')[-1])
                
                # Map class index to sentiment
                if class_idx == 0:
                    sentiment = 'negative'
                elif class_idx == 1:
                    sentiment = 'neutral'
                else:
                    sentiment = 'positive'
                
                # Generate signal
                if sentiment == 'positive' and max_prob > confidence_threshold:
                    signal = 'buy'
                elif sentiment == 'negative' and max_prob > confidence_threshold:
                    signal = 'sell'
                else:
                    signal = 'hold'
                
                return {
                    'sentiment': sentiment,
                    'confidence': max_prob,
                    'signal': signal
                }
            else:
                return {'error': 'No probability values found'}
    
    def _generate_anomaly_signals(
        self,
        prediction: Dict,
        parameters: Optional[Dict] = None
    ) -> Dict:
        """
        Generate trading signals from anomaly detection.
        
        Args:
            prediction: Model prediction
            parameters: Additional parameters
            
        Returns:
            Dict: Trading signals
        """
        params = parameters or {}
        
        # Default thresholds
        anomaly_threshold = params.get('anomaly_threshold', 0.8)
        
        # Extract prediction value
        if isinstance(prediction, list):
            # Batch prediction
            signals = []
            
            for pred in prediction:
                # Check for anomaly score
                anomaly_score = pred.get('anomaly_score', pred.get('prediction', None))
                
                if anomaly_score is not None:
                    # Generate signal
                    is_anomaly = anomaly_score > anomaly_threshold
                    
                    signals.append({
                        'anomaly_score': anomaly_score,
                        'is_anomaly': is_anomaly,
                        'signal': 'alert' if is_anomaly else 'normal'
                    })
                else:
                    signals.append({'error': 'No anomaly score found'})
            
            return {'signals': signals}
        else:
            # Single prediction
            # Check for anomaly score
            anomaly_score = prediction.get('anomaly_score', prediction.get('prediction', None))
            
            if anomaly_score is not None:
                # Generate signal
                is_anomaly = anomaly_score > anomaly_threshold
                
                return {
                    'anomaly_score': anomaly_score,
                    'is_anomaly': is_anomaly,
                    'signal': 'alert' if is_anomaly else 'normal'
                }
            else:
                return {'error': 'No anomaly score found'}
    
    async def get_market_data(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100
    ) -> pd.DataFrame:
        """
        Get market data from the market data service.
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe
            limit: Number of candles to retrieve
            
        Returns:
            pd.DataFrame: Market data
        """
        if self.market_data_client is None:
            raise ValueError("Market data client not initialized")
        
        try:
            # Get market data
            data = await self.market_data_client.get_candles(
                symbol=symbol,
                timeframe=timeframe,
                limit=limit
            )
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            return df
            
        except Exception as e:
            logger.error(f"Error getting market data: {e}")
            raise
    
    async def get_model_prediction_for_symbol(
        self,
        model_id: str,
        symbol: str,
        timeframe: str,
        model_type: str = "price_prediction",
        limit: int = 100
    ) -> Dict:
        """
        Get model prediction for a trading symbol.
        
        Args:
            model_id: Model ID
            symbol: Trading symbol
            timeframe: Timeframe
            model_type: Type of model
            limit: Number of candles to retrieve
            
        Returns:
            Dict: Prediction result
        """
        # Get market data
        data = await self.get_market_data(
            symbol=symbol,
            timeframe=timeframe,
            limit=limit
        )
        
        # Get prediction
        prediction = await self.get_model_prediction(
            model_id=model_id,
            data=data,
            model_type=model_type,
            batch=False
        )
        
        return prediction
    
    async def generate_trading_signals_for_symbol(
        self,
        model_id: str,
        symbol: str,
        timeframe: str,
        model_type: str = "price_prediction",
        parameters: Optional[Dict] = None,
        limit: int = 100
    ) -> Dict:
        """
        Generate trading signals for a trading symbol.
        
        Args:
            model_id: Model ID
            symbol: Trading symbol
            timeframe: Timeframe
            model_type: Type of model
            parameters: Additional parameters for signal generation
            limit: Number of candles to retrieve
            
        Returns:
            Dict: Trading signals
        """
        # Get market data
        data = await self.get_market_data(
            symbol=symbol,
            timeframe=timeframe,
            limit=limit
        )
        
        # Generate signals
        signals = await self.generate_trading_signals(
            model_id=model_id,
            data=data,
            model_type=model_type,
            parameters=parameters
        )
        
        # Add metadata
        signals['symbol'] = symbol
        signals['timeframe'] = timeframe
        signals['timestamp'] = time.time()
        
        return signals
