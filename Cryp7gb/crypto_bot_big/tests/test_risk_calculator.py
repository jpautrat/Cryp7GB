"""
Test script for risk calculator.

This script tests the risk calculator component with sample data.
"""

import asyncio
import json
import logging
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict, List

from services.risk.risk_calculator import RiskCalculator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_sample_price_history(
    symbols: List[str],
    days: int = 30,
    volatility: Dict[str, float] = None
) -> Dict[str, List[Dict]]:
    """
    Generate sample price history for testing.
    
    Args:
        symbols: List of symbols
        days: Number of days of history
        volatility: Dictionary of volatility by symbol
        
    Returns:
        Dict: Price history by symbol
    """
    if volatility is None:
        volatility = {symbol: 0.02 for symbol in symbols}
    
    price_history = {}
    
    for symbol in symbols:
        # Initial price
        if symbol == "BTC/USD":
            initial_price = 50000.0
        elif symbol == "ETH/USD":
            initial_price = 3000.0
        else:
            initial_price = 1.0
        
        # Generate price series
        prices = [initial_price]
        timestamps = [time.time() - days * 86400]
        
        for i in range(1, days * 24):  # Hourly data
            # Random return with specified volatility
            ret = np.random.normal(0, volatility[symbol])
            
            # Calculate new price
            new_price = prices[-1] * (1 + ret)
            
            # Add to series
            prices.append(new_price)
            timestamps.append(timestamps[0] + i * 3600)
        
        # Create price history
        price_history[symbol] = [
            {"timestamp": timestamps[i], "price": prices[i]}
            for i in range(len(prices))
        ]
    
    return price_history

async def test_risk_calculator_with_sample_data():
    """Test the risk calculator with sample data."""
    logger.info("Testing risk calculator with sample data...")
    
    # Create risk calculator
    calculator = RiskCalculator()
    await calculator.initialize()
    
    # Generate sample price history
    symbols = ["BTC/USD", "ETH/USD", "XRP/USD"]
    volatility = {
        "BTC/USD": 0.03,
        "ETH/USD": 0.04,
        "XRP/USD": 0.05
    }
    
    price_history = generate_sample_price_history(symbols, days=30, volatility=volatility)
    
    # Set price history in calculator
    calculator.price_history = price_history
    
    # Calculate returns history
    for symbol in symbols:
        calculator.returns_history[symbol] = []
        for i in range(1, len(price_history[symbol])):
            prev_price = price_history[symbol][i-1]["price"]
            current_price = price_history[symbol][i]["price"]
            ret = current_price / prev_price - 1
            
            calculator.returns_history[symbol].append({
                "timestamp": price_history[symbol][i]["timestamp"],
                "return": ret
            })
    
    # Create sample portfolio state
    portfolio_state = {
        "total_value": 100000.0,
        "positions": [
            {
                "symbol": "BTC/USD",
                "amount": 1.0,
                "value": 50000.0
            },
            {
                "symbol": "ETH/USD",
                "amount": 10.0,
                "value": 30000.0
            },
            {
                "symbol": "XRP/USD",
                "amount": 10000.0,
                "value": 10000.0
            }
        ]
    }
    
    # Create sample market state
    market_state = {
        "BTC/USD": {
            "symbol": "BTC/USD",
            "ticker": {
                "last": price_history["BTC/USD"][-1]["price"],
                "bid": price_history["BTC/USD"][-1]["price"] * 0.999,
                "ask": price_history["BTC/USD"][-1]["price"] * 1.001,
                "volume": 1000.0
            },
            "timestamp": price_history["BTC/USD"][-1]["timestamp"]
        },
        "ETH/USD": {
            "symbol": "ETH/USD",
            "ticker": {
                "last": price_history["ETH/USD"][-1]["price"],
                "bid": price_history["ETH/USD"][-1]["price"] * 0.999,
                "ask": price_history["ETH/USD"][-1]["price"] * 1.001,
                "volume": 5000.0
            },
            "timestamp": price_history["ETH/USD"][-1]["timestamp"]
        },
        "XRP/USD": {
            "symbol": "XRP/USD",
            "ticker": {
                "last": price_history["XRP/USD"][-1]["price"],
                "bid": price_history["XRP/USD"][-1]["price"] * 0.999,
                "ask": price_history["XRP/USD"][-1]["price"] * 1.001,
                "volume": 10000000.0
            },
            "timestamp": price_history["XRP/USD"][-1]["timestamp"]
        }
    }
    
    # Calculate risk metrics
    risk_metrics = await calculator.calculate_risk_metrics(
        portfolio_state=portfolio_state,
        market_state=market_state
    )
    
    # Print risk metrics
    logger.info("Risk metrics:")
    logger.info(f"Portfolio metrics: {json.dumps(risk_metrics['portfolio'], indent=2)}")
    logger.info(f"Position metrics: {json.dumps(risk_metrics['positions'], indent=2)}")
    
    # Calculate correlation matrix
    correlation_matrix = await calculator._calculate_correlation_matrix()
    
    # Print correlation matrix
    if correlation_matrix:
        logger.info("Correlation matrix:")
        for symbol1 in symbols:
            for symbol2 in symbols:
                if symbol1 in correlation_matrix and symbol2 in correlation_matrix[symbol1]:
                    logger.info(f"{symbol1} - {symbol2}: {correlation_matrix[symbol1][symbol2]:.4f}")
    
    # Clean up
    await calculator.cleanup()
    
    logger.info("Risk calculator test completed")

async def test_risk_metrics_visualization():
    """Test risk metrics visualization."""
    logger.info("Testing risk metrics visualization...")
    
    # Create risk calculator
    calculator = RiskCalculator()
    await calculator.initialize()
    
    # Generate sample price history
    symbols = ["BTC/USD", "ETH/USD", "XRP/USD"]
    volatility = {
        "BTC/USD": 0.03,
        "ETH/USD": 0.04,
        "XRP/USD": 0.05
    }
    
    price_history = generate_sample_price_history(symbols, days=30, volatility=volatility)
    
    # Set price history in calculator
    calculator.price_history = price_history
    
    # Calculate returns history
    for symbol in symbols:
        calculator.returns_history[symbol] = []
        for i in range(1, len(price_history[symbol])):
            prev_price = price_history[symbol][i-1]["price"]
            current_price = price_history[symbol][i]["price"]
            ret = current_price / prev_price - 1
            
            calculator.returns_history[symbol].append({
                "timestamp": price_history[symbol][i]["timestamp"],
                "return": ret
            })
    
    # Create sample portfolio states with different allocations
    portfolio_states = []
    
    # Equal allocation
    portfolio_states.append({
        "name": "Equal Allocation",
        "state": {
            "total_value": 100000.0,
            "positions": [
                {
                    "symbol": "BTC/USD",
                    "amount": 0.667,
                    "value": 33333.0
                },
                {
                    "symbol": "ETH/USD",
                    "amount": 11.111,
                    "value": 33333.0
                },
                {
                    "symbol": "XRP/USD",
                    "amount": 33333.0,
                    "value": 33333.0
                }
            ]
        }
    })
    
    # BTC heavy
    portfolio_states.append({
        "name": "BTC Heavy",
        "state": {
            "total_value": 100000.0,
            "positions": [
                {
                    "symbol": "BTC/USD",
                    "amount": 1.5,
                    "value": 75000.0
                },
                {
                    "symbol": "ETH/USD",
                    "amount": 5.0,
                    "value": 15000.0
                },
                {
                    "symbol": "XRP/USD",
                    "amount": 10000.0,
                    "value": 10000.0
                }
            ]
        }
    })
    
    # ETH heavy
    portfolio_states.append({
        "name": "ETH Heavy",
        "state": {
            "total_value": 100000.0,
            "positions": [
                {
                    "symbol": "BTC/USD",
                    "amount": 0.3,
                    "value": 15000.0
                },
                {
                    "symbol": "ETH/USD",
                    "amount": 25.0,
                    "value": 75000.0
                },
                {
                    "symbol": "XRP/USD",
                    "amount": 10000.0,
                    "value": 10000.0
                }
            ]
        }
    })
    
    # Create sample market state
    market_state = {
        "BTC/USD": {
            "symbol": "BTC/USD",
            "ticker": {
                "last": price_history["BTC/USD"][-1]["price"],
                "bid": price_history["BTC/USD"][-1]["price"] * 0.999,
                "ask": price_history["BTC/USD"][-1]["price"] * 1.001,
                "volume": 1000.0
            },
            "timestamp": price_history["BTC/USD"][-1]["timestamp"]
        },
        "ETH/USD": {
            "symbol": "ETH/USD",
            "ticker": {
                "last": price_history["ETH/USD"][-1]["price"],
                "bid": price_history["ETH/USD"][-1]["price"] * 0.999,
                "ask": price_history["ETH/USD"][-1]["price"] * 1.001,
                "volume": 5000.0
            },
            "timestamp": price_history["ETH/USD"][-1]["timestamp"]
        },
        "XRP/USD": {
            "symbol": "XRP/USD",
            "ticker": {
                "last": price_history["XRP/USD"][-1]["price"],
                "bid": price_history["XRP/USD"][-1]["price"] * 0.999,
                "ask": price_history["XRP/USD"][-1]["price"] * 1.001,
                "volume": 10000000.0
            },
            "timestamp": price_history["XRP/USD"][-1]["timestamp"]
        }
    }
    
    # Calculate risk metrics for each portfolio
    risk_metrics_list = []
    
    for portfolio in portfolio_states:
        risk_metrics = await calculator.calculate_risk_metrics(
            portfolio_state=portfolio["state"],
            market_state=market_state
        )
        
        risk_metrics_list.append({
            "name": portfolio["name"],
            "metrics": risk_metrics
        })
    
    # Print risk metrics
    for risk_metrics_item in risk_metrics_list:
        logger.info(f"Risk metrics for {risk_metrics_item['name']}:")
        logger.info(f"Portfolio metrics: {json.dumps(risk_metrics_item['metrics']['portfolio'], indent=2)}")
    
    # Plot risk metrics comparison
    plt.figure(figsize=(12, 8))
    
    # VaR comparison
    plt.subplot(2, 2, 1)
    names = [item["name"] for item in risk_metrics_list]
    var_values = [item["metrics"]["portfolio"]["var"] for item in risk_metrics_list]
    plt.bar(names, var_values)
    plt.title("Value at Risk (VaR)")
    plt.ylabel("USD")
    
    # ES comparison
    plt.subplot(2, 2, 2)
    es_values = [item["metrics"]["portfolio"]["es"] for item in risk_metrics_list]
    plt.bar(names, es_values)
    plt.title("Expected Shortfall (ES)")
    plt.ylabel("USD")
    
    # Volatility comparison
    plt.subplot(2, 2, 3)
    volatility_values = [item["metrics"]["portfolio"]["volatility"] for item in risk_metrics_list]
    plt.bar(names, volatility_values)
    plt.title("Portfolio Volatility")
    plt.ylabel("Volatility")
    
    # Concentration comparison
    plt.subplot(2, 2, 4)
    concentration_values = [item["metrics"]["portfolio"]["concentration"] for item in risk_metrics_list]
    plt.bar(names, concentration_values)
    plt.title("Portfolio Concentration")
    plt.ylabel("Concentration (0-1)")
    
    plt.tight_layout()
    plt.savefig("risk_metrics_comparison.png")
    logger.info("Saved risk metrics comparison to risk_metrics_comparison.png")
    
    # Clean up
    await calculator.cleanup()
    
    logger.info("Risk metrics visualization test completed")

async def main():
    """Run all tests."""
    await test_risk_calculator_with_sample_data()
    await test_risk_metrics_visualization()

if __name__ == "__main__":
    asyncio.run(main())
