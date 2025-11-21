"""
Feature Engineering Example for Institutional Crypto Trading System

This script demonstrates how to use the feature engineering components.
"""

import asyncio
import logging
import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.model.feature_engineering import (
    # Feature engineering
    FeatureEngineering,
    # Technical indicators
    add_moving_averages,
    add_exponential_moving_averages,
    add_rsi,
    add_macd,
    add_bollinger_bands,
    add_all_indicators,
    # Market features
    add_volatility_features,
    add_volume_features,
    add_market_regime_features,
    add_all_market_features,
    # Feature selection
    select_features,
    feature_importance
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_sample_data():
    """Load sample cryptocurrency data."""
    # Create sample data if file doesn't exist
    if not os.path.exists('data/sample_btc_data.csv'):
        # Create directory if it doesn't exist
        os.makedirs('data', exist_ok=True)
        
        # Generate sample data
        logger.info("Generating sample data...")
        
        # Create date range
        start_date = datetime(2020, 1, 1)
        end_date = datetime(2023, 1, 1)
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # Create price data with random walk
        np.random.seed(42)
        price = 7000.0
        prices = [price]
        
        for _ in range(1, len(date_range)):
            change_percent = np.random.normal(0, 0.02)
            price = price * (1 + change_percent)
            prices.append(price)
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': date_range,
            'open': prices,
            'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'close': [p * (1 + np.random.normal(0, 0.005)) for p in prices],
            'volume': [abs(np.random.normal(1000, 500)) * (1 + abs(np.random.normal(0, 0.1))) for _ in prices]
        })
        
        # Save to CSV
        df.to_csv('data/sample_btc_data.csv', index=False)
        logger.info("Sample data saved to data/sample_btc_data.csv")
    
    # Load data
    logger.info("Loading sample data...")
    df = pd.read_csv('data/sample_btc_data.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.set_index('timestamp')
    
    return df

def demonstrate_technical_indicators(data):
    """Demonstrate technical indicators."""
    logger.info("Demonstrating technical indicators...")
    
    # Add moving averages
    data_with_ma = add_moving_averages(data, periods=[5, 20, 50])
    
    # Add RSI
    data_with_rsi = add_rsi(data_with_ma)
    
    # Add MACD
    data_with_macd = add_macd(data_with_rsi)
    
    # Add Bollinger Bands
    data_with_bb = add_bollinger_bands(data_with_macd)
    
    # Plot indicators
    plt.figure(figsize=(12, 10))
    
    # Plot price and moving averages
    ax1 = plt.subplot(3, 1, 1)
    ax1.plot(data_with_bb.index, data_with_bb['close'], label='Close')
    ax1.plot(data_with_bb.index, data_with_bb['ma_5'], label='MA 5')
    ax1.plot(data_with_bb.index, data_with_bb['ma_20'], label='MA 20')
    ax1.plot(data_with_bb.index, data_with_bb['ma_50'], label='MA 50')
    ax1.plot(data_with_bb.index, data_with_bb['bb_upper_20'], 'g--', label='BB Upper')
    ax1.plot(data_with_bb.index, data_with_bb['bb_lower_20'], 'r--', label='BB Lower')
    ax1.set_title('Price and Moving Averages')
    ax1.legend()
    
    # Plot RSI
    ax2 = plt.subplot(3, 1, 2)
    ax2.plot(data_with_bb.index, data_with_bb['rsi_14'])
    ax2.axhline(y=70, color='r', linestyle='--')
    ax2.axhline(y=30, color='g', linestyle='--')
    ax2.set_title('RSI (14)')
    
    # Plot MACD
    ax3 = plt.subplot(3, 1, 3)
    ax3.plot(data_with_bb.index, data_with_bb['macd_line'], label='MACD Line')
    ax3.plot(data_with_bb.index, data_with_bb['macd_signal'], label='Signal Line')
    ax3.bar(data_with_bb.index, data_with_bb['macd_histogram'], label='Histogram')
    ax3.set_title('MACD')
    ax3.legend()
    
    plt.tight_layout()
    plt.savefig('data/technical_indicators.png')
    logger.info("Technical indicators plot saved to data/technical_indicators.png")
    
    return data_with_bb

def demonstrate_market_features(data):
    """Demonstrate market features."""
    logger.info("Demonstrating market features...")
    
    # Add volatility features
    data_with_vol = add_volatility_features(data)
    
    # Add volume features
    data_with_vol_volume = add_volume_features(data_with_vol)
    
    # Add market regime features
    data_with_market = add_market_regime_features(data_with_vol_volume)
    
    # Plot features
    plt.figure(figsize=(12, 10))
    
    # Plot price
    ax1 = plt.subplot(3, 1, 1)
    ax1.plot(data_with_market.index, data_with_market['close'])
    ax1.set_title('Price')
    
    # Plot volatility
    ax2 = plt.subplot(3, 1, 2)
    ax2.plot(data_with_market.index, data_with_market['volatility_20'], label='Volatility (20)')
    ax2.set_title('Volatility (20-day)')
    
    # Plot volume and volume MA
    ax3 = plt.subplot(3, 1, 3)
    ax3.bar(data_with_market.index, data_with_market['volume'], alpha=0.5, label='Volume')
    ax3.plot(data_with_market.index, data_with_market['volume_ma_20'], 'r', label='Volume MA (20)')
    ax3.set_title('Volume and Volume MA')
    ax3.legend()
    
    plt.tight_layout()
    plt.savefig('data/market_features.png')
    logger.info("Market features plot saved to data/market_features.png")
    
    return data_with_market

def demonstrate_feature_selection(data):
    """Demonstrate feature selection."""
    logger.info("Demonstrating feature selection...")
    
    # Add all indicators and features
    data_with_features = add_all_indicators(data)
    
    # Define target (next day's return)
    data_with_features['target_return'] = data_with_features['close'].pct_change(1).shift(-1)
    
    # Drop NaN values
    data_with_features = data_with_features.dropna()
    
    # Select features using correlation
    selected_data = select_features(
        data=data_with_features,
        target='target_return',
        method='correlation',
        threshold=0.05
    )
    
    logger.info(f"Selected {len(selected_data.columns)} features using correlation selector")
    logger.info(f"Selected features: {selected_data.columns.tolist()}")
    
    # Calculate feature importance
    importance = feature_importance(
        data=data_with_features,
        target='target_return',
        method='random_forest'
    )
    
    # Plot feature importance
    plt.figure(figsize=(12, 8))
    
    # Get top 20 features
    top_features = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True)[:20])
    
    plt.barh(list(top_features.keys()), list(top_features.values()))
    plt.xlabel('Importance')
    plt.title('Feature Importance (Top 20)')
    plt.tight_layout()
    plt.savefig('data/feature_importance.png')
    logger.info("Feature importance plot saved to data/feature_importance.png")
    
    return selected_data, importance

def demonstrate_feature_engineering_class(data):
    """Demonstrate the FeatureEngineering class."""
    logger.info("Demonstrating FeatureEngineering class...")
    
    # Create feature engineering instance
    fe = FeatureEngineering()
    
    # Register feature generators
    fe.register_feature_generator('moving_averages', add_moving_averages)
    fe.register_feature_generator('rsi', add_rsi)
    fe.register_feature_generator('macd', add_macd)
    fe.register_feature_generator('bollinger_bands', add_bollinger_bands)
    fe.register_feature_generator('volatility', add_volatility_features)
    fe.register_feature_generator('volume', add_volume_features)
    
    # Generate features
    data_with_features = fe.generate_features(
        data=data,
        generators=['moving_averages', 'rsi', 'macd', 'bollinger_bands', 'volatility', 'volume'],
        params={
            'moving_averages': {'periods': [5, 10, 20, 50]},
            'rsi': {'periods': [14]},
            'bollinger_bands': {'periods': [20]}
        }
    )
    
    logger.info(f"Generated {len(data_with_features.columns) - len(data.columns)} features")
    
    # Preprocess data
    preprocessed_data = fe.preprocess_data(
        data=data_with_features,
        preprocessing_steps=['remove_na', 'normalize'],
        params={
            'normalize': {
                'method': 'zscore',
                'columns': ['close', 'volume', 'rsi_14', 'macd_line', 'macd_signal']
            }
        }
    )
    
    logger.info("Data preprocessed")
    
    # Create sequences for time series models
    X, y = fe.create_sequences(
        data=preprocessed_data,
        sequence_length=10,
        target_column='close',
        prediction_horizon=1
    )
    
    logger.info(f"Created sequences with shape X: {X.shape}, y: {y.shape}")
    
    # Split data
    train_data, val_data, test_data = fe.split_data(
        data=preprocessed_data,
        train_ratio=0.7,
        val_ratio=0.15,
        test_ratio=0.15,
        time_based=True
    )
    
    logger.info(f"Split data into train: {len(train_data)}, val: {len(val_data)}, test: {len(test_data)}")
    
    return data_with_features, preprocessed_data, (X, y), (train_data, val_data, test_data)

def main():
    """Main function."""
    # Load sample data
    data = load_sample_data()
    logger.info(f"Loaded {len(data)} rows of sample data")
    
    # Demonstrate technical indicators
    data_with_indicators = demonstrate_technical_indicators(data)
    
    # Demonstrate market features
    data_with_market = demonstrate_market_features(data)
    
    # Demonstrate feature selection
    selected_data, importance = demonstrate_feature_selection(data)
    
    # Demonstrate feature engineering class
    data_with_features, preprocessed_data, sequences, split_data = demonstrate_feature_engineering_class(data)
    
    logger.info("Feature engineering example completed")

if __name__ == "__main__":
    main()
