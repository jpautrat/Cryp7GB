#!/usr/bin/env python
"""
Check if we can import msgpack.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")

try:
    import msgpack
    print(f"msgpack version: {msgpack.version}")
    print(f"msgpack location: {msgpack.__file__}")
except ImportError as e:
    print(f"Error importing msgpack: {e}")
