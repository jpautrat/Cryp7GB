"""
Model Backtesting for Institutional Crypto Trading System

This module implements backtesting for machine learning models.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union, Any
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelBacktesting:
    """
    Backtesting for machine learning models.
    Tests model performance on historical data.
    """
    
    def __init__(
        self,
        model_service_client,
        market_data_client=None,
        config: Optional[Dict] = None
    ):
        """
        Initialize the model backtesting.
        
        Args:
            model_service_client: Client for the model service
            market_data_client: Client for the market data service
            config: Configuration dictionary
        """
        self.model_service_client = model_service_client
        self.market_data_client = market_data_client
        self.config = config or {}
        
        # Backtesting state
        self.backtest_results = {}
    
    async def backtest_model(
        self,
        model_id: str,
        symbol: str,
        timeframe: str,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        prediction_horizon: int = 1,
        features: Optional[List[str]] = None,
        target: str = "close",
        strategy_params: Optional[Dict] = None
    ) -> Dict:
        """
        Backtest a model on historical data.
        
        Args:
            model_id: Model ID
            symbol: Trading symbol
            timeframe: Timeframe
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            prediction_horizon: Number of periods to predict ahead
            features: List of feature columns
            target: Target column
            strategy_params: Strategy parameters
            
        Returns:
            Dict: Backtest results
        """
        # Get historical data
        data = await self._get_historical_data(
            symbol=symbol,
            timeframe=timeframe,
            start_time=start_time,
            end_time=end_time
        )
        
        if data.empty:
            return {"error": "No historical data available"}
        
        # Prepare features
        if features is None:
            # Use all numeric columns except target
            numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
            features = [col for col in numeric_cols if col != target]
        
        # Create target
        data[f"{target}_future"] = data[target].shift(-prediction_horizon)
        
        # Drop rows with NaN values
        data = data.dropna()
        
        if data.empty:
            return {"error": "No data available after preprocessing"}
        
        # Split data into features and target
        X = data[features]
        y = data[f"{target}_future"]
        
        # Make predictions
        predictions = []
        
        for i in range(len(X)):
            # Get features for this sample
            sample_features = X.iloc[i].to_dict()
            
            # Make prediction
            try:
                prediction = await self.model_service_client.predict(
                    model_id=model_id,
                    features=sample_features,
                    batch=False
                )
                
                # Extract prediction value
                pred_value = prediction.get("prediction")
                
                if pred_value is not None:
                    predictions.append(pred_value)
                else:
                    predictions.append(None)
                    
            except Exception as e:
                logger.error(f"Error making prediction: {e}")
                predictions.append(None)
        
        # Add predictions to data
        data["prediction"] = predictions
        
        # Drop rows with missing predictions
        data = data.dropna(subset=["prediction"])
        
        if data.empty:
            return {"error": "No valid predictions available"}
        
        # Calculate prediction error
        data["error"] = data[f"{target}_future"] - data["prediction"]
        data["absolute_error"] = data["error"].abs()
        data["percentage_error"] = data["error"] / data[f"{target}_future"].abs()
        
        # Calculate performance metrics
        metrics = self._calculate_performance_metrics(data)
        
        # Generate trading signals
        signals = self._generate_trading_signals(data, strategy_params)
        
        # Calculate trading performance
        trading_performance = self._calculate_trading_performance(data, signals)
        
        # Create backtest result
        backtest_id = f"{model_id}_{symbol}_{timeframe}_{int(time.time())}"
        
        result = {
            "id": backtest_id,
            "model_id": model_id,
            "symbol": symbol,
            "timeframe": timeframe,
            "start_time": data.index[0].isoformat() if isinstance(data.index[0], datetime) else str(data.index[0]),
            "end_time": data.index[-1].isoformat() if isinstance(data.index[-1], datetime) else str(data.index[-1]),
            "prediction_horizon": prediction_horizon,
            "features": features,
            "target": target,
            "metrics": metrics,
            "trading_performance": trading_performance,
            "timestamp": time.time()
        }
        
        # Store result
        self.backtest_results[backtest_id] = result
        
        return result
    
    async def _get_historical_data(
        self,
        symbol: str,
        timeframe: str,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get historical data.
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            
        Returns:
            pd.DataFrame: Historical data
        """
        if self.market_data_client is None:
            raise ValueError("Market data client not initialized")
        
        try:
            # Get historical data
            data = await self.market_data_client.get_historical_data(
                symbol=symbol,
                timeframe=timeframe,
                start_time=start_time,
                end_time=end_time
            )
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Set index to timestamp if available
            if "timestamp" in df.columns:
                df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
                df = df.set_index("timestamp")
            
            return df
            
        except Exception as e:
            logger.error(f"Error getting historical data: {e}")
            return pd.DataFrame()
    
    def _calculate_performance_metrics(self, data: pd.DataFrame) -> Dict:
        """
        Calculate performance metrics.
        
        Args:
            data: Data with predictions and actual values
            
        Returns:
            Dict: Performance metrics
        """
        # Mean Squared Error
        mse = (data["error"] ** 2).mean()
        
        # Root Mean Squared Error
        rmse = np.sqrt(mse)
        
        # Mean Absolute Error
        mae = data["absolute_error"].mean()
        
        # Mean Absolute Percentage Error
        mape = (data["percentage_error"].abs() * 100).mean()
        
        # R-squared
        ss_total = ((data[f"{data.columns[0]}_future"] - data[f"{data.columns[0]}_future"].mean()) ** 2).sum()
        ss_residual = (data["error"] ** 2).sum()
        r2 = 1 - (ss_residual / ss_total) if ss_total > 0 else 0
        
        # Direction Accuracy
        data["actual_direction"] = np.sign(data[f"{data.columns[0]}_future"] - data[data.columns[0]])
        data["predicted_direction"] = np.sign(data["prediction"] - data[data.columns[0]])
        direction_accuracy = (data["actual_direction"] == data["predicted_direction"]).mean()
        
        return {
            "mse": float(mse),
            "rmse": float(rmse),
            "mae": float(mae),
            "mape": float(mape),
            "r2": float(r2),
            "direction_accuracy": float(direction_accuracy),
            "sample_count": len(data)
        }
    
    def _generate_trading_signals(
        self,
        data: pd.DataFrame,
        strategy_params: Optional[Dict] = None
    ) -> pd.DataFrame:
        """
        Generate trading signals.
        
        Args:
            data: Data with predictions
            strategy_params: Strategy parameters
            
        Returns:
            pd.DataFrame: Data with trading signals
        """
        params = strategy_params or {}
        
        # Default parameters
        threshold = params.get("threshold", 0.01)  # 1% price change
        stop_loss = params.get("stop_loss", 0.02)  # 2% stop loss
        take_profit = params.get("take_profit", 0.04)  # 4% take profit
        
        # Calculate predicted returns
        data["predicted_return"] = (data["prediction"] - data[data.columns[0]]) / data[data.columns[0]]
        
        # Generate signals
        data["signal"] = 0  # 0: hold, 1: buy, -1: sell
        
        # Buy signal: predicted return > threshold
        data.loc[data["predicted_return"] > threshold, "signal"] = 1
        
        # Sell signal: predicted return < -threshold
        data.loc[data["predicted_return"] < -threshold, "signal"] = -1
        
        # Initialize position and equity columns
        data["position"] = 0
        data["equity"] = 1.0  # Start with 1.0 (100%)
        
        # Simulate trading
        position = 0
        entry_price = 0
        
        for i in range(len(data)):
            # Get current row
            row = data.iloc[i]
            
            # Update position based on signal
            if position == 0:  # No position
                if row["signal"] == 1:  # Buy signal
                    position = 1
                    entry_price = row[row.index[0]]  # Use first column as price
                elif row["signal"] == -1:  # Sell signal
                    position = -1
                    entry_price = row[row.index[0]]
            elif position == 1:  # Long position
                # Check stop loss
                if row[row.index[0]] <= entry_price * (1 - stop_loss):
                    position = 0
                # Check take profit
                elif row[row.index[0]] >= entry_price * (1 + take_profit):
                    position = 0
                # Check sell signal
                elif row["signal"] == -1:
                    position = -1
                    entry_price = row[row.index[0]]
            elif position == -1:  # Short position
                # Check stop loss
                if row[row.index[0]] >= entry_price * (1 + stop_loss):
                    position = 0
                # Check take profit
                elif row[row.index[0]] <= entry_price * (1 - take_profit):
                    position = 0
                # Check buy signal
                elif row["signal"] == 1:
                    position = 1
                    entry_price = row[row.index[0]]
            
            # Update position
            data.iloc[i, data.columns.get_loc("position")] = position
        
        return data
    
    def _calculate_trading_performance(
        self,
        data: pd.DataFrame,
        signals: pd.DataFrame
    ) -> Dict:
        """
        Calculate trading performance.
        
        Args:
            data: Data with predictions
            signals: Data with trading signals
            
        Returns:
            Dict: Trading performance metrics
        """
        # Calculate returns
        signals["return"] = signals[signals.columns[0]].pct_change()
        
        # Calculate strategy returns
        signals["strategy_return"] = signals["position"].shift(1) * signals["return"]
        
        # Calculate cumulative returns
        signals["cumulative_return"] = (1 + signals["return"]).cumprod() - 1
        signals["cumulative_strategy_return"] = (1 + signals["strategy_return"]).cumprod() - 1
        
        # Calculate drawdowns
        signals["peak"] = signals["cumulative_strategy_return"].cummax()
        signals["drawdown"] = signals["peak"] - signals["cumulative_strategy_return"]
        
        # Calculate performance metrics
        total_return = signals["cumulative_strategy_return"].iloc[-1]
        buy_hold_return = signals["cumulative_return"].iloc[-1]
        max_drawdown = signals["drawdown"].max()
        
        # Calculate annualized return
        days = (signals.index[-1] - signals.index[0]).days if isinstance(signals.index[0], datetime) else len(signals)
        annualized_return = (1 + total_return) ** (365 / max(days, 1)) - 1
        
        # Calculate Sharpe ratio
        risk_free_rate = 0.0  # Assume zero risk-free rate for simplicity
        excess_returns = signals["strategy_return"] - risk_free_rate
        sharpe_ratio = excess_returns.mean() / excess_returns.std() * np.sqrt(252)  # Annualized
        
        # Calculate win rate
        signals["trade"] = signals["position"].diff().ne(0)
        trades = signals[signals["trade"]]
        
        if len(trades) > 0:
            signals["trade_return"] = 0.0
            
            # Calculate trade returns
            current_position = 0
            entry_price = 0
            
            for i in range(len(signals)):
                if signals["position"].iloc[i] != current_position:
                    # Position changed, calculate return
                    if current_position != 0:
                        # Exit position
                        exit_price = signals[signals.columns[0]].iloc[i]
                        trade_return = (exit_price - entry_price) / entry_price * current_position
                        signals["trade_return"].iloc[i] = trade_return
                    
                    # Enter new position
                    current_position = signals["position"].iloc[i]
                    if current_position != 0:
                        entry_price = signals[signals.columns[0]].iloc[i]
            
            # Calculate win rate
            winning_trades = signals[signals["trade_return"] > 0]
            win_rate = len(winning_trades) / len(trades) if len(trades) > 0 else 0
            
            # Calculate average win and loss
            avg_win = winning_trades["trade_return"].mean() if len(winning_trades) > 0 else 0
            losing_trades = signals[signals["trade_return"] < 0]
            avg_loss = losing_trades["trade_return"].mean() if len(losing_trades) > 0 else 0
            
            # Calculate profit factor
            profit_factor = (winning_trades["trade_return"].sum() / -losing_trades["trade_return"].sum()) if len(losing_trades) > 0 and losing_trades["trade_return"].sum() != 0 else 0
        else:
            win_rate = 0
            avg_win = 0
            avg_loss = 0
            profit_factor = 0
        
        return {
            "total_return": float(total_return),
            "buy_hold_return": float(buy_hold_return),
            "max_drawdown": float(max_drawdown),
            "annualized_return": float(annualized_return),
            "sharpe_ratio": float(sharpe_ratio),
            "win_rate": float(win_rate),
            "avg_win": float(avg_win),
            "avg_loss": float(avg_loss),
            "profit_factor": float(profit_factor),
            "trade_count": int(len(trades))
        }
    
    def get_backtest_result(self, backtest_id: str) -> Optional[Dict]:
        """
        Get backtest result.
        
        Args:
            backtest_id: Backtest ID
            
        Returns:
            Optional[Dict]: Backtest result
        """
        return self.backtest_results.get(backtest_id)
    
    def get_backtest_results(
        self,
        model_id: Optional[str] = None,
        symbol: Optional[str] = None,
        timeframe: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get backtest results.
        
        Args:
            model_id: Filter by model ID
            symbol: Filter by symbol
            timeframe: Filter by timeframe
            limit: Maximum number of results to return
            
        Returns:
            List[Dict]: Filtered backtest results
        """
        # Filter results
        filtered_results = list(self.backtest_results.values())
        
        if model_id:
            filtered_results = [r for r in filtered_results if r.get("model_id") == model_id]
        
        if symbol:
            filtered_results = [r for r in filtered_results if r.get("symbol") == symbol]
        
        if timeframe:
            filtered_results = [r for r in filtered_results if r.get("timeframe") == timeframe]
        
        # Sort by timestamp (newest first)
        filtered_results = sorted(filtered_results, key=lambda r: r.get("timestamp", 0), reverse=True)
        
        # Limit results
        filtered_results = filtered_results[:limit]
        
        return filtered_results
    
    async def compare_models(
        self,
        model_ids: List[str],
        symbol: str,
        timeframe: str,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        prediction_horizon: int = 1,
        features: Optional[List[str]] = None,
        target: str = "close",
        strategy_params: Optional[Dict] = None
    ) -> Dict:
        """
        Compare multiple models on the same dataset.
        
        Args:
            model_ids: List of model IDs
            symbol: Trading symbol
            timeframe: Timeframe
            start_time: Start time (ISO format)
            end_time: End time (ISO format)
            prediction_horizon: Number of periods to predict ahead
            features: List of feature columns
            target: Target column
            strategy_params: Strategy parameters
            
        Returns:
            Dict: Comparison results
        """
        # Run backtest for each model
        backtest_results = []
        
        for model_id in model_ids:
            result = await self.backtest_model(
                model_id=model_id,
                symbol=symbol,
                timeframe=timeframe,
                start_time=start_time,
                end_time=end_time,
                prediction_horizon=prediction_horizon,
                features=features,
                target=target,
                strategy_params=strategy_params
            )
            
            backtest_results.append(result)
        
        # Compare results
        comparison = {
            "models": model_ids,
            "symbol": symbol,
            "timeframe": timeframe,
            "prediction_horizon": prediction_horizon,
            "results": backtest_results,
            "timestamp": time.time()
        }
        
        # Find best model
        if backtest_results:
            # Best model by RMSE
            best_rmse_model = min(backtest_results, key=lambda r: r.get("metrics", {}).get("rmse", float("inf")))
            
            # Best model by direction accuracy
            best_dir_model = max(backtest_results, key=lambda r: r.get("metrics", {}).get("direction_accuracy", 0))
            
            # Best model by trading performance
            best_return_model = max(backtest_results, key=lambda r: r.get("trading_performance", {}).get("total_return", float("-inf")))
            
            comparison["best_models"] = {
                "by_rmse": {
                    "model_id": best_rmse_model.get("model_id"),
                    "rmse": best_rmse_model.get("metrics", {}).get("rmse")
                },
                "by_direction_accuracy": {
                    "model_id": best_dir_model.get("model_id"),
                    "direction_accuracy": best_dir_model.get("metrics", {}).get("direction_accuracy")
                },
                "by_return": {
                    "model_id": best_return_model.get("model_id"),
                    "total_return": best_return_model.get("trading_performance", {}).get("total_return")
                }
            }
        
        return comparison
