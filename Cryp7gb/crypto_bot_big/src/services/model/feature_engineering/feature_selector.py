"""
Feature Selector for Institutional Crypto Trading System

This module implements feature selection methods for machine learning models.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Any, Tuple

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def correlation_selector(
    data: pd.DataFrame,
    target: Union[str, pd.Series],
    threshold: float = 0.05,
    correlation_method: str = 'pearson',
    max_correlation: float = 0.95
) -> pd.DataFrame:
    """
    Select features based on correlation with target.
    
    Args:
        data: Input data
        target: Target variable (column name or series)
        threshold: Minimum absolute correlation threshold
        correlation_method: Correlation method (pearson, spearman, kendall)
        max_correlation: Maximum correlation between features
        
    Returns:
        pd.DataFrame: Data with selected features
    """
    # Get target series
    if isinstance(target, str):
        if target in data.columns:
            target_series = data[target]
            data = data.drop(target, axis=1)
        else:
            raise ValueError(f"Target column '{target}' not found in data")
    else:
        target_series = target
    
    # Calculate correlation with target
    correlations = {}
    
    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]):
            corr = data[col].corr(target_series, method=correlation_method)
            if not pd.isna(corr):
                correlations[col] = abs(corr)
    
    # Select features with correlation above threshold
    selected_features = [col for col, corr in correlations.items() if corr >= threshold]
    
    if not selected_features:
        logger.warning(f"No features selected with correlation threshold {threshold}")
        return data
    
    # Remove highly correlated features
    if max_correlation < 1.0:
        # Calculate correlation matrix
        corr_matrix = data[selected_features].corr(method=correlation_method).abs()
        
        # Create upper triangle mask
        upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
        
        # Find features with correlation greater than max_correlation
        to_drop = [column for column in upper.columns if any(upper[column] > max_correlation)]
        
        # Drop highly correlated features
        selected_features = [f for f in selected_features if f not in to_drop]
    
    logger.info(f"Selected {len(selected_features)} features using correlation selector")
    
    return data[selected_features]

def variance_selector(
    data: pd.DataFrame,
    threshold: float = 0.01
) -> pd.DataFrame:
    """
    Select features based on variance.
    
    Args:
        data: Input data
        threshold: Minimum variance threshold
        
    Returns:
        pd.DataFrame: Data with selected features
    """
    # Calculate variance for each feature
    variances = {}
    
    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]):
            var = data[col].var()
            if not pd.isna(var):
                variances[col] = var
    
    # Select features with variance above threshold
    selected_features = [col for col, var in variances.items() if var >= threshold]
    
    if not selected_features:
        logger.warning(f"No features selected with variance threshold {threshold}")
        return data
    
    logger.info(f"Selected {len(selected_features)} features using variance selector")
    
    return data[selected_features]

def mutual_info_selector(
    data: pd.DataFrame,
    target: Union[str, pd.Series],
    threshold: float = 0.01,
    max_features: Optional[int] = None
) -> pd.DataFrame:
    """
    Select features based on mutual information with target.
    
    Args:
        data: Input data
        target: Target variable (column name or series)
        threshold: Minimum mutual information threshold
        max_features: Maximum number of features to select
        
    Returns:
        pd.DataFrame: Data with selected features
    """
    try:
        from sklearn.feature_selection import mutual_info_regression, mutual_info_classif
    except ImportError:
        logger.error("scikit-learn is not installed. Please install it with 'pip install scikit-learn'.")
        return data
    
    # Get target series
    if isinstance(target, str):
        if target in data.columns:
            target_series = data[target]
            data = data.drop(target, axis=1)
        else:
            raise ValueError(f"Target column '{target}' not found in data")
    else:
        target_series = target
    
    # Select numeric columns
    numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
    
    if not numeric_cols:
        logger.warning("No numeric columns found in data")
        return data
    
    # Calculate mutual information
    X = data[numeric_cols].values
    y = target_series.values
    
    # Check if target is continuous or discrete
    if pd.api.types.is_numeric_dtype(target_series) and len(np.unique(y)) > 10:
        mi_scores = mutual_info_regression(X, y)
    else:
        mi_scores = mutual_info_classif(X, y)
    
    # Create feature importance dictionary
    feature_importance = {col: score for col, score in zip(numeric_cols, mi_scores)}
    
    # Select features with mutual information above threshold
    selected_features = [col for col, score in feature_importance.items() if score >= threshold]
    
    if not selected_features:
        logger.warning(f"No features selected with mutual information threshold {threshold}")
        return data
    
    # Limit number of features if max_features is specified
    if max_features is not None and len(selected_features) > max_features:
        # Sort features by importance
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        selected_features = [col for col, _ in sorted_features[:max_features]]
    
    logger.info(f"Selected {len(selected_features)} features using mutual information selector")
    
    return data[selected_features]

def recursive_feature_elimination(
    data: pd.DataFrame,
    target: Union[str, pd.Series],
    n_features: int = 10,
    step: int = 1,
    model_type: str = 'linear'
) -> pd.DataFrame:
    """
    Select features using recursive feature elimination.
    
    Args:
        data: Input data
        target: Target variable (column name or series)
        n_features: Number of features to select
        step: Number of features to remove at each step
        model_type: Model type (linear, tree, svm)
        
    Returns:
        pd.DataFrame: Data with selected features
    """
    try:
        from sklearn.feature_selection import RFE
        from sklearn.linear_model import LinearRegression, LogisticRegression
        from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
        from sklearn.svm import SVR, SVC
    except ImportError:
        logger.error("scikit-learn is not installed. Please install it with 'pip install scikit-learn'.")
        return data
    
    # Get target series
    if isinstance(target, str):
        if target in data.columns:
            target_series = data[target]
            data = data.drop(target, axis=1)
        else:
            raise ValueError(f"Target column '{target}' not found in data")
    else:
        target_series = target
    
    # Select numeric columns
    numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
    
    if not numeric_cols:
        logger.warning("No numeric columns found in data")
        return data
    
    # Check if target is continuous or discrete
    is_regression = pd.api.types.is_numeric_dtype(target_series) and len(np.unique(target_series)) > 10
    
    # Select model
    if model_type == 'linear':
        model = LinearRegression() if is_regression else LogisticRegression()
    elif model_type == 'tree':
        model = RandomForestRegressor() if is_regression else RandomForestClassifier()
    elif model_type == 'svm':
        model = SVR() if is_regression else SVC()
    else:
        raise ValueError(f"Unknown model type: {model_type}")
    
    # Create RFE selector
    selector = RFE(model, n_features_to_select=n_features, step=step)
    
    # Fit selector
    X = data[numeric_cols].values
    y = target_series.values
    
    try:
        selector.fit(X, y)
        
        # Get selected features
        selected_features = [col for col, selected in zip(numeric_cols, selector.support_) if selected]
        
        logger.info(f"Selected {len(selected_features)} features using recursive feature elimination")
        
        return data[selected_features]
    
    except Exception as e:
        logger.error(f"Error in recursive feature elimination: {e}")
        return data

def select_features(
    data: pd.DataFrame,
    target: Union[str, pd.Series],
    method: str = 'correlation',
    **kwargs
) -> pd.DataFrame:
    """
    Select features using specified method.
    
    Args:
        data: Input data
        target: Target variable (column name or series)
        method: Feature selection method
        **kwargs: Additional arguments for the feature selection method
        
    Returns:
        pd.DataFrame: Data with selected features
    """
    if method == 'correlation':
        return correlation_selector(data, target, **kwargs)
    elif method == 'variance':
        return variance_selector(data, **kwargs)
    elif method == 'mutual_info':
        return mutual_info_selector(data, target, **kwargs)
    elif method == 'rfe':
        return recursive_feature_elimination(data, target, **kwargs)
    else:
        logger.warning(f"Unknown feature selection method: {method}")
        return data

def feature_importance(
    data: pd.DataFrame,
    target: Union[str, pd.Series],
    method: str = 'random_forest',
    **kwargs
) -> Dict[str, float]:
    """
    Calculate feature importance.
    
    Args:
        data: Input data
        target: Target variable (column name or series)
        method: Feature importance method
        **kwargs: Additional arguments for the feature importance method
        
    Returns:
        Dict[str, float]: Feature importance dictionary
    """
    try:
        from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
        from sklearn.linear_model import LinearRegression, LogisticRegression
        from sklearn.inspection import permutation_importance
    except ImportError:
        logger.error("scikit-learn is not installed. Please install it with 'pip install scikit-learn'.")
        return {}
    
    # Get target series
    if isinstance(target, str):
        if target in data.columns:
            target_series = data[target]
            data = data.drop(target, axis=1)
        else:
            raise ValueError(f"Target column '{target}' not found in data")
    else:
        target_series = target
    
    # Select numeric columns
    numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
    
    if not numeric_cols:
        logger.warning("No numeric columns found in data")
        return {}
    
    # Check if target is continuous or discrete
    is_regression = pd.api.types.is_numeric_dtype(target_series) and len(np.unique(target_series)) > 10
    
    # Calculate feature importance
    X = data[numeric_cols].values
    y = target_series.values
    
    if method == 'random_forest':
        # Random Forest feature importance
        model = RandomForestRegressor() if is_regression else RandomForestClassifier()
        model.fit(X, y)
        importance = model.feature_importances_
    
    elif method == 'permutation':
        # Permutation feature importance
        model = RandomForestRegressor() if is_regression else RandomForestClassifier()
        model.fit(X, y)
        
        # Calculate permutation importance
        perm_importance = permutation_importance(model, X, y, n_repeats=10, random_state=42)
        importance = perm_importance.importances_mean
    
    elif method == 'linear':
        # Linear model coefficients
        model = LinearRegression() if is_regression else LogisticRegression()
        model.fit(X, y)
        
        # Get coefficients
        if is_regression:
            importance = np.abs(model.coef_)
        else:
            importance = np.abs(model.coef_[0]) if model.coef_.ndim > 1 else np.abs(model.coef_)
    
    else:
        logger.warning(f"Unknown feature importance method: {method}")
        return {}
    
    # Create feature importance dictionary
    feature_importance = {col: float(imp) for col, imp in zip(numeric_cols, importance)}
    
    # Normalize importance
    total_importance = sum(feature_importance.values())
    if total_importance > 0:
        feature_importance = {col: imp / total_importance for col, imp in feature_importance.items()}
    
    # Sort by importance
    feature_importance = dict(sorted(feature_importance.items(), key=lambda x: x[1], reverse=True))
    
    return feature_importance
