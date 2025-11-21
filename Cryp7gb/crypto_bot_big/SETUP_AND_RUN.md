# Setting Up and Running the Trading System

This guide will help you set up and run the institutional-grade cryptocurrency trading system.

## Prerequisites

- Windows operating system
- Python 3.8+ installed
- Java 8+ installed (required for Kafka)
- Internet connection for downloading dependencies

## Step 1: Install Required Python Packages

Run the following command to install all required Python packages:

```
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv
```

## Step 2: Install and Start Kafka

The trading system uses Apache Kafka as its message bus for communication between services. Follow these steps to install and start Kafka:

1. Run the provided installation script:
   ```
   install_kafka.bat
   ```

2. After installation completes, start Zookeeper (required for Kafka):
   ```
   start_zookeeper.bat
   ```

3. In a new command prompt, start Kafka:
   ```
   start_kafka.bat
   ```

4. In a new command prompt, create the required Kafka topics:
   ```
   create_topics.bat
   ```

## Step 3: Start the Trading System

Once Kafka is running, you can start the trading system:

1. Run the fixed startup script:
   ```
   start_trading_system_fixed.bat
   ```

2. When prompted, type `LIVE` to confirm that you want to start live trading.

3. The system will start all required services in the correct order.

## Step 4: Monitor the System

Once the system is running, you can:

- Access the web interface at: http://localhost:8080
- Access the API Gateway at: http://localhost:8000
- Check the logs in the `logs` directory

## Step 5: Stop the System

To stop the trading system:

1. Press any key in the `start_trading_system_fixed.bat` window to perform a controlled shutdown.

2. Alternatively, for emergency shutdown, run:
   ```
   emergency_stop.bat
   ```

## Troubleshooting

If you encounter issues:

1. Check the log files in the `logs` directory for error messages.

2. Run the environment check script to verify your Python environment:
   ```
   python check_env.py
   ```

3. Check if Kafka is running properly:
   ```
   python check_kafka.py
   ```

4. Check the status of all services:
   ```
   check_system_status.bat
   ```

## System Constraints

The trading system operates with the following constraints:

- Maximum position size: 15% of portfolio value
- Maximum drawdown protection: 25%
- Maximum open positions: 10
- Fully autonomous trading without human intervention

## Important Notes

- The system will execute real trades with real money.
- Make sure you understand the risks before starting the system.
- The system will never make trades larger than 15% of your total portfolio value.
- All trading activities are logged for review.
