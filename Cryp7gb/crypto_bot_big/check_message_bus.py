#!/usr/bin/env python
"""
Check if we can import the message bus module.
"""

import sys
import os

print(f"Python version: {sys.version}")
print(f"Python executable: {sys.executable}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")
print(f"sys.path: {sys.path}")

try:
    import msgpack
    print(f"msgpack version: {msgpack.version}")
    print(f"msgpack location: {msgpack.__file__}")
except ImportError as e:
    print(f"Error importing msgpack: {e}")

try:
    from src.infrastructure.message_bus import MessageBus
    print("Successfully imported MessageBus")
except ImportError as e:
    print(f"Error importing MessageBus: {e}")

try:
    from src.infrastructure.simple_message_bus import SimpleMessageBus
    print("Successfully imported SimpleMessageBus")
except ImportError as e:
    print(f"Error importing SimpleMessageBus: {e}")

try:
    from src.infrastructure.message_bus_factory import create_message_bus
    print("Successfully imported create_message_bus")
except ImportError as e:
    print(f"Error importing create_message_bus: {e}")

# Try to create a message bus
try:
    from src.infrastructure.message_bus_factory import create_message_bus
    message_bus = create_message_bus(force_simple=True)
    print(f"Successfully created message bus: {type(message_bus).__name__}")
except Exception as e:
    print(f"Error creating message bus: {e}")
