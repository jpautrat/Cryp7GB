#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Feature Engineering for Crypto Trading Bot

This module implements feature engineering functions for cryptocurrency trading.
"""

import numpy as np
import pandas as pd
import talib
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
    df['return'] = df['Close'].pct_change()
    df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))
    df['range'] = df['High'] - df['Low']
    df['price_change'] = df['Close'] - df['Open']

    # Moving averages
    df['ma_5'] = df['Close'].rolling(window=5).mean()
    df['ma_10'] = df['Close'].rolling(window=10).mean()
    df['ma_20'] = df['Close'].rolling(window=20).mean()
    df['ma_50'] = df['Close'].rolling(window=50).mean()
    df['ma_200'] = df['Close'].rolling(window=200).mean()

    # Exponential moving averages
    df['ema_5'] = df['Close'].ewm(span=5, adjust=False).mean()
    df['ema_10'] = df['Close'].ewm(span=10, adjust=False).mean()
    df['ema_20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['ema_50'] = df['Close'].ewm(span=50, adjust=False).mean()
    df['ema_200'] = df['Close'].ewm(span=200, adjust=False).mean()

    # Moving average crossovers
    df['ma_5_10_cross'] = np.where(df['ma_5'] > df['ma_10'], 1, 0)
    df['ma_10_20_cross'] = np.where(df['ma_10'] > df['ma_20'], 1, 0)
    df['ma_20_50_cross'] = np.where(df['ma_20'] > df['ma_50'], 1, 0)

    # Volatility indicators
    df['volatility_5'] = df['return'].rolling(window=5).std()
    df['volatility_10'] = df['return'].rolling(window=10).std()
    df['volatility_20'] = df['return'].rolling(window=20).std()

    # Volume features
    df['volume_change'] = df['Volume'].pct_change()
    df['volume_ma_5'] = df['Volume'].rolling(window=5).mean()
    df['volume_ma_10'] = df['Volume'].rolling(window=10).mean()

    # Price relative to moving averages
    df['price_ma_5_ratio'] = df['Close'] / df['ma_5']
    df['price_ma_10_ratio'] = df['Close'] / df['ma_10']
    df['price_ma_20_ratio'] = df['Close'] / df['ma_20']

    return df

def add_talib_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add technical indicators using TA-Lib.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        pd.DataFrame: DataFrame with TA-Lib indicators
    """
    # Make a copy to avoid modifying the original
    df = df.copy()

    try:
        # RSI
        df['rsi_14'] = talib.RSI(df['Close'], timeperiod=14)

        # MACD
        macd, macd_signal, macd_hist = talib.MACD(
            df['Close'],
            fastperiod=12,
            slowperiod=26,
            signalperiod=9
        )
        df['macd'] = macd
        df['macd_signal'] = macd_signal
        df['macd_hist'] = macd_hist

        # Bollinger Bands
        upper, middle, lower = talib.BBANDS(
            df['Close'],
            timeperiod=20,
            nbdevup=2,
            nbdevdn=2,
            matype=0
        )
        df['bb_upper'] = upper
        df['bb_middle'] = middle
        df['bb_lower'] = lower

        # Stochastic
        slowk, slowd = talib.STOCH(
            df['High'],
            df['Low'],
            df['Close'],
            fastk_period=5,
            slowk_period=3,
            slowk_matype=0,
            slowd_period=3,
            slowd_matype=0
        )
        df['stoch_k'] = slowk
        df['stoch_d'] = slowd

        # ADX
        df['adx'] = talib.ADX(df['High'], df['Low'], df['Close'], timeperiod=14)

        # CCI
        df['cci'] = talib.CCI(df['High'], df['Low'], df['Close'], timeperiod=14)

        # ATR
        df['atr'] = talib.ATR(df['High'], df['Low'], df['Close'], timeperiod=14)

        # OBV
        df['obv'] = talib.OBV(df['Close'], df['Volume'])

    except Exception as e:
        print(f"Error adding TA-Lib indicators: {e}")
        print("Continuing without TA-Lib indicators")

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
    df['momentum_1'] = df['Close'] - df['Close'].shift(1)
    df['momentum_5'] = df['Close'] - df['Close'].shift(5)
    df['momentum_10'] = df['Close'] - df['Close'].shift(10)

    # Rate of change
    df['roc_5'] = (df['Close'] / df['Close'].shift(5) - 1) * 100
    df['roc_10'] = (df['Close'] / df['Close'].shift(10) - 1) * 100
    df['roc_20'] = (df['Close'] / df['Close'].shift(20) - 1) * 100

    # Volatility ratio
    df['volatility_ratio_5_10'] = df['volatility_5'] / df['volatility_10']
    df['volatility_ratio_5_20'] = df['volatility_5'] / df['volatility_20']

    # Volume price trend
    df['vpt'] = df['Volume'] * ((df['Close'] - df['Close'].shift(1)) / df['Close'].shift(1))
    df['vpt'] = df['vpt'].cumsum()

    # Price volume trend
    df['pvt'] = (df['Close'] - df['Close'].shift(1)) / df['Close'].shift(1) * df['Volume']
    df['pvt'] = df['pvt'].cumsum()

    # Efficiency ratio
    df['efficiency_ratio_5'] = df['momentum_5'] / (df['High'].rolling(5).max() - df['Low'].rolling(5).min())
    df['efficiency_ratio_10'] = df['momentum_10'] / (df['High'].rolling(10).max() - df['Low'].rolling(10).min())

    # Z-score
    df['close_z_score_20'] = (df['Close'] - df['Close'].rolling(20).mean()) / df['Close'].rolling(20).std()
    df['volume_z_score_20'] = (df['Volume'] - df['Volume'].rolling(20).mean()) / df['Volume'].rolling(20).std()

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
    df['future_return'] = df['Close'].shift(-horizon) / df['Close'] - 1

    # Generate target (1 if future return > threshold, 0 otherwise)
    df['target'] = np.where(df['future_return'] > threshold, 1, 0)

    return df
