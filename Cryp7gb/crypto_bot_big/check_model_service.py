#!/usr/bin/env python
"""
Check if we can import the model service.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")

try:
    from src.services.model.model_service import ModelService
    print("Successfully imported ModelService")
except ImportError as e:
    print(f"Error importing ModelService: {e}")

# Try to create a model service
try:
    from src.services.model.model_service import ModelService
    
    model_service = ModelService()
    print(f"Successfully created model service: {model_service.service_name}")
except Exception as e:
    print(f"Error creating model service: {e}")
