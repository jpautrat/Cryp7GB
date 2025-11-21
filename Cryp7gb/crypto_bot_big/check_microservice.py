#!/usr/bin/env python
"""
Check if we can import the microservice module.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")

try:
    from src.infrastructure.microservice import Microservice
    print("Successfully imported Microservice")
except ImportError as e:
    print(f"Error importing Microservice: {e}")

# Try to create a microservice
try:
    from src.infrastructure.microservice import Microservice

    microservice = Microservice(
        service_name="test_service",
        host="localhost",
        port=8000
    )
    print(f"Successfully created microservice: {microservice.service_name}")
except Exception as e:
    print(f"Error creating microservice: {e}")
