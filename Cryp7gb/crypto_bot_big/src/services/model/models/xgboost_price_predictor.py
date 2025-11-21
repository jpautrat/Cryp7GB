"""
XGBoost Price Predictor for Institutional Crypto Trading System

This module implements an XGBoost model for cryptocurrency price prediction.
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import pickle
import tempfile
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class XGBoostPricePredictor:
    """
    XGBoost model for cryptocurrency price prediction.
    """
    
    def __init__(self):
        """Initialize the XGBoost model."""
        try:
            import xgboost as xgb
            self.xgb = xgb
            self.model = None
        except ImportError:
            logger.error("XGBoost is not installed. Please install it with 'pip install xgboost'.")
            raise
    
    def prepare_data(
        self,
        data: pd.DataFrame,
        target_column: str,
        feature_columns: List[str] = None,
        train_ratio: float = 0.8,
        time_steps: int = 5
    ) -> Tuple:
        """
        Prepare data for training.
        
        Args:
            data: Input data as DataFrame
            target_column: Name of target column
            feature_columns: List of feature column names
            train_ratio: Ratio of training data
            time_steps: Number of time steps to include as features
            
        Returns:
            Tuple: Training and validation data
        """
        # Select features
        if feature_columns is None:
            feature_columns = [col for col in data.columns if col != target_column]
        
        # Create lagged features
        df = data.copy()
        
        for col in feature_columns + [target_column]:
            for i in range(1, time_steps + 1):
                df[f"{col}_lag_{i}"] = df[col].shift(i)
        
        # Drop rows with NaN values
        df = df.dropna()
        
        # Split features and target
        X = df.drop(target_column, axis=1)
        y = df[target_column]
        
        # Split data
        train_size = int(len(X) * train_ratio)
        
        X_train, X_val = X.iloc[:train_size], X.iloc[train_size:]
        y_train, y_val = y.iloc[:train_size], y.iloc[train_size:]
        
        return X_train, X_val, y_train, y_val, feature_columns
    
    def train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
        params: Dict = None,
        num_rounds: int = 100,
        early_stopping_rounds: int = 10
    ) -> Dict:
        """
        Train the model.
        
        Args:
            X_train: Training features
            y_train: Training target
            X_val: Validation features
            y_val: Validation target
            params: XGBoost parameters
            num_rounds: Number of boosting rounds
            early_stopping_rounds: Early stopping rounds
            
        Returns:
            Dict: Training metrics
        """
        # Default parameters
        if params is None:
            params = {
                'objective': 'reg:squarederror',
                'eval_metric': 'rmse',
                'max_depth': 6,
                'eta': 0.1,
                'subsample': 0.8,
                'colsample_bytree': 0.8,
                'seed': 42
            }
        
        # Create DMatrix
        dtrain = self.xgb.DMatrix(X_train, label=y_train)
        dval = self.xgb.DMatrix(X_val, label=y_val)
        
        # Train model
        evals = [(dtrain, 'train'), (dval, 'val')]
        evals_result = {}
        
        self.model = self.xgb.train(
            params,
            dtrain,
            num_boost_round=num_rounds,
            evals=evals,
            early_stopping_rounds=early_stopping_rounds,
            evals_result=evals_result,
            verbose_eval=10
        )
        
        # Get feature importance
        importance = self.model.get_score(importance_type='gain')
        importance = {k: v for k, v in sorted(importance.items(), key=lambda item: item[1], reverse=True)}
        
        # Calculate metrics
        train_pred = self.model.predict(dtrain)
        val_pred = self.model.predict(dval)
        
        train_rmse = np.sqrt(np.mean((train_pred - y_train) ** 2))
        val_rmse = np.sqrt(np.mean((val_pred - y_val) ** 2))
        
        metrics = {
            'train_rmse': train_rmse,
            'val_rmse': val_rmse,
            'feature_importance': importance,
            'best_iteration': self.model.best_iteration,
            'train_rmse_history': evals_result['train']['rmse'],
            'val_rmse_history': evals_result['val']['rmse']
        }
        
        logger.info(f"Training completed. Best iteration: {self.model.best_iteration}")
        logger.info(f"Train RMSE: {train_rmse:.6f}, Val RMSE: {val_rmse:.6f}")
        
        return metrics
    
    def predict(
        self,
        data: pd.DataFrame
    ) -> np.ndarray:
        """
        Make predictions with the model.
        
        Args:
            data: Input data
            
        Returns:
            np.ndarray: Predictions
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        # Create DMatrix
        dmatrix = self.xgb.DMatrix(data)
        
        # Make predictions
        predictions = self.model.predict(dmatrix)
        
        return predictions
    
    def save_model(self, path: str):
        """
        Save the model to a file.
        
        Args:
            path: Path to save the model
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        self.model.save_model(path)
    
    def load_model(self, path: str):
        """
        Load the model from a file.
        
        Args:
            path: Path to load the model from
        """
        self.model = self.xgb.Booster()
        self.model.load_model(path)
    
    def serialize(self) -> bytes:
        """
        Serialize the model to bytes.
        
        Returns:
            bytes: Serialized model
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            self.model.save_model(temp_path)
            
            with open(temp_path, "rb") as f:
                model_data = f.read()
            
            return model_data
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)
    
    def deserialize(self, model_data: bytes):
        """
        Deserialize the model from bytes.
        
        Args:
            model_data: Serialized model
        """
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = temp_file.name
            temp_file.write(model_data)
        
        try:
            self.model = self.xgb.Booster()
            self.model.load_model(temp_path)
            
        finally:
            # Clean up temporary file
            os.unlink(temp_path)


def create_xgboost_model() -> XGBoostPricePredictor:
    """
    Create an XGBoost price predictor model.
    
    Returns:
        XGBoostPricePredictor: XGBoost model
    """
    return XGBoostPricePredictor()
