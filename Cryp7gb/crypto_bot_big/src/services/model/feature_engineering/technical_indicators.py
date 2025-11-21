"""
Technical Indicators for Institutional Crypto Trading System

This module implements technical indicators for feature engineering.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_moving_averages(
    data: pd.DataFrame,
    periods: List[int] = [5, 10, 20, 50, 100, 200],
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add moving averages to data.
    
    Args:
        data: Input data
        periods: List of periods for moving averages
        column: Column to calculate moving averages for
        
    Returns:
        pd.DataFrame: Data with moving averages
    """
    result = data.copy()
    
    for period in periods:
        result[f'ma_{period}'] = result[column].rolling(window=period).mean()
    
    return result

def add_exponential_moving_averages(
    data: pd.DataFrame,
    periods: List[int] = [5, 10, 20, 50, 100, 200],
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add exponential moving averages to data.
    
    Args:
        data: Input data
        periods: List of periods for exponential moving averages
        column: Column to calculate exponential moving averages for
        
    Returns:
        pd.DataFrame: Data with exponential moving averages
    """
    result = data.copy()
    
    for period in periods:
        result[f'ema_{period}'] = result[column].ewm(span=period, adjust=False).mean()
    
    return result

def add_rsi(
    data: pd.DataFrame,
    periods: List[int] = [14],
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add Relative Strength Index (RSI) to data.
    
    Args:
        data: Input data
        periods: List of periods for RSI
        column: Column to calculate RSI for
        
    Returns:
        pd.DataFrame: Data with RSI
    """
    result = data.copy()
    
    # Calculate price changes
    delta = result[column].diff()
    
    for period in periods:
        # Calculate gains and losses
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
        
        result[f'rsi_{period}'] = rsi
    
    return result

def add_macd(
    data: pd.DataFrame,
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add Moving Average Convergence Divergence (MACD) to data.
    
    Args:
        data: Input data
        fast_period: Fast period
        slow_period: Slow period
        signal_period: Signal period
        column: Column to calculate MACD for
        
    Returns:
        pd.DataFrame: Data with MACD
    """
    result = data.copy()
    
    # Calculate MACD components
    fast_ema = result[column].ewm(span=fast_period, adjust=False).mean()
    slow_ema = result[column].ewm(span=slow_period, adjust=False).mean()
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line
    
    # Add to result
    result['macd_line'] = macd_line
    result['macd_signal'] = signal_line
    result['macd_histogram'] = histogram
    
    return result

def add_bollinger_bands(
    data: pd.DataFrame,
    periods: List[int] = [20],
    num_std: float = 2.0,
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add Bollinger Bands to data.
    
    Args:
        data: Input data
        periods: List of periods for Bollinger Bands
        num_std: Number of standard deviations
        column: Column to calculate Bollinger Bands for
        
    Returns:
        pd.DataFrame: Data with Bollinger Bands
    """
    result = data.copy()
    
    for period in periods:
        # Calculate middle band (SMA)
        middle_band = result[column].rolling(window=period).mean()
        
        # Calculate standard deviation
        std = result[column].rolling(window=period).std()
        
        # Calculate upper and lower bands
        upper_band = middle_band + (std * num_std)
        lower_band = middle_band - (std * num_std)
        
        # Calculate bandwidth and %B
        bandwidth = (upper_band - lower_band) / middle_band
        percent_b = (result[column] - lower_band) / (upper_band - lower_band)
        
        # Add to result
        result[f'bb_middle_{period}'] = middle_band
        result[f'bb_upper_{period}'] = upper_band
        result[f'bb_lower_{period}'] = lower_band
        result[f'bb_bandwidth_{period}'] = bandwidth
        result[f'bb_percent_b_{period}'] = percent_b
    
    return result

def add_stochastic_oscillator(
    data: pd.DataFrame,
    k_period: int = 14,
    d_period: int = 3
) -> pd.DataFrame:
    """
    Add Stochastic Oscillator to data.
    
    Args:
        data: Input data
        k_period: K period
        d_period: D period
        
    Returns:
        pd.DataFrame: Data with Stochastic Oscillator
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low', 'close']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low, close) not found, skipping Stochastic Oscillator")
        return result
    
    # Calculate %K
    low_min = result['low'].rolling(window=k_period).min()
    high_max = result['high'].rolling(window=k_period).max()
    
    result['stoch_k'] = 100 * ((result['close'] - low_min) / (high_max - low_min))
    
    # Calculate %D
    result['stoch_d'] = result['stoch_k'].rolling(window=d_period).mean()
    
    return result

def add_atr(
    data: pd.DataFrame,
    period: int = 14
) -> pd.DataFrame:
    """
    Add Average True Range (ATR) to data.
    
    Args:
        data: Input data
        period: Period for ATR
        
    Returns:
        pd.DataFrame: Data with ATR
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low', 'close']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low, close) not found, skipping ATR")
        return result
    
    # Calculate True Range
    result['tr0'] = abs(result['high'] - result['low'])
    result['tr1'] = abs(result['high'] - result['close'].shift())
    result['tr2'] = abs(result['low'] - result['close'].shift())
    result['tr'] = result[['tr0', 'tr1', 'tr2']].max(axis=1)
    
    # Calculate ATR
    result['atr'] = result['tr'].rolling(window=period).mean()
    
    # Drop temporary columns
    result = result.drop(['tr0', 'tr1', 'tr2', 'tr'], axis=1)
    
    return result

def add_adx(
    data: pd.DataFrame,
    period: int = 14
) -> pd.DataFrame:
    """
    Add Average Directional Index (ADX) to data.
    
    Args:
        data: Input data
        period: Period for ADX
        
    Returns:
        pd.DataFrame: Data with ADX
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low', 'close']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low, close) not found, skipping ADX")
        return result
    
    # Calculate True Range
    result['tr0'] = abs(result['high'] - result['low'])
    result['tr1'] = abs(result['high'] - result['close'].shift())
    result['tr2'] = abs(result['low'] - result['close'].shift())
    result['tr'] = result[['tr0', 'tr1', 'tr2']].max(axis=1)
    
    # Calculate Directional Movement
    result['up_move'] = result['high'] - result['high'].shift()
    result['down_move'] = result['low'].shift() - result['low']
    
    result['plus_dm'] = np.where(
        (result['up_move'] > result['down_move']) & (result['up_move'] > 0),
        result['up_move'],
        0
    )
    
    result['minus_dm'] = np.where(
        (result['down_move'] > result['up_move']) & (result['down_move'] > 0),
        result['down_move'],
        0
    )
    
    # Calculate ATR
    result['atr'] = result['tr'].ewm(span=period, adjust=False).mean()
    
    # Calculate Directional Indicators
    result['plus_di'] = 100 * (result['plus_dm'].ewm(span=period, adjust=False).mean() / result['atr'])
    result['minus_di'] = 100 * (result['minus_dm'].ewm(span=period, adjust=False).mean() / result['atr'])
    
    # Calculate Directional Index
    result['dx'] = 100 * abs(result['plus_di'] - result['minus_di']) / (result['plus_di'] + result['minus_di'])
    
    # Calculate ADX
    result['adx'] = result['dx'].ewm(span=period, adjust=False).mean()
    
    # Drop temporary columns
    result = result.drop(['tr0', 'tr1', 'tr2', 'tr', 'up_move', 'down_move', 'plus_dm', 'minus_dm', 'dx'], axis=1)
    
    return result

def add_ichimoku(
    data: pd.DataFrame,
    tenkan_period: int = 9,
    kijun_period: int = 26,
    senkou_b_period: int = 52,
    displacement: int = 26
) -> pd.DataFrame:
    """
    Add Ichimoku Cloud to data.
    
    Args:
        data: Input data
        tenkan_period: Tenkan-sen (Conversion Line) period
        kijun_period: Kijun-sen (Base Line) period
        senkou_b_period: Senkou Span B period
        displacement: Displacement period
        
    Returns:
        pd.DataFrame: Data with Ichimoku Cloud
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low', 'close']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low, close) not found, skipping Ichimoku Cloud")
        return result
    
    # Calculate Tenkan-sen (Conversion Line)
    tenkan_high = result['high'].rolling(window=tenkan_period).max()
    tenkan_low = result['low'].rolling(window=tenkan_period).min()
    result['ichimoku_tenkan'] = (tenkan_high + tenkan_low) / 2
    
    # Calculate Kijun-sen (Base Line)
    kijun_high = result['high'].rolling(window=kijun_period).max()
    kijun_low = result['low'].rolling(window=kijun_period).min()
    result['ichimoku_kijun'] = (kijun_high + kijun_low) / 2
    
    # Calculate Senkou Span A (Leading Span A)
    result['ichimoku_senkou_a'] = ((result['ichimoku_tenkan'] + result['ichimoku_kijun']) / 2).shift(displacement)
    
    # Calculate Senkou Span B (Leading Span B)
    senkou_b_high = result['high'].rolling(window=senkou_b_period).max()
    senkou_b_low = result['low'].rolling(window=senkou_b_period).min()
    result['ichimoku_senkou_b'] = ((senkou_b_high + senkou_b_low) / 2).shift(displacement)
    
    # Calculate Chikou Span (Lagging Span)
    result['ichimoku_chikou'] = result['close'].shift(-displacement)
    
    return result

def add_obv(
    data: pd.DataFrame
) -> pd.DataFrame:
    """
    Add On-Balance Volume (OBV) to data.
    
    Args:
        data: Input data
        
    Returns:
        pd.DataFrame: Data with OBV
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['close', 'volume']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (close, volume) not found, skipping OBV")
        return result
    
    # Calculate OBV
    result['price_change'] = result['close'].diff()
    result['obv'] = np.nan
    
    # Initialize first OBV value
    result.loc[result.index[0], 'obv'] = result.loc[result.index[0], 'volume']
    
    # Calculate OBV for the rest of the data
    for i in range(1, len(result)):
        if result.loc[result.index[i], 'price_change'] > 0:
            result.loc[result.index[i], 'obv'] = result.loc[result.index[i-1], 'obv'] + result.loc[result.index[i], 'volume']
        elif result.loc[result.index[i], 'price_change'] < 0:
            result.loc[result.index[i], 'obv'] = result.loc[result.index[i-1], 'obv'] - result.loc[result.index[i], 'volume']
        else:
            result.loc[result.index[i], 'obv'] = result.loc[result.index[i-1], 'obv']
    
    # Drop temporary columns
    result = result.drop(['price_change'], axis=1)
    
    return result

def add_vwap(
    data: pd.DataFrame
) -> pd.DataFrame:
    """
    Add Volume-Weighted Average Price (VWAP) to data.
    
    Args:
        data: Input data
        
    Returns:
        pd.DataFrame: Data with VWAP
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low', 'close', 'volume']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low, close, volume) not found, skipping VWAP")
        return result
    
    # Calculate typical price
    result['typical_price'] = (result['high'] + result['low'] + result['close']) / 3
    
    # Calculate VWAP
    result['vwap_numerator'] = result['typical_price'] * result['volume']
    result['vwap_denominator'] = result['volume']
    
    # Calculate cumulative sum
    result['vwap_numerator_cumsum'] = result['vwap_numerator'].cumsum()
    result['vwap_denominator_cumsum'] = result['vwap_denominator'].cumsum()
    
    # Calculate VWAP
    result['vwap'] = result['vwap_numerator_cumsum'] / result['vwap_denominator_cumsum']
    
    # Drop temporary columns
    result = result.drop(['typical_price', 'vwap_numerator', 'vwap_denominator', 'vwap_numerator_cumsum', 'vwap_denominator_cumsum'], axis=1)
    
    return result

def add_price_channels(
    data: pd.DataFrame,
    periods: List[int] = [20]
) -> pd.DataFrame:
    """
    Add Price Channels to data.
    
    Args:
        data: Input data
        periods: List of periods for Price Channels
        
    Returns:
        pd.DataFrame: Data with Price Channels
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['high', 'low']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (high, low) not found, skipping Price Channels")
        return result
    
    for period in periods:
        # Calculate upper and lower channels
        result[f'upper_channel_{period}'] = result['high'].rolling(window=period).max()
        result[f'lower_channel_{period}'] = result['low'].rolling(window=period).min()
        
        # Calculate middle channel
        result[f'middle_channel_{period}'] = (result[f'upper_channel_{period}'] + result[f'lower_channel_{period}']) / 2
    
    return result

def add_all_indicators(
    data: pd.DataFrame,
    ma_periods: List[int] = [5, 10, 20, 50, 100, 200],
    ema_periods: List[int] = [5, 10, 20, 50, 100, 200],
    rsi_periods: List[int] = [14],
    bb_periods: List[int] = [20],
    price_channel_periods: List[int] = [20]
) -> pd.DataFrame:
    """
    Add all technical indicators to data.
    
    Args:
        data: Input data
        ma_periods: List of periods for moving averages
        ema_periods: List of periods for exponential moving averages
        rsi_periods: List of periods for RSI
        bb_periods: List of periods for Bollinger Bands
        price_channel_periods: List of periods for Price Channels
        
    Returns:
        pd.DataFrame: Data with all technical indicators
    """
    result = data.copy()
    
    # Add indicators
    result = add_moving_averages(result, periods=ma_periods)
    result = add_exponential_moving_averages(result, periods=ema_periods)
    result = add_rsi(result, periods=rsi_periods)
    result = add_macd(result)
    result = add_bollinger_bands(result, periods=bb_periods)
    result = add_stochastic_oscillator(result)
    result = add_atr(result)
    result = add_adx(result)
    result = add_ichimoku(result)
    result = add_obv(result)
    result = add_vwap(result)
    result = add_price_channels(result, periods=price_channel_periods)
    
    return result
