"""
Feature Engineering Package for Institutional Crypto Trading System

This package provides feature engineering functionality for machine learning models.
"""

from .feature_engineering import FeatureEngineering
from .technical_indicators import (
    add_moving_averages,
    add_exponential_moving_averages,
    add_rsi,
    add_macd,
    add_bollinger_bands,
    add_stochastic_oscillator,
    add_atr,
    add_adx,
    add_ichimoku,
    add_obv,
    add_vwap,
    add_price_channels,
    add_all_indicators
)
from .market_features import (
    add_volatility_features,
    add_volume_features,
    add_liquidity_features,
    add_market_regime_features,
    add_correlation_features,
    add_order_book_features,
    add_funding_rate_features,
    add_sentiment_features,
    add_on_chain_features,
    add_all_market_features
)
from .feature_selector import (
    correlation_selector,
    variance_selector,
    mutual_info_selector,
    recursive_feature_elimination,
    select_features,
    feature_importance
)

__all__ = [
    'FeatureEngineering',
    # Technical indicators
    'add_moving_averages',
    'add_exponential_moving_averages',
    'add_rsi',
    'add_macd',
    'add_bollinger_bands',
    'add_stochastic_oscillator',
    'add_atr',
    'add_adx',
    'add_ichimoku',
    'add_obv',
    'add_vwap',
    'add_price_channels',
    'add_all_indicators',
    # Market features
    'add_volatility_features',
    'add_volume_features',
    'add_liquidity_features',
    'add_market_regime_features',
    'add_correlation_features',
    'add_order_book_features',
    'add_funding_rate_features',
    'add_sentiment_features',
    'add_on_chain_features',
    'add_all_market_features',
    # Feature selection
    'correlation_selector',
    'variance_selector',
    'mutual_info_selector',
    'recursive_feature_elimination',
    'select_features',
    'feature_importance'
]
