# Institutional-Grade Crypto Trading System - Fixed Version

This document provides instructions for running the fixed version of the Institutional-Grade Crypto Trading System.

## System Overview

This is an institutional-grade cryptocurrency trading system with a microservice architecture, designed to operate autonomously on real-world data using advanced machine learning models. The system trades on the Kraken exchange with comprehensive risk management and a browser-based UI.

## Key Features

- **Live Trading Only**: The system operates exclusively in live trading mode
- **Real Market Data**: All calculations use actual market data
- **Real Models**: Using actual pre-trained models with real weights
- **Risk Management**: Limiting positions to 15% of portfolio
- **Microservice Architecture**: Service registry, message bus, and multiple specialized services

## Fixed Issues

The fixed version addresses several issues with the original system:

1. **Service Registry Client Initialization**: Fixed the service registry client initialization to properly include service ports
2. **Simple Message Bus**: Implemented a simplified message bus that doesn't require Kafka
3. **Import Path Issues**: Fixed import path issues with a comprehensive import path fixer
4. **Service Port Assignment**: Assigned specific ports to each service to avoid conflicts
5. **System Controller**: Improved system controller that monitors and restarts crashed services

## Running the System

### Prerequisites

- Python 3.8 or higher
- Required Python packages (installed automatically by the startup script)
- Sufficient disk space (at least 10GB free)
- Sufficient RAM (at least 8GB)
- GPU recommended but not required

### Starting the System

1. Run the fixed system startup script:
   ```
   start_fixed_system.bat
   ```

   This script will:
   - Set the correct Python path
   - Install required packages
   - Fix import paths
   - Start the fixed system controller
   - Monitor and restart services as needed

2. The system will start all services in the correct dependency order:
   - Service Registry
   - Simple Message Bus
   - Market Data Service
   - Model Service
   - Risk Service
   - Portfolio Service
   - Strategy Service
   - Execution Service
   - API Gateway
   - Web Service
   - Monitor Service

3. Once all services are running, you can access the web interface at:
   ```
   http://localhost:8000
   ```

### Checking System Status

To check the status of all system services:

1. Run the system status checker:
   ```
   check_system_status_fixed.bat
   ```

   This will show:
   - Service registry status
   - Status of all registered services
   - Process information (CPU, memory usage)
   - Log file analysis

### Stopping the System

To stop the system:

1. Press Ctrl+C in the system controller console
2. The controller will gracefully shut down all services

## Troubleshooting

### Service Registry Issues

If the service registry fails to start:

1. Check the logs in `logs/service_registry.log`
2. Ensure port 8500 is not in use by another application
3. Restart the system with `start_fixed_system.bat`

### Service Crashes

If a service crashes:

1. The system controller will automatically attempt to restart it
2. Check the service's log file in the `logs` directory for error details
3. If a service repeatedly crashes, you may need to fix the underlying issue

### Import Path Issues

If you encounter import path issues:

1. Run the import path fixer manually:
   ```
   python fix_all_import_paths_comprehensive.py
   ```

2. Restart the system

## System Architecture

The system consists of the following components:

- **Service Registry**: Central registry for service discovery
- **Simple Message Bus**: In-memory message bus for inter-service communication
- **Market Data Service**: Fetches and processes market data
- **Model Service**: Manages machine learning models and predictions
- **Risk Service**: Handles risk management and monitoring
- **Portfolio Service**: Manages portfolio and positions
- **Strategy Service**: Implements trading strategies
- **Execution Service**: Handles order execution
- **API Gateway**: Provides unified API for all services
- **Web Service**: Serves the web-based UI
- **Monitor Service**: Monitors system health and performance

## Machine Learning Models

The system uses real, pre-trained models:

- **Transformer Model**: TimeSeriesTransformer architecture with 9 input features, 60 time steps
- **LSTM Model**: Long Short-Term Memory network for time series prediction
- **Random Forest Model**: Tree-based ensemble for regression
- **XGBoost Model**: Gradient boosting model (optional, requires installation)

All models are trained on real historical data and produce real predictions. The system includes strict validation to ensure no dummy or placeholder models are used.
