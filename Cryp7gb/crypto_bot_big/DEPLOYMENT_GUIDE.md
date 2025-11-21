# Institutional-Grade Cryptocurrency Trading System Deployment Guide

This guide provides step-by-step instructions for deploying and running the institutional-grade cryptocurrency trading system.

## System Requirements

- **Hardware**:
  - Intel i7-11800H processor or equivalent
  - 32GB RAM
  - NVIDIA RTX 3070 GPU or equivalent
  - Stable internet connection

- **Software**:
  - Windows 10/11
  - Python 3.7+ (3.9 recommended)
  - NVIDIA CUDA Toolkit 11.7+
  - Git

## Installation

1. **Clone the repository**:
   ```
   git clone <repository-url>
   cd crypto_bot_big
   ```

2. **Install dependencies**:
   ```
   pip install -r requirements.txt
   ```

3. **Configure Kraken API credentials**:
   - Open `config/exchange_config.json`
   - Update the Kraken API key and secret:
     ```json
     {
       "kraken": {
         "api_key": "YOUR_API_KEY",
         "api_secret": "YOUR_API_SECRET"
       }
     }
     ```

## Deployment

The system includes several batch files for easy deployment:

### 1. System Validation

First, validate that the system meets institutional-grade requirements:

```
validate_system_fixed.bat
```

This script checks:
- Real market data sources are accessible
- Machine learning models are properly trained (not dummy models)
- The system is configured for live trading mode
- Risk management is properly configured (15% portfolio limit)

### 2. Start the Trading System

To start the complete trading system with all microservices:

```
start_trading_system_fixed.bat
```

This batch file will:
1. Create necessary directories
2. Install required packages
3. Set the Python path
4. Start the service registry
5. Start all microservices in the correct order

The system will start in live trading mode and begin executing trades based on the machine learning models' predictions.

### 3. Monitor System Health

To monitor the health of all system components, start the health dashboard:

```
start_health_dashboard_fixed.bat
```

This will launch a web-based dashboard accessible at:
```
http://localhost:8510
```

## System Architecture

The system is built using a microservice architecture:

- **Market Data Service**: Collects and processes market data from Kraken
- **Feature Service**: Generates features for machine learning models
- **Model Service**: Manages machine learning models and predictions
- **Strategy Service**: Executes trading strategies based on model predictions
- **Risk Service**: Manages risk and position sizing (15% max position size)
- **Portfolio Service**: Manages the trading portfolio
- **Execution Service**: Executes trades on Kraken
- **API Gateway**: Provides a unified API for external clients
- **Web Service**: Serves the web-based UI
- **Monitor Service**: Monitors system health and performance
- **Service Registry**: Manages service discovery and registration

## Risk Management

The system includes comprehensive risk management features:

- **Position Sizing**: Maximum position size is 15% of portfolio value
- **Drawdown Protection**: Monitors drawdowns and implements circuit breakers
- **Market Regime Detection**: Identifies different market conditions
- **Correlation-Based Position Sizing**: Manages portfolio risk
- **Multi-Timeframe Risk Analysis**: Analyzes risk across multiple timeframes

## Machine Learning Models

The system uses several machine learning models:

- **Transformer Model**: For time series prediction
- **LSTM Model**: For price prediction
- **Random Forest Model**: For regression-based prediction
- **XGBoost Model**: For gradient boosting prediction

## Troubleshooting

If you encounter issues during deployment:

1. **Module Import Errors**:
   - Ensure the PYTHONPATH is set correctly in the batch files
   - Check that all `__init__.py` files exist in the directory structure

2. **Service Registry Connection Issues**:
   - Check if the service registry is running (`localhost:8500`)
   - Restart the service registry using `start_service_registry.bat`

3. **Market Data Service Issues**:
   - Verify your internet connection
   - Check Kraken API credentials
   - Restart the market data service

4. **Model Service Issues**:
   - Ensure the pre-trained models are in the correct location (`data/models/`)
   - Check GPU availability with `nvidia-smi`
   - Restart the model service

5. **System Integration Issues**:
   - Run the system integration test: `run_system_integration_test.bat`
   - Check the logs in the `logs/` directory for specific errors

## Important Notes

- This is a **live trading system** that will execute real trades with real money
- There are no test modes or simulations - all trading is live
- The system enforces a 15% portfolio limit per position for risk management
- All machine learning models are pre-trained with real data (not dummy models)
- The system requires a stable internet connection and access to Kraken's API

## Shutdown Procedure

To properly shut down the system, press any key in the main console window. This will:

1. Close any open positions (optional)
2. Stop all trading activities
3. Shut down all microservices in the correct order
4. Stop the message bus
5. Stop the service registry
