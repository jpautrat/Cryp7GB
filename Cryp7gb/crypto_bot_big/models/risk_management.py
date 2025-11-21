#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Risk Management for Crypto Trading Bot

This module implements risk management functions for cryptocurrency trading.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union, Tuple

class RiskManager:
    """
    Risk Manager for cryptocurrency trading.
    
    Implements position sizing, risk limits, and drawdown protection.
    """
    
    def __init__(
        self,
        max_position_pct: float = 0.15,  # Maximum position size as percentage of portfolio
        max_drawdown_pct: float = 0.25,  # Maximum drawdown percentage
        max_open_positions: int = 10,    # Maximum number of open positions
        var_confidence: float = 0.95,    # Confidence level for Value at Risk
        var_window: int = 100,           # Window for VaR calculation
        initial_balance: float = 10000.0 # Initial portfolio balance
    ):
        """
        Initialize the risk manager.
        
        Args:
            max_position_pct: Maximum position size as percentage of portfolio
            max_drawdown_pct: Maximum drawdown percentage
            max_open_positions: Maximum number of open positions
            var_confidence: Confidence level for Value at Risk
            var_window: Window for VaR calculation
            initial_balance: Initial portfolio balance
        """
        self.max_position_pct = max_position_pct
        self.max_drawdown_pct = max_drawdown_pct
        self.max_open_positions = max_open_positions
        self.var_confidence = var_confidence
        self.var_window = var_window
        
        # Portfolio state
        self.portfolio_balance = initial_balance
        self.portfolio_peak = initial_balance
        self.open_positions = {}
        self.position_history = []
        self.drawdown_history = []
        
        # Risk metrics
        self.current_drawdown = 0.0
        self.max_historical_drawdown = 0.0
        self.value_at_risk = 0.0
        self.expected_shortfall = 0.0
        
        # Performance tracking
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_profit = 0.0
        self.total_loss = 0.0
    
    def calculate_position_size(
        self,
        symbol: str,
        price: float,
        confidence: float = 0.5,
        volatility: float = 0.0
    ) -> Dict:
        """
        Calculate position size based on risk parameters.
        
        Args:
            symbol: Trading symbol
            price: Current price
            confidence: Model confidence (0-1)
            volatility: Price volatility
            
        Returns:
            Dict: Position size information
        """
        # Calculate maximum position size based on portfolio percentage
        max_position_value = self.portfolio_balance * self.max_position_pct
        
        # Adjust position size based on confidence and volatility
        confidence_factor = confidence if confidence > 0 else 0.5
        volatility_factor = 1.0 - min(volatility * 10, 0.9)  # Reduce size for high volatility
        
        # Calculate adjusted position size
        adjusted_position_value = max_position_value * confidence_factor * volatility_factor
        
        # Calculate position size in units
        position_size = adjusted_position_value / price
        
        return {
            "symbol": symbol,
            "price": price,
            "max_position_value": max_position_value,
            "adjusted_position_value": adjusted_position_value,
            "position_size": position_size,
            "portfolio_percentage": adjusted_position_value / self.portfolio_balance
        }
    
    def check_risk_limits(self, symbol: str, price: float, size: float) -> Dict:
        """
        Check if a trade complies with risk limits.
        
        Args:
            symbol: Trading symbol
            price: Current price
            size: Position size
            
        Returns:
            Dict: Risk check results
        """
        # Calculate position value
        position_value = price * size
        
        # Check portfolio percentage
        portfolio_pct = position_value / self.portfolio_balance
        pct_limit_ok = portfolio_pct <= self.max_position_pct
        
        # Check drawdown
        drawdown_ok = self.current_drawdown < self.max_drawdown_pct
        
        # Check open positions
        positions_ok = len(self.open_positions) < self.max_open_positions
        
        # Overall approval
        approved = pct_limit_ok and drawdown_ok and positions_ok
        
        # Reasons for rejection
        reasons = []
        if not pct_limit_ok:
            reasons.append(f"Position size ({portfolio_pct:.2%}) exceeds limit ({self.max_position_pct:.2%})")
        if not drawdown_ok:
            reasons.append(f"Current drawdown ({self.current_drawdown:.2%}) exceeds limit ({self.max_drawdown_pct:.2%})")
        if not positions_ok:
            reasons.append(f"Maximum open positions ({self.max_open_positions}) reached")
        
        return {
            "approved": approved,
            "reasons": reasons,
            "position_percentage": portfolio_pct,
            "current_drawdown": self.current_drawdown,
            "open_positions": len(self.open_positions)
        }
    
    def update_portfolio_balance(self, new_balance: float):
        """
        Update portfolio balance and recalculate risk metrics.
        
        Args:
            new_balance: New portfolio balance
        """
        old_balance = self.portfolio_balance
        self.portfolio_balance = new_balance
        
        # Update portfolio peak
        if new_balance > self.portfolio_peak:
            self.portfolio_peak = new_balance
        
        # Calculate drawdown
        self.current_drawdown = 1.0 - (new_balance / self.portfolio_peak) if self.portfolio_peak > 0 else 0.0
        self.max_historical_drawdown = max(self.max_historical_drawdown, self.current_drawdown)
        
        # Record drawdown history
        self.drawdown_history.append(self.current_drawdown)
        
        # Trim history if too long
        if len(self.drawdown_history) > 1000:
            self.drawdown_history = self.drawdown_history[-1000:]
    
    def add_position(self, symbol: str, price: float, size: float):
        """
        Add a new position.
        
        Args:
            symbol: Trading symbol
            price: Entry price
            size: Position size
        """
        # Check if position already exists
        if symbol in self.open_positions:
            # Update existing position (average price)
            existing = self.open_positions[symbol]
            total_size = existing["size"] + size
            total_value = (existing["price"] * existing["size"]) + (price * size)
            avg_price = total_value / total_size if total_size > 0 else price
            
            self.open_positions[symbol] = {
                "symbol": symbol,
                "price": avg_price,
                "size": total_size,
                "value": total_value
            }
        else:
            # Add new position
            self.open_positions[symbol] = {
                "symbol": symbol,
                "price": price,
                "size": size,
                "value": price * size
            }
    
    def remove_position(self, symbol: str, price: float) -> Dict:
        """
        Remove a position and calculate profit/loss.
        
        Args:
            symbol: Trading symbol
            price: Exit price
            
        Returns:
            Dict: Position result
        """
        if symbol not in self.open_positions:
            return {"error": f"Position {symbol} not found"}
        
        position = self.open_positions[symbol]
        
        # Calculate profit/loss
        entry_value = position["price"] * position["size"]
        exit_value = price * position["size"]
        profit = exit_value - entry_value
        
        # Update performance metrics
        self.total_trades += 1
        if profit > 0:
            self.winning_trades += 1
            self.total_profit += profit
        else:
            self.losing_trades += 1
            self.total_loss += abs(profit)
        
        # Record position history
        self.position_history.append({
            "symbol": symbol,
            "entry_price": position["price"],
            "exit_price": price,
            "size": position["size"],
            "profit": profit,
            "profit_pct": profit / entry_value if entry_value > 0 else 0
        })
        
        # Remove position
        del self.open_positions[symbol]
        
        return {
            "symbol": symbol,
            "entry_price": position["price"],
            "exit_price": price,
            "size": position["size"],
            "profit": profit,
            "profit_pct": profit / entry_value if entry_value > 0 else 0
        }
    
    def calculate_value_at_risk(self, returns: np.ndarray) -> Tuple[float, float]:
        """
        Calculate Value at Risk (VaR) and Expected Shortfall.
        
        Args:
            returns: Array of historical returns
            
        Returns:
            Tuple[float, float]: (VaR, Expected Shortfall)
        """
        if len(returns) < 10:
            return 0.0, 0.0
        
        # Sort returns
        sorted_returns = np.sort(returns)
        
        # Calculate VaR
        var_index = int(len(sorted_returns) * (1 - self.var_confidence))
        var = abs(sorted_returns[var_index])
        
        # Calculate Expected Shortfall (average of losses beyond VaR)
        es_returns = sorted_returns[:var_index+1]
        es = abs(np.mean(es_returns)) if len(es_returns) > 0 else var
        
        self.value_at_risk = var
        self.expected_shortfall = es
        
        return var, es
    
    def get_risk_metrics(self) -> Dict:
        """
        Get current risk metrics.
        
        Returns:
            Dict: Risk metrics
        """
        # Calculate win rate
        win_rate = self.winning_trades / self.total_trades if self.total_trades > 0 else 0
        
        # Calculate profit factor
        profit_factor = self.total_profit / self.total_loss if self.total_loss > 0 else float('inf')
        
        # Calculate average profit/loss
        avg_profit = self.total_profit / self.winning_trades if self.winning_trades > 0 else 0
        avg_loss = self.total_loss / self.losing_trades if self.losing_trades > 0 else 0
        
        # Calculate risk-reward ratio
        risk_reward = avg_profit / avg_loss if avg_loss > 0 else float('inf')
        
        return {
            "portfolio_balance": self.portfolio_balance,
            "portfolio_peak": self.portfolio_peak,
            "current_drawdown": self.current_drawdown,
            "max_historical_drawdown": self.max_historical_drawdown,
            "value_at_risk": self.value_at_risk,
            "expected_shortfall": self.expected_shortfall,
            "open_positions": len(self.open_positions),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "risk_reward_ratio": risk_reward,
            "max_position_pct": self.max_position_pct,
            "max_drawdown_pct": self.max_drawdown_pct
        }
