"""
Test script for infrastructure components.

This script tests the infrastructure components.
"""

import asyncio
import json
import logging
import os
import time
from typing import Dict

from src.infrastructure.config import Config, get_config
from src.infrastructure.message_bus import MessageBus
from src.infrastructure.microservice import Microservice

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_config():
    """Test the configuration manager."""
    logger.info("Testing configuration manager...")
    
    # Create test config file
    config_path = "test_config.json"
    
    # Create config
    config = {
        "system": {
            "max_threads": 16,
            "gpu_enabled": True
        },
        "trading": {
            "exchanges": ["kraken"],
            "trading_pairs": {
                "kraken": ["BTC/USD", "ETH/USD"]
            }
        }
    }
    
    # Save config
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    
    # Create config manager
    config_manager = Config(config_path)
    
    # Test get
    max_threads = config_manager.get("system.max_threads")
    gpu_enabled = config_manager.get("system.gpu_enabled")
    exchanges = config_manager.get("trading.exchanges")
    trading_pairs = config_manager.get("trading.trading_pairs.kraken")
    
    logger.info(f"max_threads: {max_threads}")
    logger.info(f"gpu_enabled: {gpu_enabled}")
    logger.info(f"exchanges: {exchanges}")
    logger.info(f"trading_pairs: {trading_pairs}")
    
    # Test get with default
    log_level = config_manager.get("system.log_level", "INFO")
    logger.info(f"log_level: {log_level}")
    
    # Test set
    config_manager.set("system.log_level", "DEBUG")
    log_level = config_manager.get("system.log_level")
    logger.info(f"log_level after set: {log_level}")
    
    # Test save
    config_manager.save()
    
    # Test global config
    global_config = get_config()
    global_config.config_path = config_path
    global_config.load_config()
    
    max_threads = global_config.get("system.max_threads")
    logger.info(f"max_threads from global config: {max_threads}")
    
    # Clean up
    os.remove(config_path)
    
    logger.info("Configuration manager test completed")

async def test_message_bus():
    """Test the message bus."""
    logger.info("Testing message bus...")
    
    # Create message bus
    message_bus = MessageBus()
    
    # Start message bus
    await message_bus.start()
    
    # Define callback
    async def handle_message(message):
        logger.info(f"Received message: {message}")
    
    # Subscribe to topic
    await message_bus.subscribe("test_topic", "test_group", handle_message)
    
    # Publish messages
    for i in range(5):
        success = await message_bus.publish("test_topic", {"index": i, "value": f"test_{i}"})
        logger.info(f"Published message {i}: {success}")
    
    # Wait for messages to be processed
    await asyncio.sleep(2)
    
    # Get metrics
    metrics = message_bus.get_metrics()
    logger.info(f"Message bus metrics: {metrics}")
    
    # Stop message bus
    await message_bus.stop()
    
    logger.info("Message bus test completed")

class TestMicroservice(Microservice):
    """Test microservice."""
    
    def __init__(self):
        """Initialize the test microservice."""
        super().__init__(
            service_name="test",
            service_version="1.0.0",
            host="localhost",
            port=8888
        )
    
    async def initialize(self):
        """Initialize the test microservice."""
        await super().initialize()
        logger.info("Test microservice initialized")

async def test_microservice():
    """Test the microservice base class."""
    logger.info("Testing microservice base class...")
    
    # Create microservice
    microservice = TestMicroservice()
    
    # Initialize microservice
    await microservice.initialize()
    
    # Test message bus
    await microservice.publish_message("test_topic", {"value": "test"})
    
    # Define callback
    async def handle_message(message):
        logger.info(f"Received message: {message}")
    
    # Subscribe to topic
    await microservice.subscribe_to_topic("test_topic", handle_message)
    
    # Publish message
    await microservice.publish_message("test_topic", {"value": "test2"})
    
    # Wait for message to be processed
    await asyncio.sleep(1)
    
    # Get metrics
    metrics = microservice.get_metrics()
    logger.info(f"Microservice metrics: {metrics}")
    
    # Clean up
    await microservice.cleanup()
    
    logger.info("Microservice base class test completed")

async def main():
    """Run all tests."""
    test_config()
    await test_message_bus()
    await test_microservice()

if __name__ == "__main__":
    asyncio.run(main())
