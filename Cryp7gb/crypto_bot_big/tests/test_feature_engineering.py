"""
Unit Tests for Feature Engineering Components

This module contains unit tests for the feature engineering components.
"""

import unittest
import pandas as pd
import numpy as np
import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.model.feature_engineering import (
    # Feature engineering
    FeatureEngineering,
    # Technical indicators
    add_moving_averages,
    add_rsi,
    add_macd,
    add_bollinger_bands,
    # Market features
    add_volatility_features,
    add_volume_features,
    # Feature selection
    select_features,
    feature_importance
)

class TestFeatureEngineering(unittest.TestCase):
    """Test cases for feature engineering components."""
    
    def setUp(self):
        """Set up test data."""
        # Create sample data
        np.random.seed(42)
        dates = pd.date_range(start='2020-01-01', periods=100, freq='D')
        
        # Create price data with random walk
        price = 100.0
        prices = [price]
        
        for _ in range(1, len(dates)):
            change_percent = np.random.normal(0, 0.02)
            price = price * (1 + change_percent)
            prices.append(price)
        
        # Create DataFrame
        self.data = pd.DataFrame({
            'timestamp': dates,
            'open': prices,
            'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'close': [p * (1 + np.random.normal(0, 0.005)) for p in prices],
            'volume': [abs(np.random.normal(1000, 500)) for _ in prices]
        })
        
        self.data = self.data.set_index('timestamp')
    
    def test_add_moving_averages(self):
        """Test add_moving_averages function."""
        # Add moving averages
        result = add_moving_averages(self.data, periods=[5, 10])
        
        # Check if moving averages were added
        self.assertIn('ma_5', result.columns)
        self.assertIn('ma_10', result.columns)
        
        # Check if moving averages are correct
        self.assertAlmostEqual(
            result['ma_5'].iloc[10],
            self.data['close'].iloc[6:11].mean(),
            places=6
        )
    
    def test_add_rsi(self):
        """Test add_rsi function."""
        # Add RSI
        result = add_rsi(self.data)
        
        # Check if RSI was added
        self.assertIn('rsi_14', result.columns)
        
        # Check if RSI is within range
        self.assertTrue(all(0 <= x <= 100 for x in result['rsi_14'].dropna()))
    
    def test_add_macd(self):
        """Test add_macd function."""
        # Add MACD
        result = add_macd(self.data)
        
        # Check if MACD components were added
        self.assertIn('macd_line', result.columns)
        self.assertIn('macd_signal', result.columns)
        self.assertIn('macd_histogram', result.columns)
    
    def test_add_bollinger_bands(self):
        """Test add_bollinger_bands function."""
        # Add Bollinger Bands
        result = add_bollinger_bands(self.data)
        
        # Check if Bollinger Bands were added
        self.assertIn('bb_middle_20', result.columns)
        self.assertIn('bb_upper_20', result.columns)
        self.assertIn('bb_lower_20', result.columns)
        
        # Check if upper band is greater than middle band
        self.assertTrue(all(result['bb_upper_20'].dropna() >= result['bb_middle_20'].dropna()))
        
        # Check if lower band is less than middle band
        self.assertTrue(all(result['bb_lower_20'].dropna() <= result['bb_middle_20'].dropna()))
    
    def test_add_volatility_features(self):
        """Test add_volatility_features function."""
        # Add volatility features
        result = add_volatility_features(self.data)
        
        # Check if volatility features were added
        self.assertIn('volatility_5', result.columns)
        self.assertIn('volatility_10', result.columns)
        self.assertIn('volatility_20', result.columns)
        self.assertIn('volatility_50', result.columns)
        
        # Check if volatility is non-negative
        self.assertTrue(all(result['volatility_20'].dropna() >= 0))
    
    def test_add_volume_features(self):
        """Test add_volume_features function."""
        # Add volume features
        result = add_volume_features(self.data)
        
        # Check if volume features were added
        self.assertIn('volume_change', result.columns)
        self.assertIn('volume_ma_5', result.columns)
        self.assertIn('volume_ma_10', result.columns)
        self.assertIn('volume_ratio_5', result.columns)
    
    def test_select_features(self):
        """Test select_features function."""
        # Add features
        data_with_features = add_moving_averages(self.data)
        data_with_features = add_rsi(data_with_features)
        data_with_features = add_macd(data_with_features)
        
        # Add target
        data_with_features['target'] = data_with_features['close'].shift(-1)
        data_with_features = data_with_features.dropna()
        
        # Select features
        result = select_features(
            data=data_with_features,
            target='target',
            method='correlation',
            threshold=0.0  # Set to 0 to ensure some features are selected
        )
        
        # Check if features were selected
        self.assertGreater(len(result.columns), 0)
    
    def test_feature_importance(self):
        """Test feature_importance function."""
        # Add features
        data_with_features = add_moving_averages(self.data)
        data_with_features = add_rsi(data_with_features)
        data_with_features = add_macd(data_with_features)
        
        # Add target
        data_with_features['target'] = data_with_features['close'].shift(-1)
        data_with_features = data_with_features.dropna()
        
        # Calculate feature importance
        importance = feature_importance(
            data=data_with_features,
            target='target',
            method='random_forest'
        )
        
        # Check if importance was calculated
        self.assertGreater(len(importance), 0)
        
        # Check if importance values sum to approximately 1
        self.assertAlmostEqual(sum(importance.values()), 1.0, places=6)
    
    def test_feature_engineering_class(self):
        """Test FeatureEngineering class."""
        # Create feature engineering instance
        fe = FeatureEngineering()
        
        # Register feature generators
        fe.register_feature_generator('moving_averages', add_moving_averages)
        fe.register_feature_generator('rsi', add_rsi)
        
        # Generate features
        result = fe.generate_features(
            data=self.data,
            generators=['moving_averages', 'rsi']
        )
        
        # Check if features were generated
        self.assertIn('ma_5', result.columns)
        self.assertIn('rsi_14', result.columns)
        
        # Test preprocessing
        preprocessed = fe.preprocess_data(
            data=result,
            preprocessing_steps=['remove_na', 'normalize']
        )
        
        # Check if preprocessing was applied
        self.assertEqual(preprocessed.isna().sum().sum(), 0)
        
        # Test sequence creation
        X, y = fe.create_sequences(
            data=preprocessed,
            sequence_length=5,
            target_column='close',
            prediction_horizon=1
        )
        
        # Check sequence shape
        self.assertEqual(X.shape[1], 5)  # sequence_length
        self.assertEqual(X.shape[2], len(preprocessed.columns) - 1)  # features
        
        # Test data splitting
        train, val, test = fe.split_data(
            data=preprocessed,
            train_ratio=0.7,
            val_ratio=0.15,
            test_ratio=0.15
        )
        
        # Check split sizes
        self.assertAlmostEqual(len(train) / len(preprocessed), 0.7, places=1)
        self.assertAlmostEqual(len(val) / len(preprocessed), 0.15, places=1)
        self.assertAlmostEqual(len(test) / len(preprocessed), 0.15, places=1)

if __name__ == '__main__':
    unittest.main()
