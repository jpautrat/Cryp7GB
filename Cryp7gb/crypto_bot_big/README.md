# Institutional-Grade Cryptocurrency Trading System

This is a true institutional-grade cryptocurrency trading system that uses a microservice architecture to provide robust trading capabilities with comprehensive risk management, model versioning, and lifecycle management. The system operates exclusively with real market data, real machine learning models, and executes real trades on the Kraken exchange.

## CRITICAL PRIORITY

This system is designed to operate EXCLUSIVELY with real market data and real portfolio values:

- **NO dummy or random data** - All calculations use actual market data
- **NO test modes** - The system operates in live trading mode only
- **NO simulated strategies** - All trading decisions are based on real market conditions
- **NO safety restrictions** - The system executes real trades with real money
- **NO placeholder models** - Using actual pre-trained models with real weights

This is a true institutional-grade system that enforces strict validation to ensure it only operates with real data and models.

## Risk Management

This trading system implements comprehensive risk management:

- **Position Size Limits**: Maximum position size is strictly limited to 15% of total portfolio value
- **Drawdown Protection**: Trading is automatically paused if drawdown exceeds 25%
- **Concentration Limits**: Maximum concentration in a single asset is limited to 30% of portfolio
- **Fully Autonomous**: Trades automatically without requiring human intervention
- **Market Regime Detection**: Adjusts strategy based on market conditions
- **Correlation-Based Position Sizing**: Limits exposure to correlated assets
- **Circuit Breakers**: Automatically suspends trading during extreme market conditions

For detailed information about risk management features, see [Safety and Risk Management](docs/SAFETY_AND_RISK_MANAGEMENT.md).

## Features

- **Microservice Architecture**: Modular design with independent, specialized services
- **Model Versioning**: Comprehensive versioning system for machine learning models
- **Model Lifecycle Management**: Governance rules and approval workflows for model deployment
- **Advanced Risk Management**: Position sizing, drawdown protection, and concentration limits
- **Feature Engineering**: Technical indicators and market-specific features
- **Model Explainability**: Multiple methods to explain model predictions
- **High-Performance Serving**: Caching and batching for efficient model serving
- **Message-Based Communication**: Asynchronous communication between services
- **Service Discovery**: Automatic service registration and discovery
- **Monitoring and Metrics**: Comprehensive monitoring of system performance
- **Web-Based UI**: Browser-based interface for system management
- **Real-Time Market Data**: Live market data from Kraken exchange
- **GPU Acceleration**: Utilizes NVIDIA RTX 3070 GPU for model inference
- **Institutional-Grade Validation**: Ensures only real data and models are used

## Setup

1. Clone this repository
2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file with your Kraken API credentials:
   ```
   API_KEY=your_kraken_api_key
   API_SECRET=your_kraken_api_secret
   ```

## System Validation and Startup

### Validating the System

Before starting the trading system, you should run the validation script to ensure the system meets institutional-grade requirements:

```
validate_system.bat
```

This validation script performs comprehensive checks to ensure:
- Real market data is being used (no dummy or random data)
- Real trained models are being used (no dummy or random models)
- Live trading mode is enabled (no simulation or test modes)
- Proper risk management is configured (max position size 15% of portfolio)
- Real strategies are being used (no dummy or test strategies)

The system will not start if any of these validation checks fail.

### Starting the System

To start the institutional-grade live trading system, run:

```
start_trading_system_fixed.bat
```

This batch file will:
1. Run the system validator to ensure institutional-grade standards
2. Display institutional-grade warnings and constraints
3. Require explicit confirmation by typing 'LIVE' to start institutional-grade live trading
4. Start all microservices in the correct order with strict validation
5. Apply the 15% position size limit
6. Enforce real data and model validation

> **Note**: If you encounter module import errors, use the fixed deployment scripts that properly set the Python path.

**CRITICAL**: This system operates EXCLUSIVELY with real market data and executes real trades with real money:

- **NO dummy or random data** - All calculations use actual market data
- **NO test modes** - The system operates in live trading mode only
- **NO simulated strategies** - All trading decisions are based on real market conditions
- **NO safety restrictions** - The system executes real trades with real money
- **NO placeholder models** - Using actual pre-trained models with real weights

### System Integration Tools

The system includes several tools for system integration and monitoring:

```
run_system_integration_test.bat
```
This script runs a comprehensive system integration test that verifies:
- Service registration and discovery
- Message bus communication
- Health check system
- Logging system

```
start_health_dashboard_fixed.bat
```
This script starts the system health dashboard, which provides:
- Real-time visualization of system health
- Service status monitoring
- Dependency tracking
- System metrics visualization
- Alerting system

```
validate_system_fixed.bat
```
This script validates that the system is operating in a true institutional-grade manner:
- Using REAL market data (no dummy or random data)
- Using REAL trained models (no dummy or random models)
- NO simulation mode, NO test mode, NO dummy strategies
- Proper risk management (max position size 15% of portfolio)
- Real strategies (no dummy or test strategies)

### Web Interface

Once the system is running, you can access the web interface at:

```
http://localhost:5000
```

To start the web interface separately, run:

```
python run_dashboard.py
```

The web interface provides:
- **Dashboard**: Real-time portfolio performance, recent trades, and model predictions
- **Portfolio Management**: Asset allocation, holdings, trade history, and risk metrics
- **Model Analytics**: Performance tracking, feature importance, and model comparison
- **Trade Monitoring**: Live trade execution and history
- **System Status**: Health monitoring and performance metrics

The dashboard is built with Flask, Socket.IO, and Chart.js to provide a responsive and interactive experience. It connects directly to the trading system's model manager and risk manager to display real-time data.

### API Gateway

The API Gateway is available at:

```
http://localhost:8000
```

This provides a unified API for external clients to interact with the system.

**WARNING**: This system will execute real trades with real money automatically. Make sure you understand the risks before starting the system.

## System Architecture

The system is built using a microservice architecture, with each service responsible for a specific domain:

- **Market Data Service**: Collects and processes market data from exchanges
- **Feature Service**: Generates features for machine learning models
- **Model Service**: Manages machine learning models, including training, versioning, and inference
- **Strategy Service**: Executes trading strategies based on model predictions
- **Risk Service**: Manages risk and position sizing
- **Portfolio Service**: Manages the trading portfolio
- **Execution Service**: Executes trades on exchanges
- **API Gateway**: Provides a unified API for external clients
- **Web Service**: Serves the web-based UI
- **Monitor Service**: Monitors system health and performance
- **Service Registry**: Manages service discovery and registration

### System Integration

The system includes comprehensive integration features:

- **Centralized Logging**: Standardized logging across all microservices with service context
- **Health Check System**: Real-time health monitoring of all services with dependency tracking
- **Service Discovery**: Automatic registration and discovery of microservices
- **Message Bus**: High-performance asynchronous communication between services
- **System Health Dashboard**: Real-time visualization of system health and metrics
- **Dependency Tracking**: Automatic tracking of service dependencies and health
- **Metrics Collection**: Comprehensive metrics collection across all services
- **Alerting System**: Real-time alerts for system issues and anomalies

For detailed information about system integration, see [System Integration Guide](docs/system_integration.md).

## Risk Management

The system includes comprehensive risk management features:

- **Position Size Limits**: Maximum 15% of portfolio per position
- **Drawdown Protection**: Automatic trading pause at 25% drawdown
- **Concentration Limits**: Maximum 30% in a single asset
- **Fully Autonomous**: Trades automatically without human intervention
- **Daily Trade Limits**: Maximum number of trades per day
- **Maximum Open Positions**: Limited to 10 open positions

For more details, see [Safety and Risk Management](docs/SAFETY_AND_RISK_MANAGEMENT.md).

## Documentation

- [System Integration Guide](docs/system_integration.md)
- [Safety and Risk Management](docs/SAFETY_AND_RISK_MANAGEMENT.md)
- [Model Service README](src/services/model/README.md)
- [Examples README](examples/README.md)

## WARNING - INSTITUTIONAL-GRADE LIVE TRADING SYSTEM

This is an INSTITUTIONAL-GRADE LIVE TRADING SYSTEM that operates EXCLUSIVELY with real market data and executes real trades with real money:

- **NO dummy or random data** - All calculations use actual market data
- **NO test modes** - The system operates in live trading mode only
- **NO simulated strategies** - All trading decisions are based on real market conditions
- **NO safety restrictions** - The system executes real trades with real money
- **NO placeholder models** - Using actual pre-trained models with real weights

Trading cryptocurrencies involves significant risk. Use this system at your own risk. The authors are not responsible for any financial losses incurred from using this software.

## License

This project is proprietary and confidential. Unauthorized copying, distribution, or use is strictly prohibited. All rights reserved.
