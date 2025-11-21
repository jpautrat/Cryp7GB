# Institutional-Grade Risk Management Service

This service provides institutional-grade risk management for the cryptocurrency trading system. It includes advanced features such as market regime detection, correlation-based position sizing, drawdown protection, circuit breakers, and multi-timeframe risk analysis.

## CRITICAL PRIORITY NOTE

This system is designed to operate EXCLUSIVELY with real market data and real portfolio values. There are:

- **NO dummy or random data** - All calculations use actual market data
- **NO test modes** - The system operates in live trading mode only
- **NO simulated strategies** - All trading decisions are based on real market conditions
- **NO safety restrictions** - The system executes real trades with real money

This is a true institutional-grade system that enforces strict validation to ensure it only operates with real data and models.

## Features

### Market Regime Detection

The market regime detector identifies different market conditions to adapt trading strategies accordingly:

- **Trending Bullish**: Strong upward trend
- **Trending Bearish**: Strong downward trend
- **Ranging Low Volatility**: Sideways movement with low volatility
- **Ranging High Volatility**: Sideways movement with high volatility
- **Breakout**: Price breaking out of a range
- **Breakdown**: Price breaking down from a range
- **Extreme Volatility**: Unusually high volatility

### Correlation-Based Position Sizing

The correlation manager analyzes correlations between assets to:

- Group assets into correlated clusters
- Limit exposure to highly correlated assets
- Adjust position sizes based on correlation
- Prevent overexposure to a single market factor

### Drawdown Protection

The drawdown protection system provides:

- Real-time drawdown monitoring
- Dynamic position sizing based on drawdown
- Warning levels for increasing drawdown
- Automatic trading suspension at maximum drawdown

### Circuit Breakers

Circuit breakers provide protection against extreme market conditions:

- Multi-timeframe price change monitoring
- Automatic trading suspension during extreme volatility
- Cooldown periods after circuit breaker activation
- Gradual recovery after circuit breaker events

### Multi-Timeframe Risk Analysis

The multi-timeframe risk analyzer provides:

- Risk metrics across multiple timeframes (1m, 5m, 15m, 1h, 4h, 1d)
- Aggregated risk metrics with timeframe weighting
- Value at Risk (VaR) and Expected Shortfall (ES) calculations
- Volatility analysis across timeframes

## API Endpoints

### Basic Risk Management

- `GET /risk/metrics`: Get current risk metrics
- `GET /risk/limits`: Get current risk limits
- `POST /risk/limits`: Update risk limits
- `GET /risk/events`: Get risk events
- `POST /risk/check`: Check if an order passes risk checks

### Advanced Risk Management

- `GET /risk/market-regime/{symbol}`: Get current market regime for a symbol
- `GET /risk/correlation/{symbol}`: Get correlation data for a symbol
- `GET /risk/drawdown`: Get current drawdown status and circuit breaker state
- `GET /risk/multi-timeframe/{symbol}`: Get multi-timeframe risk metrics for a symbol

## Configuration

The risk management service is configured through the `config/risk_management.json` file:

```json
{
    "risk": {
        "portfolio_stop_loss": 0.15,
        "position_stop_loss": 0.05,
        "max_correlation": 0.7,
        "volatility_threshold": 0.05,
        "max_exposure": 0.8,
        "min_liquidity": 1000000,
        "var_confidence": 0.95,
        "es_confidence": 0.95,
        "volatility_window": 30,
        "correlation_window": 30,
        "timeframes": ["1m", "5m", "15m", "1h", "4h", "1d"],
        "max_lookback_bars": 500,

        "market_regime": {
            "lookback_window": 100,
            "volatility_window": 20,
            "trend_window": 50,
            "extreme_vol_percentile": 0.95,
            "breakout_threshold": 2.0
        },

        "correlation": {
            "lookback_window": 100,
            "threshold": 0.7,
            "max_cluster_exposure": 0.3
        },

        "drawdown": {
            "max_drawdown_pct": 0.25,
            "warning_drawdown_pct": 0.15,
            "cooldown_period_s": 3600,
            "recovery_threshold_pct": 0.05,
            "position_scale_factor": 0.5
        },

        "circuit_breaker_levels": {
            "1m": 0.05,
            "5m": 0.08,
            "15m": 0.12,
            "1h": 0.15,
            "4h": 0.20,
            "1d": 0.25
        }
    }
}
```

## Usage

The risk management service is automatically started as part of the microservice architecture. It communicates with other services through the message bus and provides a REST API for direct interaction.

### Example: Checking Order Risk

```python
import aiohttp
import json

async def check_order_risk(order):
    async with aiohttp.ClientSession() as session:
        async with session.post("http://localhost:8504/risk/check", json=order) as response:
            return await response.json()

# Example usage
order = {
    "exchange": "kraken",
    "symbol": "BTC/USD",
    "side": "buy",
    "amount": 0.1
}

result = await check_order_risk(order)
print(result)
```

### Example: Getting Market Regime

```python
import aiohttp

async def get_market_regime(symbol):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"http://localhost:8504/risk/market-regime/{symbol}") as response:
            return await response.json()

# Example usage
regime = await get_market_regime("BTC/USD")
print(regime)
```
