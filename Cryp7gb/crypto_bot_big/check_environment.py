#!/usr/bin/env python
"""
Check the Python environment.
"""

import sys
import os
import site

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")
print(f"sys.path: {sys.path}")
print(f"site-packages: {site.getsitepackages()}")

# Try to find fastapi
for path in sys.path:
    fastapi_path = os.path.join(path, 'fastapi')
    if os.path.exists(fastapi_path):
        print(f"Found fastapi at: {fastapi_path}")
        break
else:
    print("fastapi not found in sys.path")
