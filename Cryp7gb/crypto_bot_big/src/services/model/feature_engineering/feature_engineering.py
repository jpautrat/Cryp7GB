"""
Feature Engineering for Institutional Crypto Trading System

This module implements feature engineering for machine learning models.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any, Callable

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FeatureEngineering:
    """
    Feature engineering for machine learning models.
    Handles data preprocessing, feature generation, and feature selection.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the feature engineering.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        
        # Feature generators
        self.feature_generators = {}
        
        # Feature selectors
        self.feature_selectors = {}
    
    def register_feature_generator(self, name: str, generator: Callable):
        """
        Register a feature generator.
        
        Args:
            name: Generator name
            generator: Generator function
        """
        self.feature_generators[name] = generator
        logger.info(f"Registered feature generator: {name}")
    
    def register_feature_selector(self, name: str, selector: Callable):
        """
        Register a feature selector.
        
        Args:
            name: Selector name
            selector: Selector function
        """
        self.feature_selectors[name] = selector
        logger.info(f"Registered feature selector: {name}")
    
    def generate_features(
        self,
        data: pd.DataFrame,
        generators: List[str],
        params: Optional[Dict] = None
    ) -> pd.DataFrame:
        """
        Generate features.
        
        Args:
            data: Input data
            generators: List of generator names to apply
            params: Parameters for generators
            
        Returns:
            pd.DataFrame: Data with generated features
        """
        params = params or {}
        result = data.copy()
        
        for generator_name in generators:
            if generator_name in self.feature_generators:
                try:
                    generator_params = params.get(generator_name, {})
                    result = self.feature_generators[generator_name](result, **generator_params)
                    logger.debug(f"Applied feature generator: {generator_name}")
                except Exception as e:
                    logger.error(f"Error applying feature generator {generator_name}: {e}")
            else:
                logger.warning(f"Feature generator not found: {generator_name}")
        
        return result
    
    def select_features(
        self,
        data: pd.DataFrame,
        target: Optional[Union[str, pd.Series]] = None,
        selector: str = "correlation",
        params: Optional[Dict] = None
    ) -> pd.DataFrame:
        """
        Select features.
        
        Args:
            data: Input data
            target: Target variable (column name or series)
            selector: Selector name
            params: Parameters for selector
            
        Returns:
            pd.DataFrame: Data with selected features
        """
        params = params or {}
        
        if selector in self.feature_selectors:
            try:
                selector_params = params.get(selector, {})
                result = self.feature_selectors[selector](data, target, **selector_params)
                logger.debug(f"Applied feature selector: {selector}")
                return result
            except Exception as e:
                logger.error(f"Error applying feature selector {selector}: {e}")
                return data
        else:
            logger.warning(f"Feature selector not found: {selector}")
            return data
    
    def preprocess_data(
        self,
        data: pd.DataFrame,
        preprocessing_steps: List[str],
        params: Optional[Dict] = None
    ) -> pd.DataFrame:
        """
        Preprocess data.
        
        Args:
            data: Input data
            preprocessing_steps: List of preprocessing steps to apply
            params: Parameters for preprocessing steps
            
        Returns:
            pd.DataFrame: Preprocessed data
        """
        params = params or {}
        result = data.copy()
        
        for step in preprocessing_steps:
            if step == "remove_na":
                # Remove NA values
                result = result.dropna()
            
            elif step == "fill_na":
                # Fill NA values
                fill_params = params.get("fill_na", {})
                method = fill_params.get("method", "ffill")
                
                if method == "ffill":
                    result = result.ffill()
                elif method == "bfill":
                    result = result.bfill()
                elif method == "mean":
                    result = result.fillna(result.mean())
                elif method == "median":
                    result = result.fillna(result.median())
                elif method == "zero":
                    result = result.fillna(0)
                elif method == "value":
                    value = fill_params.get("value", 0)
                    result = result.fillna(value)
            
            elif step == "normalize":
                # Normalize data
                norm_params = params.get("normalize", {})
                method = norm_params.get("method", "zscore")
                columns = norm_params.get("columns", result.select_dtypes(include=[np.number]).columns.tolist())
                
                if method == "zscore":
                    # Z-score normalization
                    for col in columns:
                        if col in result.columns:
                            mean = result[col].mean()
                            std = result[col].std()
                            if std > 0:
                                result[col] = (result[col] - mean) / std
                
                elif method == "minmax":
                    # Min-max normalization
                    for col in columns:
                        if col in result.columns:
                            min_val = result[col].min()
                            max_val = result[col].max()
                            if max_val > min_val:
                                result[col] = (result[col] - min_val) / (max_val - min_val)
            
            elif step == "remove_outliers":
                # Remove outliers
                outlier_params = params.get("remove_outliers", {})
                method = outlier_params.get("method", "zscore")
                threshold = outlier_params.get("threshold", 3.0)
                columns = outlier_params.get("columns", result.select_dtypes(include=[np.number]).columns.tolist())
                
                if method == "zscore":
                    # Z-score method
                    for col in columns:
                        if col in result.columns:
                            mean = result[col].mean()
                            std = result[col].std()
                            if std > 0:
                                z_scores = np.abs((result[col] - mean) / std)
                                result = result[z_scores <= threshold]
                
                elif method == "iqr":
                    # IQR method
                    for col in columns:
                        if col in result.columns:
                            q1 = result[col].quantile(0.25)
                            q3 = result[col].quantile(0.75)
                            iqr = q3 - q1
                            lower_bound = q1 - threshold * iqr
                            upper_bound = q3 + threshold * iqr
                            result = result[(result[col] >= lower_bound) & (result[col] <= upper_bound)]
            
            elif step == "log_transform":
                # Log transform
                log_params = params.get("log_transform", {})
                columns = log_params.get("columns", result.select_dtypes(include=[np.number]).columns.tolist())
                
                for col in columns:
                    if col in result.columns:
                        # Add small constant to avoid log(0)
                        min_val = result[col].min()
                        if min_val <= 0:
                            result[col] = np.log(result[col] - min_val + 1)
                        else:
                            result[col] = np.log(result[col])
            
            elif step == "diff":
                # Difference transform
                diff_params = params.get("diff", {})
                columns = diff_params.get("columns", result.select_dtypes(include=[np.number]).columns.tolist())
                periods = diff_params.get("periods", 1)
                
                for col in columns:
                    if col in result.columns:
                        result[f"{col}_diff"] = result[col].diff(periods)
            
            elif step == "pct_change":
                # Percentage change
                pct_params = params.get("pct_change", {})
                columns = pct_params.get("columns", result.select_dtypes(include=[np.number]).columns.tolist())
                periods = pct_params.get("periods", 1)
                
                for col in columns:
                    if col in result.columns:
                        result[f"{col}_pct"] = result[col].pct_change(periods)
        
        return result
    
    def create_sequences(
        self,
        data: pd.DataFrame,
        sequence_length: int,
        target_column: Optional[str] = None,
        feature_columns: Optional[List[str]] = None,
        prediction_horizon: int = 1
    ) -> tuple:
        """
        Create sequences for time series models.
        
        Args:
            data: Input data
            sequence_length: Length of sequences
            target_column: Target column name
            feature_columns: List of feature column names
            prediction_horizon: Number of steps ahead to predict
            
        Returns:
            tuple: (X, y) where X is the sequences and y is the targets
        """
        # Select features
        if feature_columns is None:
            feature_columns = data.select_dtypes(include=[np.number]).columns.tolist()
            if target_column in feature_columns:
                feature_columns.remove(target_column)
        
        # Create sequences
        sequences = []
        targets = []
        
        for i in range(len(data) - sequence_length - prediction_horizon + 1):
            # Extract sequence
            sequence = data[feature_columns].iloc[i:i+sequence_length].values
            sequences.append(sequence)
            
            # Extract target
            if target_column:
                target = data[target_column].iloc[i+sequence_length+prediction_horizon-1]
                targets.append(target)
        
        # Convert to numpy arrays
        X = np.array(sequences)
        
        if target_column:
            y = np.array(targets)
            return X, y
        else:
            return X
    
    def split_data(
        self,
        data: pd.DataFrame,
        train_ratio: float = 0.7,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
        shuffle: bool = False,
        time_based: bool = True
    ) -> tuple:
        """
        Split data into train, validation, and test sets.
        
        Args:
            data: Input data
            train_ratio: Ratio of training data
            val_ratio: Ratio of validation data
            test_ratio: Ratio of test data
            shuffle: Whether to shuffle data
            time_based: Whether to use time-based splitting
            
        Returns:
            tuple: (train_data, val_data, test_data)
        """
        # Check ratios
        if train_ratio + val_ratio + test_ratio != 1.0:
            logger.warning("Ratios don't sum to 1.0, normalizing...")
            total = train_ratio + val_ratio + test_ratio
            train_ratio /= total
            val_ratio /= total
            test_ratio /= total
        
        # Shuffle data if needed
        if shuffle and not time_based:
            data = data.sample(frac=1.0).reset_index(drop=True)
        
        # Calculate split indices
        n = len(data)
        train_end = int(n * train_ratio)
        val_end = train_end + int(n * val_ratio)
        
        # Split data
        train_data = data.iloc[:train_end]
        val_data = data.iloc[train_end:val_end]
        test_data = data.iloc[val_end:]
        
        return train_data, val_data, test_data
