#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Feature Engineering for Crypto Trading Bot (No TA-Lib Version)

This module implements feature engineering functions for cryptocurrency trading
without requiring the TA-Lib library.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple

def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add technical indicators to the DataFrame.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        pd.DataFrame: DataFrame with technical indicators
    """
    # Make a copy to avoid modifying the original
    df = df.copy()

    # Basic price features
    df['return'] = df['close'].pct_change()
    df['log_return'] = np.log(df['close'] / df['close'].shift(1))
    df['range'] = df['high'] - df['low']
    df['price_change'] = df['close'] - df['open']

    # Moving averages
    df['ma_5'] = df['close'].rolling(window=5).mean()
    df['ma_10'] = df['close'].rolling(window=10).mean()
    df['ma_20'] = df['close'].rolling(window=20).mean()
    df['ma_50'] = df['close'].rolling(window=50).mean()
    df['ma_200'] = df['close'].rolling(window=200).mean()

    # Exponential moving averages
    df['ema_5'] = df['close'].ewm(span=5, adjust=False).mean()
    df['ema_10'] = df['close'].ewm(span=10, adjust=False).mean()
    df['ema_20'] = df['close'].ewm(span=20, adjust=False).mean()
    df['ema_50'] = df['close'].ewm(span=50, adjust=False).mean()
    df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()

    # Moving average crossovers
    df['ma_5_10_cross'] = np.where(df['ma_5'] > df['ma_10'], 1, 0)
    df['ma_10_20_cross'] = np.where(df['ma_10'] > df['ma_20'], 1, 0)
    df['ma_20_50_cross'] = np.where(df['ma_20'] > df['ma_50'], 1, 0)

    # Volatility indicators
    df['volatility_5'] = df['return'].rolling(window=5).std()
    df['volatility_10'] = df['return'].rolling(window=10).std()
    df['volatility_20'] = df['return'].rolling(window=20).std()

    # Volume features
    df['volume_change'] = df['volume'].pct_change()
    df['volume_ma_5'] = df['volume'].rolling(window=5).mean()
    df['volume_ma_10'] = df['volume'].rolling(window=10).mean()

    # Price relative to moving averages
    df['price_ma_5_ratio'] = df['close'] / df['ma_5']
    df['price_ma_10_ratio'] = df['close'] / df['ma_10']
    df['price_ma_20_ratio'] = df['close'] / df['ma_20']

    return df

def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI) without TA-Lib.

    Args:
        prices: Price series
        period: RSI period

    Returns:
        pd.Series: RSI values
    """
    # Calculate price changes
    delta = prices.diff()

    # Separate gains and losses
    gain = delta.copy()
    loss = delta.copy()
    gain[gain < 0] = 0
    loss[loss > 0] = 0
    loss = abs(loss)

    # Calculate average gain and loss
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()

    # Calculate RS and RSI
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    return rsi

def calculate_bollinger_bands(prices: pd.Series, period: int = 20, num_std: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Bollinger Bands without TA-Lib.

    Args:
        prices: Price series
        period: Moving average period
        num_std: Number of standard deviations

    Returns:
        Tuple[pd.Series, pd.Series, pd.Series]: Upper band, middle band, lower band
    """
    # Calculate middle band (simple moving average)
    middle_band = prices.rolling(window=period).mean()

    # Calculate standard deviation
    std = prices.rolling(window=period).std()

    # Calculate upper and lower bands
    upper_band = middle_band + (std * num_std)
    lower_band = middle_band - (std * num_std)

    return upper_band, middle_band, lower_band

def calculate_macd(prices: pd.Series, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Moving Average Convergence Divergence (MACD) without TA-Lib.

    Args:
        prices: Price series
        fast_period: Fast EMA period
        slow_period: Slow EMA period
        signal_period: Signal EMA period

    Returns:
        Tuple[pd.Series, pd.Series, pd.Series]: MACD line, signal line, histogram
    """
    # Calculate fast and slow EMAs
    ema_fast = prices.ewm(span=fast_period, adjust=False).mean()
    ema_slow = prices.ewm(span=slow_period, adjust=False).mean()

    # Calculate MACD line
    macd_line = ema_fast - ema_slow

    # Calculate signal line
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()

    # Calculate histogram
    histogram = macd_line - signal_line

    return macd_line, signal_line, histogram

def add_custom_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add custom technical indicators without TA-Lib.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        pd.DataFrame: DataFrame with custom indicators
    """
    # Make a copy to avoid modifying the original
    df = df.copy()

    # RSI
    df['rsi_14'] = calculate_rsi(df['close'], period=14)

    # MACD
    macd, macd_signal, macd_hist = calculate_macd(
        df['close'],
        fast_period=12,
        slow_period=26,
        signal_period=9
    )
    df['macd'] = macd
    df['macd_signal'] = macd_signal
    df['macd_hist'] = macd_hist

    # Bollinger Bands
    bb_upper, bb_middle, bb_lower = calculate_bollinger_bands(
        df['close'],
        period=20,
        num_std=2.0
    )
    df['bb_upper'] = bb_upper
    df['bb_middle'] = bb_middle
    df['bb_lower'] = bb_lower

    # Stochastic Oscillator
    low_min = df['low'].rolling(window=14).min()
    high_max = df['high'].rolling(window=14).max()

    # %K
    df['stoch_k'] = 100 * ((df['close'] - low_min) / (high_max - low_min))

    # %D (3-day SMA of %K)
    df['stoch_d'] = df['stoch_k'].rolling(window=3).mean()

    # Average True Range (ATR)
    tr1 = df['high'] - df['low']
    tr2 = abs(df['high'] - df['close'].shift(1))
    tr3 = abs(df['low'] - df['close'].shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['atr'] = tr.rolling(window=14).mean()

    # On-Balance Volume (OBV)
    df['obv'] = (np.sign(df['close'].diff()) * df['volume']).fillna(0).cumsum()

    return df

def add_advanced_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add advanced features to the DataFrame.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        pd.DataFrame: DataFrame with advanced features
    """
    # Make a copy to avoid modifying the original
    df = df.copy()

    # Price momentum
    df['momentum_1'] = df['close'] - df['close'].shift(1)
    df['momentum_5'] = df['close'] - df['close'].shift(5)
    df['momentum_10'] = df['close'] - df['close'].shift(10)

    # Rate of change
    df['roc_5'] = (df['close'] / df['close'].shift(5) - 1) * 100
    df['roc_10'] = (df['close'] / df['close'].shift(10) - 1) * 100
    df['roc_20'] = (df['close'] / df['close'].shift(20) - 1) * 100

    # Volatility ratio
    df['volatility_ratio_5_10'] = df['volatility_5'] / df['volatility_10']
    df['volatility_ratio_5_20'] = df['volatility_5'] / df['volatility_20']

    # Volume price trend
    df['vpt'] = df['volume'] * ((df['close'] - df['close'].shift(1)) / df['close'].shift(1))
    df['vpt'] = df['vpt'].cumsum()

    # Price volume trend
    df['pvt'] = (df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['volume']
    df['pvt'] = df['pvt'].cumsum()

    # Efficiency ratio
    df['efficiency_ratio_5'] = df['momentum_5'] / (df['high'].rolling(5).max() - df['low'].rolling(5).min())
    df['efficiency_ratio_10'] = df['momentum_10'] / (df['high'].rolling(10).max() - df['low'].rolling(10).min())

    # Z-score
    df['close_z_score_20'] = (df['close'] - df['close'].rolling(20).mean()) / df['close'].rolling(20).std()
    df['volume_z_score_20'] = (df['volume'] - df['volume'].rolling(20).mean()) / df['volume'].rolling(20).std()

    return df

def prepare_features_for_models(df: pd.DataFrame) -> Dict[str, np.ndarray]:
    """
    Prepare features for different model types.

    Args:
        df: DataFrame with features

    Returns:
        Dict[str, np.ndarray]: Dictionary of feature arrays for different model types
    """
    # Drop rows with NaN values
    df = df.dropna()

    # Ensure we have all required columns, add zeros if missing
    required_columns = ['return', 'ma_5', 'ma_10', 'ma_20', 'volatility_5',
                       'rsi_14', 'macd', 'macd_hist', 'bb_upper', 'bb_lower']

    for col in required_columns:
        if col not in df.columns:
            df[col] = 0.0

    # Basic features for sklearn models
    sklearn_features = df[required_columns].values

    # Sequence features for LSTM/Transformer models (last 60 candles)
    seq_length = 60
    sequence_features = []

    # Ensure we have all required sequence columns
    seq_columns = ['close', 'volume', 'return', 'ma_5', 'ma_10', 'rsi_14', 'macd', 'bb_upper', 'bb_lower']

    # Normalize column names (handle both uppercase and lowercase)
    df_cols = df.columns.str.lower()
    df_norm = df.copy()
    df_norm.columns = df_cols

    # Add missing columns with zeros
    for col in seq_columns:
        if col not in df_cols:
            df_norm[col] = 0.0

    # Make sure we have enough data
    if len(df_norm) >= seq_length:
        for i in range(len(df_norm) - seq_length + 1):
            sequence_features.append(df_norm[seq_columns].values[i:i+seq_length])

        sequence_features = np.array(sequence_features)
    else:
        # Create a dummy sequence with the right shape if we don't have enough data
        # This ensures we always have at least one sequence to feed to the model
        dummy_seq = np.zeros((1, seq_length, len(seq_columns)))
        sequence_features = dummy_seq

    # Ensure we have at least one batch for each model type
    if len(sklearn_features) == 0:
        sklearn_features = np.zeros((1, len(required_columns)))

    # Make sure the data is in float32 format for PyTorch
    sklearn_features = sklearn_features.astype(np.float32)
    sequence_features = sequence_features.astype(np.float32)

    return {
        "sklearn": sklearn_features,
        "keras": sequence_features,
        "pytorch": sequence_features
    }

def generate_target(df: pd.DataFrame, horizon: int = 1, threshold: float = 0.0) -> pd.DataFrame:
    """
    Generate target variable for prediction.

    Args:
        df: DataFrame with features
        horizon: Prediction horizon in candles
        threshold: Price change threshold for positive signal

    Returns:
        pd.DataFrame: DataFrame with target variable
    """
    # Make a copy to avoid modifying the original
    df = df.copy()

    # Calculate future return
    df['future_return'] = df['close'].shift(-horizon) / df['close'] - 1

    # Generate target (1 if future return > threshold, 0 otherwise)
    df['target'] = np.where(df['future_return'] > threshold, 1, 0)

    return df
