"""
Risk Calculator for Institutional Crypto Trading System

This module implements functionality for calculating risk metrics.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union

import numpy as np
import pandas as pd
import scipy.stats as stats

from src.infrastructure.config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskCalculator:
    """
    Calculator for risk metrics.
    Handles risk calculations for portfolio and positions.
    """
    
    def __init__(self):
        """Initialize the risk calculator."""
        # Risk parameters
        self.var_confidence = 0.95
        self.es_confidence = 0.95
        self.volatility_window = 30
        self.correlation_window = 30
        self.price_history = {}
        self.returns_history = {}
    
    async def initialize(self):
        """Initialize the risk calculator."""
        logger.info("Initializing risk calculator...")
        
        # Load configuration
        config = get_config()
        self.var_confidence = config.get("risk.var_confidence", 0.95)
        self.es_confidence = config.get("risk.es_confidence", 0.95)
        self.volatility_window = config.get("risk.volatility_window", 30)
        self.correlation_window = config.get("risk.correlation_window", 30)
        
        logger.info("Risk calculator initialized successfully")
    
    async def calculate_risk_metrics(
        self,
        portfolio_state: Dict,
        market_state: Dict
    ) -> Dict:
        """
        Calculate risk metrics for the portfolio.
        
        Args:
            portfolio_state: Current portfolio state
            market_state: Current market state
            
        Returns:
            Dict: Risk metrics
        """
        # Update price history
        await self._update_price_history(market_state)
        
        # Calculate position metrics
        position_metrics = await self._calculate_position_metrics(
            portfolio_state.get("positions", [])
        )
        
        # Calculate portfolio metrics
        portfolio_metrics = await self._calculate_portfolio_metrics(
            portfolio_state,
            position_metrics
        )
        
        # Combine metrics
        risk_metrics = {
            "portfolio": portfolio_metrics,
            "positions": position_metrics,
            "timestamp": time.time()
        }
        
        return risk_metrics
    
    async def _update_price_history(self, market_state: Dict):
        """
        Update price history with current market data.
        
        Args:
            market_state: Current market state
        """
        for key, data in market_state.items():
            symbol = data["symbol"]
            price = data["ticker"]["last"]
            timestamp = data["timestamp"]
            
            # Initialize price history for symbol if not exists
            if symbol not in self.price_history:
                self.price_history[symbol] = []
                self.returns_history[symbol] = []
            
            # Add price to history
            self.price_history[symbol].append({
                "timestamp": timestamp,
                "price": price
            })
            
            # Limit price history
            max_window = max(self.volatility_window, self.correlation_window) * 2
            if len(self.price_history[symbol]) > max_window:
                self.price_history[symbol] = self.price_history[symbol][-max_window:]
            
            # Calculate returns if we have at least 2 prices
            if len(self.price_history[symbol]) >= 2:
                prev_price = self.price_history[symbol][-2]["price"]
                current_price = self.price_history[symbol][-1]["price"]
                
                # Calculate return
                ret = current_price / prev_price - 1
                
                # Add return to history
                self.returns_history[symbol].append({
                    "timestamp": timestamp,
                    "return": ret
                })
                
                # Limit returns history
                if len(self.returns_history[symbol]) > max_window:
                    self.returns_history[symbol] = self.returns_history[symbol][-max_window:]
    
    async def _calculate_position_metrics(self, positions: List[Dict]) -> Dict:
        """
        Calculate risk metrics for individual positions.
        
        Args:
            positions: List of positions
            
        Returns:
            Dict: Position risk metrics
        """
        position_metrics = {}
        
        for position in positions:
            symbol = position["symbol"]
            amount = position["amount"]
            value = position["value"]
            
            # Skip if no price history
            if symbol not in self.price_history or len(self.price_history[symbol]) < self.volatility_window:
                continue
            
            # Calculate volatility
            returns = [r["return"] for r in self.returns_history[symbol][-self.volatility_window:]]
            volatility = np.std(returns)
            
            # Calculate Value at Risk (VaR)
            var = self._calculate_var(value, volatility, self.var_confidence)
            
            # Calculate Expected Shortfall (ES)
            es = self._calculate_es(value, volatility, self.es_confidence)
            
            # Calculate maximum drawdown
            prices = [p["price"] for p in self.price_history[symbol]]
            max_drawdown = self._calculate_max_drawdown(prices)
            
            # Store metrics
            position_metrics[symbol] = {
                "amount": amount,
                "value": value,
                "volatility": volatility,
                "var": var,
                "es": es,
                "max_drawdown": max_drawdown
            }
        
        return position_metrics
    
    async def _calculate_portfolio_metrics(
        self,
        portfolio_state: Dict,
        position_metrics: Dict
    ) -> Dict:
        """
        Calculate risk metrics for the overall portfolio.
        
        Args:
            portfolio_state: Current portfolio state
            position_metrics: Position risk metrics
            
        Returns:
            Dict: Portfolio risk metrics
        """
        # Get portfolio value
        portfolio_value = portfolio_state.get("total_value", 0)
        
        # Calculate portfolio volatility
        portfolio_volatility = 0
        
        # Calculate correlation matrix
        correlation_matrix = await self._calculate_correlation_matrix()
        
        # Calculate portfolio VaR and ES
        portfolio_var = 0
        portfolio_es = 0
        
        if correlation_matrix is not None:
            # Get position values and volatilities
            symbols = list(position_metrics.keys())
            values = np.array([position_metrics[s]["value"] for s in symbols])
            volatilities = np.array([position_metrics[s]["volatility"] for s in symbols])
            
            # Calculate portfolio volatility using correlation matrix
            if len(symbols) > 0:
                # Extract correlation submatrix for current positions
                corr_submatrix = np.ones((len(symbols), len(symbols)))
                for i, symbol1 in enumerate(symbols):
                    for j, symbol2 in enumerate(symbols):
                        if i != j and symbol1 in correlation_matrix and symbol2 in correlation_matrix[symbol1]:
                            corr_submatrix[i, j] = correlation_matrix[symbol1][symbol2]
                
                # Calculate portfolio volatility
                vol_matrix = np.outer(volatilities, volatilities) * corr_submatrix
                portfolio_variance = np.sum(np.outer(values, values) * vol_matrix)
                portfolio_volatility = np.sqrt(portfolio_variance) / portfolio_value if portfolio_value > 0 else 0
                
                # Calculate portfolio VaR and ES
                portfolio_var = self._calculate_var(portfolio_value, portfolio_volatility, self.var_confidence)
                portfolio_es = self._calculate_es(portfolio_value, portfolio_volatility, self.es_confidence)
        
        # Calculate portfolio exposure
        portfolio_exposure = sum(abs(p["value"]) for p in portfolio_state.get("positions", []))
        portfolio_exposure_ratio = portfolio_exposure / portfolio_value if portfolio_value > 0 else 0
        
        # Calculate portfolio concentration
        concentration = self._calculate_concentration([p["value"] for p in portfolio_state.get("positions", [])])
        
        # Store metrics
        portfolio_metrics = {
            "value": portfolio_value,
            "volatility": portfolio_volatility,
            "var": portfolio_var,
            "es": portfolio_es,
            "exposure": portfolio_exposure,
            "exposure_ratio": portfolio_exposure_ratio,
            "concentration": concentration
        }
        
        return portfolio_metrics
    
    async def _calculate_correlation_matrix(self) -> Optional[Dict]:
        """
        Calculate correlation matrix for all symbols.
        
        Returns:
            Dict: Correlation matrix or None if not enough data
        """
        # Get symbols with enough data
        symbols = []
        for symbol, returns in self.returns_history.items():
            if len(returns) >= self.correlation_window:
                symbols.append(symbol)
        
        # Skip if not enough symbols
        if len(symbols) < 2:
            return None
        
        # Create correlation matrix
        correlation_matrix = {}
        
        for i, symbol1 in enumerate(symbols):
            correlation_matrix[symbol1] = {}
            
            for j, symbol2 in enumerate(symbols):
                if i == j:
                    # Correlation with self is 1
                    correlation_matrix[symbol1][symbol2] = 1.0
                elif j > i:
                    # Calculate correlation
                    returns1 = [r["return"] for r in self.returns_history[symbol1][-self.correlation_window:]]
                    returns2 = [r["return"] for r in self.returns_history[symbol2][-self.correlation_window:]]
                    
                    correlation = np.corrcoef(returns1, returns2)[0, 1]
                    
                    # Store correlation
                    correlation_matrix[symbol1][symbol2] = correlation
                    
                    # Store symmetric correlation
                    if symbol2 not in correlation_matrix:
                        correlation_matrix[symbol2] = {}
                    correlation_matrix[symbol2][symbol1] = correlation
        
        return correlation_matrix
    
    def _calculate_var(self, value: float, volatility: float, confidence: float) -> float:
        """
        Calculate Value at Risk (VaR).
        
        Args:
            value: Position or portfolio value
            volatility: Volatility
            confidence: Confidence level
            
        Returns:
            float: Value at Risk
        """
        # Calculate VaR using normal distribution
        z_score = stats.norm.ppf(1 - confidence)
        var = value * volatility * z_score
        
        return abs(var)
    
    def _calculate_es(self, value: float, volatility: float, confidence: float) -> float:
        """
        Calculate Expected Shortfall (ES).
        
        Args:
            value: Position or portfolio value
            volatility: Volatility
            confidence: Confidence level
            
        Returns:
            float: Expected Shortfall
        """
        # Calculate ES using normal distribution
        z_score = stats.norm.ppf(1 - confidence)
        es = value * volatility * stats.norm.pdf(z_score) / (1 - confidence)
        
        return abs(es)
    
    def _calculate_max_drawdown(self, prices: List[float]) -> float:
        """
        Calculate maximum drawdown.
        
        Args:
            prices: List of prices
            
        Returns:
            float: Maximum drawdown
        """
        # Calculate maximum drawdown
        max_drawdown = 0
        peak = prices[0]
        
        for price in prices:
            if price > peak:
                peak = price
            else:
                drawdown = (peak - price) / peak
                max_drawdown = max(max_drawdown, drawdown)
        
        return max_drawdown
    
    def _calculate_concentration(self, values: List[float]) -> float:
        """
        Calculate portfolio concentration.
        
        Args:
            values: List of position values
            
        Returns:
            float: Concentration metric (0-1)
        """
        # Calculate Herfindahl-Hirschman Index (HHI)
        if not values or sum(abs(v) for v in values) == 0:
            return 0
        
        # Normalize values
        abs_values = [abs(v) for v in values]
        total = sum(abs_values)
        weights = [v / total for v in abs_values]
        
        # Calculate HHI
        hhi = sum(w * w for w in weights)
        
        # Normalize HHI to 0-1 range
        n = len(values)
        normalized_hhi = (hhi - 1/n) / (1 - 1/n) if n > 1 else 1
        
        return normalized_hhi
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up risk calculator...")
        # No resources to clean up
        logger.info("Risk calculator cleaned up successfully")
