# Message Bus Fix for Institutional-Grade Crypto Trading System

This document provides instructions for fixing the message bus issue in the Institutional-Grade Crypto Trading System.

## Problem Description

The system is experiencing a continuous restart loop where services start but immediately crash. This is happening because:

1. The services are trying to use Kafka (port 9092) for the message bus
2. Kafka is not running or not properly configured
3. This causes the services to crash, and the system controller keeps restarting them

## Solution

The solution is to use the simple message bus instead of the Kafka-based message bus. This is done by:

1. Creating a message bus factory that can create either a Kafka-based or simple message bus
2. Patching the microservice class to use the simple message bus
3. Setting an environment variable to force the use of the simple message bus

## Fix Implementation

The following files have been created to fix the issue:

1. `fix_message_bus_issue.py`: A script that patches the microservice class and creates the message bus factory
2. `src/infrastructure/message_bus_factory.py`: A factory for creating message bus instances
3. `fix_message_bus_and_start.bat`: A batch file that fixes the issue and starts the system

## How to Fix the Issue

### Option 1: Run the Fix Script and Start the System

1. Run the fix script and start the system:
   ```
   fix_message_bus_and_start.bat
   ```

   This script will:
   - Fix the message bus issue by patching the microservice class
   - Fix import paths
   - Set environment variables to use the simple message bus
   - Start the system with the patched controller

### Option 2: Manual Fix

If you prefer to fix the issue manually:

1. Set the Python path:
   ```
   set PYTHONPATH=C:\Users\jpaut\Desktop\Cryp\Cryp2BigAugment\crypto_bot_big
   ```

2. Set the environment variable to use the simple message bus:
   ```
   set USE_SIMPLE_MESSAGE_BUS=true
   ```

3. Fix import paths:
   ```
   python fix_all_import_paths_comprehensive.py
   ```

4. Fix the message bus issue:
   ```
   python fix_message_bus_issue.py
   ```

5. Start the patched system:
   ```
   python start_patched_system.py
   ```

## Verification

To verify that the fix has been applied correctly:

1. Check the logs in `logs/fix_message_bus.log` for the message "Successfully fixed message bus issue"
2. Check the logs in `logs/patched_system.log` for messages indicating that services are starting with the simple message bus
3. Run the system status checker to verify that all services are running:
   ```
   python check_system_status_fixed.py
   ```

## Troubleshooting

If you encounter issues:

1. Check the logs in the `logs` directory for error messages
2. Ensure that all required packages are installed:
   ```
   pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil
   ```
3. Try running the fix script again:
   ```
   python fix_message_bus_issue.py
   ```
4. If the issue persists, try restarting the system:
   ```
   python start_patched_system.py
   ```
