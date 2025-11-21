# Institutional-Grade Crypto Trading System - Startup Instructions

This document provides instructions for starting the institutional-grade cryptocurrency trading system.

## System Requirements

- Python 3.8 or higher
- CUDA-compatible GPU (NVIDIA RTX 3070 or better)
- 32GB RAM or more
- Windows 10 or higher

## Installation

1. Ensure you have Python 3.8+ installed
2. Install required packages:
   ```
   pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil sqlalchemy asyncpg influxdb-client
   ```

## Starting the System

### Option 1: Complete Startup (Recommended)

Run the complete startup script that installs all dependencies and starts all services:

```
start_trading_system_complete.bat
```

This script will:
1. Install all required dependencies
2. Set the correct Python path
3. Start all microservices in the correct order
4. Configure the system for live trading with real market data and models

### Option 2: Manual Startup

If you prefer to start services individually:

1. Set the Python path:
   ```
   set PYTHONPATH=%CD%
   ```

2. Start the service registry:
   ```
   python -m src.services.registry.service_registry
   ```

3. Start the message bus:
   ```
   python -m src.infrastructure.message_bus
   ```

4. Start other services as needed

## Monitoring the System

To monitor the system's health and performance, use the health dashboard:

```
start_health_dashboard_complete.bat
```

The dashboard provides:
- Real-time visualization of system health
- Service status monitoring
- System metrics visualization
- Alerting system

## Validating the System

To validate that the system is operating in a true institutional-grade manner:

```
validate_system_complete.bat
```

This validator ensures the system is using:
- REAL market data (no dummy or random data)
- REAL trained models (no dummy or random models)
- LIVE trading mode only (no simulation or test modes)
- Proper risk management (max position size 15% of portfolio)

## Troubleshooting

If you encounter issues:

1. Check the log files in the `logs` directory for error messages
2. Ensure all required packages are installed
3. Verify that the Python path is set correctly
4. Make sure all services are running (use `check_system_status.bat`)

Common issues:

- **ModuleNotFoundError: No module named 'msgpack'**: Install the msgpack package with `pip install msgpack`
- **ModuleNotFoundError: No module named 'infrastructure'**: Set the Python path with `set PYTHONPATH=%CD%`
- **Connection refused errors**: Ensure the service registry is running

## System Architecture

The system consists of the following microservices:

- **Service Registry**: Central registry for service discovery
- **Message Bus**: Kafka-based message bus for inter-service communication
- **Market Data Service**: Fetches and processes market data
- **Feature Service**: Generates features for machine learning models
- **Model Service**: Manages machine learning models and predictions
- **Risk Service**: Handles risk management and monitoring
- **Portfolio Service**: Manages portfolio and positions
- **Strategy Service**: Implements trading strategies
- **Execution Service**: Handles order execution
- **API Gateway**: Provides unified API for all services
- **Web Service**: Serves the web-based UI
- **Monitor Service**: Monitors system health and performance

## Important Notes

- This system is designed to operate EXCLUSIVELY with real market data and models
- The system enforces a maximum position size of 15% of the portfolio
- All trading is done in live mode with real money - there are no simulation or test modes
- The system includes comprehensive validation to ensure it meets institutional-grade standards
