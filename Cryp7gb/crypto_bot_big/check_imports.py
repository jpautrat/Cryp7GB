#!/usr/bin/env python
"""
Check if we can import required modules.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")

try:
    import fastapi
    print(f"fastapi version: {fastapi.__version__}")
except ImportError as e:
    print(f"Error importing fastapi: {e}")

try:
    import uvicorn
    print(f"uvicorn version: {uvicorn.__version__}")
except ImportError as e:
    print(f"Error importing uvicorn: {e}")

try:
    import aiohttp
    print(f"aiohttp version: {aiohttp.__version__}")
except ImportError as e:
    print(f"Error importing aiohttp: {e}")

try:
    import torch
    print(f"torch version: {torch.__version__}")
except ImportError as e:
    print(f"Error importing torch: {e}")

try:
    import numpy
    print(f"numpy version: {numpy.__version__}")
except ImportError as e:
    print(f"Error importing numpy: {e}")

try:
    import pandas
    print(f"pandas version: {pandas.__version__}")
except ImportError as e:
    print(f"Error importing pandas: {e}")

try:
    import sklearn
    print(f"sklearn version: {sklearn.__version__}")
except ImportError as e:
    print(f"Error importing sklearn: {e}")

try:
    import src
    print("src module found")
except ImportError as e:
    print(f"Error importing src: {e}")
