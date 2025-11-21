"""
Market Features for Institutional Crypto Trading System

This module implements market-specific features for cryptocurrency trading.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_volatility_features(
    data: pd.DataFrame,
    windows: List[int] = [5, 10, 20, 50],
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add volatility features to data.
    
    Args:
        data: Input data
        windows: List of window sizes for volatility calculation
        column: Column to calculate volatility for
        
    Returns:
        pd.DataFrame: Data with volatility features
    """
    result = data.copy()
    
    # Calculate returns
    result[f'{column}_return'] = result[column].pct_change()
    
    # Calculate volatility for different windows
    for window in windows:
        # Standard deviation of returns
        result[f'volatility_{window}'] = result[f'{column}_return'].rolling(window=window).std()
        
        # Parkinson volatility (uses high-low range)
        if 'high' in result.columns and 'low' in result.columns:
            result[f'parkinson_volatility_{window}'] = (
                np.sqrt(1 / (4 * np.log(2))) * 
                np.sqrt(
                    (np.log(result['high'] / result['low']) ** 2).rolling(window=window).mean()
                )
            )
        
        # Garman-Klass volatility (uses OHLC)
        if all(col in result.columns for col in ['open', 'high', 'low', 'close']):
            result[f'garman_klass_volatility_{window}'] = np.sqrt(
                (0.5 * np.log(result['high'] / result['low']) ** 2 -
                 (2 * np.log(2) - 1) * np.log(result['close'] / result['open']) ** 2
                ).rolling(window=window).mean()
            )
    
    return result

def add_volume_features(
    data: pd.DataFrame,
    windows: List[int] = [5, 10, 20, 50]
) -> pd.DataFrame:
    """
    Add volume-based features to data.
    
    Args:
        data: Input data
        windows: List of window sizes for volume features
        
    Returns:
        pd.DataFrame: Data with volume features
    """
    result = data.copy()
    
    # Check if volume column exists
    if 'volume' not in result.columns:
        logger.warning("Volume column not found, skipping volume features")
        return result
    
    # Calculate volume change
    result['volume_change'] = result['volume'].pct_change()
    
    # Calculate volume moving averages
    for window in windows:
        result[f'volume_ma_{window}'] = result['volume'].rolling(window=window).mean()
        
        # Volume relative to moving average
        result[f'volume_ratio_{window}'] = result['volume'] / result[f'volume_ma_{window}']
    
    # Calculate up/down volume
    if 'close' in result.columns:
        result['price_change'] = result['close'].diff()
        result['up_volume'] = np.where(result['price_change'] > 0, result['volume'], 0)
        result['down_volume'] = np.where(result['price_change'] < 0, result['volume'], 0)
        
        # Calculate up/down volume ratio
        for window in windows:
            result[f'up_volume_ma_{window}'] = result['up_volume'].rolling(window=window).mean()
            result[f'down_volume_ma_{window}'] = result['down_volume'].rolling(window=window).mean()
            result[f'volume_ratio_ud_{window}'] = result[f'up_volume_ma_{window}'] / result[f'down_volume_ma_{window}']
    
    return result

def add_liquidity_features(
    data: pd.DataFrame,
    windows: List[int] = [5, 10, 20, 50]
) -> pd.DataFrame:
    """
    Add liquidity features to data.
    
    Args:
        data: Input data
        windows: List of window sizes for liquidity features
        
    Returns:
        pd.DataFrame: Data with liquidity features
    """
    result = data.copy()
    
    # Check if required columns exist
    required_columns = ['close', 'volume']
    if not all(col in result.columns for col in required_columns):
        logger.warning("Required columns (close, volume) not found, skipping liquidity features")
        return result
    
    # Calculate dollar volume (proxy for liquidity)
    result['dollar_volume'] = result['close'] * result['volume']
    
    # Calculate Amihud illiquidity
    result['return_abs'] = abs(result['close'].pct_change())
    
    for window in windows:
        # Amihud illiquidity (return / dollar volume)
        result[f'amihud_illiquidity_{window}'] = (
            result['return_abs'] / result['dollar_volume']
        ).rolling(window=window).mean()
        
        # Turnover ratio
        if 'market_cap' in result.columns:
            result[f'turnover_ratio_{window}'] = (
                result['volume'] / result['market_cap']
            ).rolling(window=window).mean()
    
    # Drop temporary columns
    result = result.drop(['return_abs'], axis=1)
    
    return result

def add_market_regime_features(
    data: pd.DataFrame,
    windows: List[int] = [20, 50, 100],
    column: str = 'close'
) -> pd.DataFrame:
    """
    Add market regime features to data.
    
    Args:
        data: Input data
        windows: List of window sizes for market regime features
        column: Column to calculate market regime features for
        
    Returns:
        pd.DataFrame: Data with market regime features
    """
    result = data.copy()
    
    # Calculate returns
    result[f'{column}_return'] = result[column].pct_change()
    
    for window in windows:
        # Calculate moving average
        result[f'ma_{window}'] = result[column].rolling(window=window).mean()
        
        # Calculate trend strength (distance from MA normalized by volatility)
        result[f'trend_strength_{window}'] = (
            (result[column] - result[f'ma_{window}']) / 
            result[f'{column}_return'].rolling(window=window).std()
        )
        
        # Calculate trend direction
        result[f'above_ma_{window}'] = np.where(result[column] > result[f'ma_{window}'], 1, 0)
        
        # Calculate trend persistence (percentage of time above MA)
        result[f'trend_persistence_{window}'] = (
            result[f'above_ma_{window}'].rolling(window=window).mean()
        )
        
        # Calculate volatility regime
        vol = result[f'{column}_return'].rolling(window=window).std()
        result[f'volatility_regime_{window}'] = (
            (vol - vol.rolling(window=window*2).mean()) / 
            vol.rolling(window=window*2).std()
        )
    
    return result

def add_correlation_features(
    data: pd.DataFrame,
    reference_data: pd.DataFrame,
    windows: List[int] = [20, 50, 100],
    column: str = 'close',
    reference_column: str = 'close'
) -> pd.DataFrame:
    """
    Add correlation features to data.
    
    Args:
        data: Input data
        reference_data: Reference data (e.g., BTC for altcoins, S&P 500 for BTC)
        windows: List of window sizes for correlation features
        column: Column to calculate correlation features for
        reference_column: Column in reference data to calculate correlation with
        
    Returns:
        pd.DataFrame: Data with correlation features
    """
    result = data.copy()
    
    # Calculate returns
    result[f'{column}_return'] = result[column].pct_change()
    
    # Check if reference data has the same index
    if not reference_data.index.equals(result.index):
        logger.warning("Reference data index does not match input data index, reindexing...")
        reference_data = reference_data.reindex(result.index, method='ffill')
    
    # Calculate reference returns
    reference_returns = reference_data[reference_column].pct_change()
    result['reference_return'] = reference_returns
    
    for window in windows:
        # Calculate rolling correlation
        result[f'correlation_{window}'] = (
            result[f'{column}_return'].rolling(window=window)
            .corr(result['reference_return'])
        )
        
        # Calculate beta (market sensitivity)
        cov = (
            result[f'{column}_return'].rolling(window=window)
            .cov(result['reference_return'])
        )
        var = result['reference_return'].rolling(window=window).var()
        result[f'beta_{window}'] = cov / var
    
    # Drop temporary columns
    result = result.drop(['reference_return'], axis=1)
    
    return result

def add_order_book_features(
    data: pd.DataFrame,
    order_book_data: pd.DataFrame
) -> pd.DataFrame:
    """
    Add order book features to data.
    
    Args:
        data: Input data
        order_book_data: Order book data with bid/ask information
        
    Returns:
        pd.DataFrame: Data with order book features
    """
    result = data.copy()
    
    # Check if order book data has the same index
    if not order_book_data.index.equals(result.index):
        logger.warning("Order book data index does not match input data index, reindexing...")
        order_book_data = order_book_data.reindex(result.index, method='ffill')
    
    # Check if required columns exist in order book data
    required_columns = ['bid_price', 'ask_price', 'bid_size', 'ask_size']
    if not all(col in order_book_data.columns for col in required_columns):
        logger.warning("Required columns not found in order book data, skipping order book features")
        return result
    
    # Add order book features
    result['bid_price'] = order_book_data['bid_price']
    result['ask_price'] = order_book_data['ask_price']
    result['bid_size'] = order_book_data['bid_size']
    result['ask_size'] = order_book_data['ask_size']
    
    # Calculate spread
    result['spread'] = result['ask_price'] - result['bid_price']
    result['spread_pct'] = result['spread'] / result['bid_price']
    
    # Calculate bid-ask imbalance
    result['bid_ask_imbalance'] = (result['bid_size'] - result['ask_size']) / (result['bid_size'] + result['ask_size'])
    
    # Calculate mid price
    result['mid_price'] = (result['bid_price'] + result['ask_price']) / 2
    
    # Calculate micro price (size-weighted mid price)
    result['micro_price'] = (
        (result['bid_price'] * result['ask_size'] + result['ask_price'] * result['bid_size']) / 
        (result['bid_size'] + result['ask_size'])
    )
    
    return result

def add_funding_rate_features(
    data: pd.DataFrame,
    funding_data: pd.DataFrame,
    windows: List[int] = [8, 24, 72]  # 8 hours, 24 hours, 72 hours
) -> pd.DataFrame:
    """
    Add funding rate features to data.
    
    Args:
        data: Input data
        funding_data: Funding rate data
        windows: List of window sizes for funding rate features
        
    Returns:
        pd.DataFrame: Data with funding rate features
    """
    result = data.copy()
    
    # Check if funding data has the same index
    if not funding_data.index.equals(result.index):
        logger.warning("Funding data index does not match input data index, reindexing...")
        funding_data = funding_data.reindex(result.index, method='ffill')
    
    # Check if required columns exist in funding data
    if 'funding_rate' not in funding_data.columns:
        logger.warning("Funding rate column not found in funding data, skipping funding rate features")
        return result
    
    # Add funding rate
    result['funding_rate'] = funding_data['funding_rate']
    
    # Calculate funding rate moving averages
    for window in windows:
        result[f'funding_rate_ma_{window}'] = result['funding_rate'].rolling(window=window).mean()
    
    # Calculate funding rate z-score
    for window in windows:
        mean = result['funding_rate'].rolling(window=window).mean()
        std = result['funding_rate'].rolling(window=window).std()
        result[f'funding_rate_zscore_{window}'] = (result['funding_rate'] - mean) / std
    
    # Calculate funding payment (funding rate * position value)
    if 'close' in result.columns:
        result['funding_payment'] = result['funding_rate'] * result['close']
        
        # Calculate cumulative funding payment
        for window in windows:
            result[f'cum_funding_payment_{window}'] = result['funding_payment'].rolling(window=window).sum()
    
    return result

def add_sentiment_features(
    data: pd.DataFrame,
    sentiment_data: pd.DataFrame,
    windows: List[int] = [1, 7, 30]  # 1 day, 7 days, 30 days
) -> pd.DataFrame:
    """
    Add sentiment features to data.
    
    Args:
        data: Input data
        sentiment_data: Sentiment data
        windows: List of window sizes for sentiment features
        
    Returns:
        pd.DataFrame: Data with sentiment features
    """
    result = data.copy()
    
    # Check if sentiment data has the same index
    if not sentiment_data.index.equals(result.index):
        logger.warning("Sentiment data index does not match input data index, reindexing...")
        sentiment_data = sentiment_data.reindex(result.index, method='ffill')
    
    # Check if required columns exist in sentiment data
    sentiment_columns = ['sentiment_score', 'positive_score', 'negative_score', 'neutral_score']
    available_columns = [col for col in sentiment_columns if col in sentiment_data.columns]
    
    if not available_columns:
        logger.warning("No sentiment columns found in sentiment data, skipping sentiment features")
        return result
    
    # Add sentiment features
    for col in available_columns:
        result[col] = sentiment_data[col]
        
        # Calculate sentiment moving averages
        for window in windows:
            result[f'{col}_ma_{window}'] = result[col].rolling(window=window).mean()
        
        # Calculate sentiment z-score
        for window in windows:
            mean = result[col].rolling(window=window).mean()
            std = result[col].rolling(window=window).std()
            result[f'{col}_zscore_{window}'] = (result[col] - mean) / std
    
    # Calculate sentiment change
    for col in available_columns:
        result[f'{col}_change'] = result[col].diff()
        
        # Calculate sentiment momentum
        for window in windows:
            result[f'{col}_momentum_{window}'] = result[col] - result[col].shift(window)
    
    return result

def add_on_chain_features(
    data: pd.DataFrame,
    on_chain_data: pd.DataFrame,
    windows: List[int] = [1, 7, 30]  # 1 day, 7 days, 30 days
) -> pd.DataFrame:
    """
    Add on-chain features to data.
    
    Args:
        data: Input data
        on_chain_data: On-chain data
        windows: List of window sizes for on-chain features
        
    Returns:
        pd.DataFrame: Data with on-chain features
    """
    result = data.copy()
    
    # Check if on-chain data has the same index
    if not on_chain_data.index.equals(result.index):
        logger.warning("On-chain data index does not match input data index, reindexing...")
        on_chain_data = on_chain_data.reindex(result.index, method='ffill')
    
    # Check for available on-chain metrics
    on_chain_metrics = [
        'active_addresses', 'transaction_count', 'transaction_volume',
        'average_transaction_value', 'fees', 'hash_rate', 'difficulty',
        'exchange_inflow', 'exchange_outflow', 'exchange_netflow',
        'supply_on_exchanges', 'miner_outflow', 'stablecoin_supply_ratio'
    ]
    
    available_metrics = [col for col in on_chain_metrics if col in on_chain_data.columns]
    
    if not available_metrics:
        logger.warning("No on-chain metrics found in on-chain data, skipping on-chain features")
        return result
    
    # Add on-chain features
    for metric in available_metrics:
        result[metric] = on_chain_data[metric]
        
        # Calculate on-chain moving averages
        for window in windows:
            result[f'{metric}_ma_{window}'] = result[metric].rolling(window=window).mean()
        
        # Calculate on-chain z-score
        for window in windows:
            mean = result[metric].rolling(window=window).mean()
            std = result[metric].rolling(window=window).std()
            result[f'{metric}_zscore_{window}'] = (result[metric] - mean) / std
        
        # Calculate on-chain change
        result[f'{metric}_change'] = result[metric].pct_change()
        
        # Calculate on-chain momentum
        for window in windows:
            result[f'{metric}_momentum_{window}'] = (
                result[metric] / result[metric].shift(window) - 1
            )
    
    # Calculate network value to transactions ratio (NVT)
    if 'market_cap' in result.columns and 'transaction_volume' in result.columns:
        result['nvt_ratio'] = result['market_cap'] / result['transaction_volume']
        
        for window in windows:
            result[f'nvt_ratio_ma_{window}'] = result['nvt_ratio'].rolling(window=window).mean()
    
    return result

def add_all_market_features(
    data: pd.DataFrame,
    reference_data: Optional[pd.DataFrame] = None,
    order_book_data: Optional[pd.DataFrame] = None,
    funding_data: Optional[pd.DataFrame] = None,
    sentiment_data: Optional[pd.DataFrame] = None,
    on_chain_data: Optional[pd.DataFrame] = None,
    windows_short: List[int] = [5, 10, 20],
    windows_long: List[int] = [20, 50, 100]
) -> pd.DataFrame:
    """
    Add all market features to data.
    
    Args:
        data: Input data
        reference_data: Reference data for correlation features
        order_book_data: Order book data for order book features
        funding_data: Funding rate data for funding rate features
        sentiment_data: Sentiment data for sentiment features
        on_chain_data: On-chain data for on-chain features
        windows_short: List of short window sizes
        windows_long: List of long window sizes
        
    Returns:
        pd.DataFrame: Data with all market features
    """
    result = data.copy()
    
    # Add features
    result = add_volatility_features(result, windows=windows_short)
    result = add_volume_features(result, windows=windows_short)
    result = add_liquidity_features(result, windows=windows_short)
    result = add_market_regime_features(result, windows=windows_long)
    
    if reference_data is not None:
        result = add_correlation_features(result, reference_data, windows=windows_long)
    
    if order_book_data is not None:
        result = add_order_book_features(result, order_book_data)
    
    if funding_data is not None:
        result = add_funding_rate_features(result, funding_data, windows=[8, 24, 72])
    
    if sentiment_data is not None:
        result = add_sentiment_features(result, sentiment_data, windows=[1, 7, 30])
    
    if on_chain_data is not None:
        result = add_on_chain_features(result, on_chain_data, windows=[1, 7, 30])
    
    return result
