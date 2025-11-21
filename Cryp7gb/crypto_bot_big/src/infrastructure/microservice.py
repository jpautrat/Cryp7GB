"""
Base Microservice Class for Institutional Crypto Trading System

This module provides a base class for all microservices in the system.
It handles common functionality like service registration, message bus integration,
configuration management, and health checks.
"""

import asyncio
import json
import os
import signal
import socket
import time
from typing import Any, Callable, Dict, List, Optional, Union
import uuid

import aiohttp
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.infrastructure.message_bus import MessageBus
from src.services.registry.service_registry import ServiceRegistryClient
from src.infrastructure.logging_config import configure_logging, get_logger
from src.infrastructure.health_check import HealthCheck, HealthStatus, create_health_check_routes

# Configure logger
logger = get_logger(__name__, "microservice")

class Microservice:
    """
    Base class for all microservices in the trading system.
    Provides common functionality for service management.
    """

    def __init__(
        self,
        service_name: str,
        service_version: str = "1.0.0",
        host: str = "0.0.0.0",
        port: int = 8000,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None,
        dependencies: Optional[List[str]] = None,
        log_level: str = "INFO"
    ):
        """
        Initialize the microservice.

        Args:
            service_name: Name of this microservice
            service_version: Version of this microservice
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
            dependencies: List of dependent service names
            log_level: Logging level
        """
        self.service_name = service_name
        self.service_version = service_version
        self.host = host
        self.port = port
        self.registry_host = registry_host
        self.registry_port = registry_port
        self.message_bus_servers = message_bus_servers
        self.config_path = config_path

        # Generate unique instance ID
        self.instance_id = str(uuid.uuid4())

        # Configure service logger
        self.logger = configure_logging(
            service_name=service_name,
            log_level=log_level,
            log_file=f"{service_name}.log"
        )

        # Initialize components
        self.app = FastAPI(title=f"{service_name} Service", version=service_version)
        self.registry_client = None
        self.message_bus = None
        self.config = {}

        # Initialize health check system
        self.health_check = HealthCheck(
            service_name=service_name,
            instance_id=self.instance_id,
            version=service_version,
            dependencies=dependencies or []
        )

        # Service state
        self.running = False
        self.start_time = None
        self.metrics = {
            "requests_total": 0,
            "requests_failed": 0,
            "messages_processed": 0,
            "processing_time_ms": []
        }

        # Set up API routes
        self.setup_routes()

        # Set up CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Set up signal handlers
        self.setup_signal_handlers()

    def setup_routes(self):
        """Set up API routes for the microservice."""
        # Set up health check routes
        create_health_check_routes(self.app, self.health_check)

        # Additional metrics endpoint
        @self.app.get("/service-metrics")
        async def service_metrics():
            metrics_data = self.get_metrics()
            return metrics_data

    def setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown."""
        def handle_signal(sig, _):
            self.logger.info(f"Received signal {sig}, shutting down...")
            asyncio.create_task(self.stop())

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)

    async def start(self):
        """Start the microservice."""
        try:
            self.logger.info(f"Starting {self.service_name} microservice...")
            self.running = True
            self.start_time = time.time()

            # Start health check system
            await self.health_check.start()

            # Load configuration
            await self.load_config()

            # Initialize message bus using factory
            try:
                # Try to import the message bus factory
                from src.infrastructure.message_bus_factory import create_message_bus
                self.message_bus = create_message_bus(
                    bootstrap_servers=self.message_bus_servers,
                    client_id=f"{self.service_name}-{self.instance_id}"
                )
            except ImportError:
                # Fall back to the original message bus if factory not available
                from src.infrastructure.message_bus import MessageBus
                self.message_bus = MessageBus(
                    bootstrap_servers=self.message_bus_servers,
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
            server = uvicorn.Server(uvicorn.Config(**config))
            await server.serve()

        except Exception as e:
            self.logger.error(f"Error starting {self.service_name} microservice: {e}")
            self.health_check.status = HealthStatus.UNHEALTHY
            self.health_check.status_details = str(e)
            self.health_check.record_error(f"Startup error: {str(e)}")
            await self.stop()
            raise

    async def stop(self):
        """Stop the microservice."""
        if not self.running:
            return

        self.logger.info(f"Stopping {self.service_name} microservice...")
        self.running = False

        try:
            # Update health check status
            self.health_check.status = HealthStatus.STOPPING
            self.health_check.status_details = "Service is shutting down"

            # Stop service-specific components
            await self.cleanup()

            # Deregister from service registry
            if self.registry_client:
                await self.registry_client.deregister()

            # Stop message bus
            if self.message_bus:
                await self.message_bus.stop()

            # Stop health check system
            await self.health_check.stop()

            self.logger.info(f"{self.service_name} microservice stopped successfully")

        except Exception as e:
            self.logger.error(f"Error stopping {self.service_name} microservice: {e}")
            self.health_check.record_error(f"Shutdown error: {str(e)}")

    async def load_config(self):
        """Load configuration from file or environment variables."""
        try:
            # Load from file if specified
            if self.config_path and os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
                logger.info(f"Loaded configuration from {self.config_path}")

            # Override with environment variables
            env_prefix = f"{self.service_name.upper()}_"
            for key, value in os.environ.items():
                if key.startswith(env_prefix):
                    config_key = key[len(env_prefix):].lower()
                    # Try to parse as JSON for complex types
                    try:
                        self.config[config_key] = json.loads(value)
                    except json.JSONDecodeError:
                        self.config[config_key] = value

            logger.info(f"Configuration loaded with {len(self.config)} settings")

        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise

    async def initialize(self):
        """
        Initialize service-specific components.
        Override this method in subclasses.
        """
        pass

    async def cleanup(self):
        """
        Clean up service-specific components.
        Override this method in subclasses.
        """
        pass

    def get_metrics(self) -> Dict:
        """
        Get service metrics.
        Override this method in subclasses to add service-specific metrics.

        Returns:
            Dict: Service metrics
        """
        # Get basic service metrics
        metrics = {
            "service": self.service_name,
            "version": self.service_version,
            "instance_id": self.instance_id,
            "uptime_seconds": time.time() - self.start_time if self.start_time else 0,
            "requests_total": self.metrics["requests_total"],
            "requests_failed": self.metrics["requests_failed"],
            "messages_processed": self.metrics["messages_processed"]
        }

        # Calculate average processing time
        if self.metrics["processing_time_ms"]:
            metrics["avg_processing_time_ms"] = sum(self.metrics["processing_time_ms"]) / len(self.metrics["processing_time_ms"])
            metrics["max_processing_time_ms"] = max(self.metrics["processing_time_ms"])
            # Reset after reporting
            self.metrics["processing_time_ms"] = []
        else:
            metrics["avg_processing_time_ms"] = 0
            metrics["max_processing_time_ms"] = 0

        # Add message bus metrics if available
        if self.message_bus:
            message_bus_metrics = self.message_bus.get_metrics()
            metrics.update({f"message_bus_{k}": v for k, v in message_bus_metrics.items()})

        # Add health check metrics
        health_status = self.health_check.get_health_status()
        metrics.update({
            "health_status": health_status["status"],
            "dependency_health": health_status["dependencies"]
        })

        # Add system metrics from health check
        if "metrics" in health_status:
            metrics.update({f"system_{k}": v for k, v in health_status["metrics"].items()})

        return metrics

    async def discover_service(self, service_name: str) -> List[Dict]:
        """
        Discover instances of a service by name.

        Args:
            service_name: Name of the service to discover

        Returns:
            List of service instances
        """
        if not self.registry_client:
            logger.warning("Service registry client not initialized")
            return []

        return await self.registry_client.discover(service_name)

    async def publish_message(
        self,
        topic: str,
        message: Any,
        key: Optional[str] = None
    ) -> bool:
        """
        Publish a message to a topic.

        Args:
            topic: Topic to publish to
            message: Message to publish
            key: Message key for partitioning

        Returns:
            bool: Success status
        """
        if not self.message_bus:
            logger.warning("Message bus not initialized")
            return False

        return await self.message_bus.publish(topic, message, key)

    async def subscribe_to_topic(
        self,
        topic: str,
        callback: Callable[[Dict], None],
        group_id: Optional[str] = None
    ):
        """
        Subscribe to a topic and process messages with the provided callback.

        Args:
            topic: Topic to subscribe to
            callback: Callback function to process messages
            group_id: Consumer group ID (defaults to service name)
        """
        if not self.message_bus:
            logger.warning("Message bus not initialized")
            return

        if not group_id:
            group_id = f"{self.service_name}-{self.instance_id}"

        await self.message_bus.subscribe(topic, group_id, callback)
        logger.info(f"Subscribed to topic {topic} with group {group_id}")


# Example usage
class ExampleMicroservice(Microservice):
    """Example microservice implementation."""

    async def initialize(self):
        """Initialize service-specific components."""
        logger.info("Initializing example microservice...")

        # Subscribe to topics
        await self.subscribe_to_topic("example_topic", self.process_message)

        # Add custom routes
        @self.app.get("/example")
        async def example_endpoint():
            self.metrics["requests_total"] += 1
            return {"message": "Example endpoint"}

    async def process_message(self, message):
        """Process a message from the message bus."""
        start_time = time.time()

        try:
            logger.info(f"Processing message: {message}")
            # Process message logic here

            # Update metrics
            self.metrics["messages_processed"] += 1
            processing_time = (time.time() - start_time) * 1000
            self.metrics["processing_time_ms"].append(processing_time)

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    async def cleanup(self):
        """Clean up service-specific components."""
        logger.info("Cleaning up example microservice...")
        # Cleanup logic here

if __name__ == "__main__":
    # Run the example microservice
    service = ExampleMicroservice("example_service")
    asyncio.run(service.start())
