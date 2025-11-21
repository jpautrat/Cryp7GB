#!/usr/bin/env python
"""
Fix Message Bus Issue for Institutional Crypto Trading System

This script fixes the issue with services crashing due to Kafka dependency
by patching the microservice class to use the simple message bus.
"""

import os
import sys
import logging
import importlib
import inspect
import types
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/fix_message_bus.log')
    ]
)
logger = logging.getLogger(__name__)

def patch_microservice_class():
    """
    Patch the microservice class to use the simple message bus.
    """
    try:
        # Import the microservice module
        from src.infrastructure.microservice import Microservice
        
        # Import the message bus factory
        from src.infrastructure.message_bus_factory import create_message_bus
        
        # Get the original start method
        original_start = Microservice.start
        
        # Define the patched start method
        async def patched_start(self):
            """Patched start method that uses the simple message bus."""
            try:
                logger.info(f"Starting {self.service_name} microservice with simple message bus...")
                self.running = True
                self.start_time = time.time()

                # Start health check system
                await self.health_check.start()

                # Load configuration
                await self.load_config()

                # Initialize simple message bus instead of Kafka
                logger.info("Initializing simple message bus...")
                self.message_bus = create_message_bus(
                    bootstrap_servers=self.message_bus_servers,
                    client_id=f"{self.service_name}-{self.instance_id}",
                    force_simple=True
                )
                await self.message_bus.start()

                # Initialize service registry client
                self.registry_client = ServiceRegistryClient(
                    registry_host=self.registry_host,
                    registry_port=self.registry_port,
                    service_name=self.service_name,
                    service_host=socket.gethostname(),
                    service_port=self.port,
                    health_check_url=f"http://{socket.gethostname()}:{self.port}/health",
                    metadata={
                        "version": self.service_version,
                        "instance_id": self.instance_id
                    }
                )

                # Register with service registry
                await self.registry_client.register()

                # Initialize service-specific components
                await self.initialize()

                # Check dependency health
                await self.health_check.check_dependency_health(self.registry_client)

                logger.info(f"{self.service_name} microservice started successfully")

                # Start web server
                config = {
                    "app": self.app,
                    "host": self.host,
                    "port": self.port,
                    "log_level": "info"
                }

                # Run the web server
                import uvicorn
                server = uvicorn.Server(uvicorn.Config(**config))
                await server.serve()

            except Exception as e:
                logger.error(f"Error starting {self.service_name} microservice: {e}")
                await self.stop()
                raise
        
        # Import required modules for the patched method
        import time
        import socket
        from src.services.registry.service_registry import ServiceRegistryClient
        
        # Replace the start method
        Microservice.start = patched_start
        
        logger.info("Successfully patched Microservice.start method to use simple message bus")
        return True
        
    except Exception as e:
        logger.error(f"Error patching microservice class: {e}")
        return False

def create_message_bus_factory():
    """
    Create the message bus factory module if it doesn't exist.
    """
    try:
        # Check if the module already exists
        try:
            from src.infrastructure.message_bus_factory import create_message_bus
            logger.info("Message bus factory already exists")
            return True
        except ImportError:
            pass
        
        # Create the module
        factory_code = """
\"\"\"
Message Bus Factory for Institutional Crypto Trading System

This module provides a factory for creating message bus instances.
It can create either a Kafka-based message bus or a simple in-memory message bus
based on configuration.
\"\"\"

import logging
import os
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_message_bus(
    bootstrap_servers: str = 'localhost:9092',
    client_id: str = 'trading_system',
    max_batch_size: int = 16384,
    compression_type: str = 'lz4',
    thread_pool_size: int = 8,
    force_simple: bool = False
):
    \"\"\"
    Create a message bus instance based on configuration.
    
    Args:
        bootstrap_servers: Kafka bootstrap servers
        client_id: Client identifier
        max_batch_size: Maximum batch size in bytes
        compression_type: Compression algorithm (lz4, snappy, gzip)
        thread_pool_size: Size of thread pool for background tasks
        force_simple: Force using the simple message bus
        
    Returns:
        MessageBus: A message bus instance
    \"\"\"
    # Check if we should use the simple message bus
    use_simple = force_simple or os.environ.get('USE_SIMPLE_MESSAGE_BUS', 'false').lower() == 'true'
    
    if use_simple:
        logger.info("Using simple message bus")
        from src.infrastructure.simple_message_bus import SimpleMessageBus
        return SimpleMessageBus(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            max_batch_size=max_batch_size,
            compression_type=compression_type,
            thread_pool_size=thread_pool_size
        )
    else:
        logger.info("Using Kafka-based message bus")
        from src.infrastructure.message_bus import MessageBus
        return MessageBus(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            max_batch_size=max_batch_size,
            compression_type=compression_type,
            thread_pool_size=thread_pool_size
        )
"""
        
        # Create the directory if it doesn't exist
        os.makedirs('src/infrastructure', exist_ok=True)
        
        # Write the module
        with open('src/infrastructure/message_bus_factory.py', 'w') as f:
            f.write(factory_code)
        
        logger.info("Created message bus factory module")
        return True
        
    except Exception as e:
        logger.error(f"Error creating message bus factory: {e}")
        return False

def main():
    """Run the script."""
    logger.info("Starting message bus issue fix...")
    
    # Create message bus factory
    if not create_message_bus_factory():
        logger.error("Failed to create message bus factory")
        return False
    
    # Patch microservice class
    if not patch_microservice_class():
        logger.error("Failed to patch microservice class")
        return False
    
    logger.info("Successfully fixed message bus issue")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
