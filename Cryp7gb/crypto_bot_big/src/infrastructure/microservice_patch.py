"""
Microservice Patch for Institutional Crypto Trading System

This module patches the microservice class to use the simple message bus instead of Kafka.
"""

import asyncio
import logging
import os
import socket
import time
from typing import Any, Callable, Dict, List, Optional

from src.infrastructure.simple_message_bus import SimpleMessageBus
from src.services.registry.service_registry import ServiceRegistryClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MicroservicePatch:
    """
    Patch for the microservice class to use the simple message bus instead of Kafka.
    This class is meant to be used as a mixin to replace the message bus initialization
    in the original microservice class.
    """
    
    async def patch_start(self):
        """Patched start method that uses the simple message bus."""
        try:
            self.logger.info(f"Starting {self.service_name} microservice with simple message bus...")
            self.running = True
            self.start_time = time.time()

            # Start health check system
            await self.health_check.start()

            # Load configuration
            await self.load_config()

            # Initialize simple message bus instead of Kafka
            self.logger.info("Initializing simple message bus...")
            self.message_bus = SimpleMessageBus(
                client_id=f"{self.service_name}-{self.instance_id}"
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

            self.logger.info(f"{self.service_name} microservice started successfully")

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
            self.logger.error(f"Error starting {self.service_name} microservice: {e}")
            await self.stop()
            raise

def apply_patch():
    """Apply the patch to the microservice class."""
    from src.infrastructure.microservice import Microservice
    
    # Save the original start method
    original_start = Microservice.start
    
    # Replace with the patched method
    Microservice.start = MicroservicePatch.patch_start
    
    logger.info("Applied patch to Microservice class to use simple message bus")
    
    return original_start
