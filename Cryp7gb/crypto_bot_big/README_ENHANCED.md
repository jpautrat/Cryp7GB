# Institutional-Grade Cryptocurrency Trading Bot

This enhanced trading bot implements advanced machine learning models, comprehensive risk management, and high-performance execution for cryptocurrency trading on Kraken.

## Features

- **Multiple ML Models**: Integrates LSTM, Transformer, Autoencoder, Random Forest, and XGBoost models
- **GPU Acceleration**: Utilizes NVIDIA RTX 3070 GPU for deep learning models
- **Advanced Risk Management**: Implements 15% maximum position size, drawdown protection, and VaR
- **High-Performance Execution**: Optimized for low-latency trading with multi-core processing
- **Comprehensive Feature Engineering**: Generates 50+ technical indicators and advanced features
- **Anomaly Detection**: Uses autoencoder models to detect market anomalies
- **Adaptive Model Selection**: Selects optimal models based on market conditions

## Requirements

- Python 3.8+
- NVIDIA GPU with CUDA support (optional but recommended)
- Kraken API credentials (for live trading)

## Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file with your Kraken API credentials:
   ```
   KRAKEN_API_KEY=your_api_key
   KRAKEN_API_SECRET=your_api_secret
   ```

## Usage

### Quick Start

The easiest way to run the bot is using the provided batch file:

```
run_enhanced_bot.bat
```

This will:
1. Download all pre-trained models
2. Launch the bot in live trading mode
3. Launch the bot with optimal settings

### Manual Execution

You can also run the bot directly with custom parameters:

```
# Download pre-trained models
python enhanced_bot.py --download-models

# Run in live trading mode
python enhanced_bot.py --symbol BTC/USD --timeframe 1m
```

### Command Line Options

- `--exchange`: Exchange ID (default: kraken)
- `--symbol`: Trading symbol (default: BTC/USD)
- `--timeframe`: Candlestick timeframe (default: 1m)

- `--interval`: Scanning interval in seconds (default: 0.05)
- `--config`: Path to configuration file (default: config.json)
- `--no-gpu`: Disable GPU acceleration
- `--max-position`: Maximum position size as percentage of portfolio (default: 0.15)
- `--download-models`: Download pre-trained models

## Risk Management

The bot implements comprehensive risk management:

- **Position Size Limit**: Maximum 15% of portfolio per position
- **Drawdown Protection**: Automatically reduces position sizes during drawdowns
- **Value at Risk (VaR)**: Calculates and monitors VaR and Expected Shortfall
- **Maximum Open Positions**: Limits the number of concurrent positions
- **Profit Taking**: Implements dynamic profit-taking based on market conditions

## Machine Learning Models

The bot integrates multiple models from real GitHub repositories:

1. **LSTM Models**:
   - LSTM BTC-USD Model from CryptoPredictions repository
   - LSTM-XGBoost Hybrid Model for time series forecasting

2. **Transformer Models**:
   - Time-Series Transformer from TradeAI repository
   - Informer Model from TradeAI repository
   - Pyraformer Model from TradeAI repository

3. **Autoencoder Models**:
   - LSTM Autoencoder for anomaly detection in time series data

4. **Tree-Based Models**:
   - Random Forest model from CryptoPredictions repository
   - XGBoost model from CryptoPredictions repository

These models are downloaded directly from their GitHub repositories during setup.

## Performance Optimization

The bot is optimized for high-performance trading:

- **GPU Acceleration**: Uses CUDA for deep learning models
- **Multi-threading**: Utilizes all available CPU cores
- **Efficient Data Pipelines**: Minimizes latency between signal generation and execution
- **Caching**: Implements smart caching to reduce API calls
- **Asynchronous Processing**: Uses asynchronous execution where beneficial

## Configuration

You can customize the bot's behavior by editing `config.json`:

```json
{
    "trading": {
        "candle_limit": 200,
        "update_interval": 10,
        "scan_interval": 0.05,
        "trading_fee": 0.0026,
        "min_order_size_btc": 0.00005,
        "max_open_orders": 80,
        "confidence_threshold": 0.6
    },
    "risk": {
        "max_position_pct": 0.15,
        "max_drawdown_pct": 0.25,
        "max_open_positions": 10,
        "var_confidence": 0.95,
        "var_window": 100
    },
    "models": {
        "lstm": {
            "enabled": true,
            "path": "models/lstm_btc_usd.h5",
            "type": "keras",
            "weight": 0.3
        },
        "transformer": {
            "enabled": true,
            "path": "models/transformer_crypto.safetensors",
            "type": "pytorch",
            "weight": 0.3
        },
        "autoencoder": {
            "enabled": true,
            "path": "models/lstm_autoencoder.h5",
            "type": "keras",
            "weight": 0.1
        },
        "random_forest": {
            "enabled": true,
            "path": "models/rf_model.pkl",
            "type": "sklearn",
            "weight": 0.15
        },
        "xgboost": {
            "enabled": true,
            "path": "models/final_xgboost_model.pkl",
            "type": "sklearn",
            "weight": 0.15
        }
    }
}
```

## Logging

The bot logs all activities to both the console and `trading_bot.log`. This includes:

- Trading signals and executions
- Model predictions and confidence
- Risk metrics and portfolio status
- Performance statistics

## Warning

Trading cryptocurrencies involves significant risk. Use this bot at your own risk. The authors are not responsible for any financial losses incurred from using this software.

## License

This project is open source and available under the MIT License.
