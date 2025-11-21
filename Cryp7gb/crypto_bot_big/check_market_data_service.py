#!/usr/bin/env python
"""
Check if we can import the market data service.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")

try:
    from src.services.market_data.market_data_service import MarketDataService
    print("Successfully imported MarketDataService")
except ImportError as e:
    print(f"Error importing MarketDataService: {e}")

# Try to create a market data service
try:
    from src.services.market_data.market_data_service import MarketDataService
    
    market_data_service = MarketDataService()
    print(f"Successfully created market data service: {market_data_service.service_name}")
except Exception as e:
    print(f"Error creating market data service: {e}")
