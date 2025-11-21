"""
Trading Strategies for Institutional Crypto Trading System

This package provides implementations of various trading strategies.
"""

from .base_strategy import BaseStrategy
from .moving_average_crossover import MovingAverageCrossoverStrategy
from .rsi_oscillator import RSIOscillatorStrategy
from .lstm_predictor import LSTMPredictorStrategy

__all__ = [
    'BaseStrategy',
    'MovingAverageCrossoverStrategy',
    'RSIOscillatorStrategy',
    'LSTMPredictorStrategy'
]
