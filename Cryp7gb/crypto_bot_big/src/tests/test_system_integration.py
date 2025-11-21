"""
System Integration Test for Institutional Crypto Trading System

This script tests the integration between microservices, including:
1. Service registration and discovery
2. Message bus communication
3. Health check system
4. Logging system
"""

import asyncio
import logging
import os
import sys
import time
from typing import Dict, List, Optional

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.infrastructure.logging_config import configure_logging, get_logger
from src.infrastructure.health_check import HealthCheck, HealthStatus
from src.infrastructure.message_bus import MessageBus
from src.infrastructure.microservice import Microservice
from src.services.registry.service_registry import ServiceRegistry, ServiceRegistryClient

# Configure logger
logger = configure_logging("system_integration_test", log_level="INFO")

class TestMicroservice(Microservice):
    """Test microservice for integration testing."""
    
    def __init__(
        self,
        service_name: str,
        port: int,
        registry_port: int,
        dependencies: Optional[List[str]] = None
    ):
        """Initialize the test microservice."""
        super().__init__(
            service_name=service_name,
            service_version="1.0.0",
            host="localhost",
            port=port,
            registry_host="localhost",
            registry_port=registry_port,
            message_bus_servers="localhost:9092",
            dependencies=dependencies
        )
        
        # Message handlers
        self.received_messages = []
    
    async def initialize(self):
        """Initialize service-specific components."""
        self.logger.info(f"Initializing {self.service_name} microservice...")
        
        # Subscribe to test topic
        await self.subscribe_to_topic("test_topic", self.handle_message)
        
        # Add custom health check
        self.health_check.add_health_check(self.custom_health_check)
        
        # Add custom route
        @self.app.get("/test")
        async def test_endpoint():
            self.metrics["requests_total"] += 1
            return {"message": f"Test endpoint for {self.service_name}"}
    
    def custom_health_check(self):
        """Custom health check function."""
        # Always return healthy for testing
        return True, "Custom health check passed"
    
    async def handle_message(self, message):
        """Handle a message from the test topic."""
        self.logger.info(f"Received message: {message}")
        self.received_messages.append(message)
        self.metrics["messages_processed"] += 1

async def test_service_registry():
    """Test the service registry."""
    logger.info("Testing service registry...")
    
    # Start service registry
    registry = ServiceRegistry(host="localhost", port=8500)
    await registry.start()
    
    # Create registry client
    client = ServiceRegistryClient(
        registry_host="localhost",
        registry_port=8500,
        service_name="test_client",
        service_host="localhost",
        service_port=8501
    )
    
    # Register service
    service_id = await client.register()
    assert service_id is not None, "Failed to register service"
    
    # Discover service
    services = await client.discover("test_client")
    assert len(services) == 1, "Failed to discover service"
    assert services[0]["id"] == service_id, "Service ID mismatch"
    
    # Deregister service
    success = await client.deregister()
    assert success, "Failed to deregister service"
    
    # Stop service registry
    await registry.stop()
    
    logger.info("Service registry test passed")

async def test_message_bus():
    """Test the message bus."""
    logger.info("Testing message bus...")
    
    # Create message bus
    bus = MessageBus(bootstrap_servers="localhost:9092", client_id="test_bus")
    await bus.start()
    
    # Create message handler
    received_messages = []
    
    async def handle_message(message):
        logger.info(f"Received message: {message}")
        received_messages.append(message)
    
    # Subscribe to test topic
    await bus.subscribe("test_topic", "test_group", handle_message)
    
    # Publish test message
    test_message = {"test": "message", "timestamp": time.time()}
    success = await bus.publish("test_topic", test_message)
    assert success, "Failed to publish message"
    
    # Wait for message to be processed
    await asyncio.sleep(2)
    
    # Check if message was received
    assert len(received_messages) == 1, "Message not received"
    assert received_messages[0]["test"] == "message", "Message content mismatch"
    
    # Stop message bus
    await bus.stop()
    
    logger.info("Message bus test passed")

async def test_microservices():
    """Test microservices integration."""
    logger.info("Testing microservices integration...")
    
    # Start service registry
    registry = ServiceRegistry(host="localhost", port=8500)
    await registry.start()
    
    # Start first microservice
    service1 = TestMicroservice(
        service_name="test_service1",
        port=8501,
        registry_port=8500
    )
    
    # Start second microservice with dependency on first
    service2 = TestMicroservice(
        service_name="test_service2",
        port=8502,
        registry_port=8500,
        dependencies=["test_service1"]
    )
    
    # Start services
    service1_task = asyncio.create_task(service1.start())
    await asyncio.sleep(2)  # Wait for service1 to start
    
    service2_task = asyncio.create_task(service2.start())
    await asyncio.sleep(2)  # Wait for service2 to start
    
    # Test service discovery
    services = await service2.discover_service("test_service1")
    assert len(services) == 1, "Failed to discover service1"
    
    # Test health check
    async with service2.registry_client.session.get(f"http://localhost:8501/health") as response:
        assert response.status == 200, "Health check failed"
        health_data = await response.json()
        assert health_data["status"] == HealthStatus.HEALTHY, "Service not healthy"
    
    # Test dependency health check
    await service2.health_check.check_dependency_health(service2.registry_client)
    health_status = service2.health_check.get_health_status()
    assert "test_service1" in health_status["dependencies"], "Dependency health check failed"
    assert health_status["dependencies"]["test_service1"]["status"] == HealthStatus.HEALTHY, "Dependency not healthy"
    
    # Test message passing
    test_message = {"from": "service2", "to": "service1", "timestamp": time.time()}
    success = await service2.publish_message("test_topic", test_message)
    assert success, "Failed to publish message"
    
    # Wait for message to be processed
    await asyncio.sleep(2)
    
    # Check if message was received
    assert len(service1.received_messages) == 1, "Message not received"
    assert service1.received_messages[0]["from"] == "service2", "Message content mismatch"
    
    # Stop services
    await service2.stop()
    await service1.stop()
    
    # Cancel tasks
    service1_task.cancel()
    service2_task.cancel()
    
    # Stop service registry
    await registry.stop()
    
    logger.info("Microservices integration test passed")

async def run_tests():
    """Run all integration tests."""
    try:
        logger.info("Starting system integration tests...")
        
        # Test service registry
        await test_service_registry()
        
        # Test message bus
        await test_message_bus()
        
        # Test microservices
        await test_microservices()
        
        logger.info("All system integration tests passed!")
        
    except Exception as e:
        logger.error(f"Integration test failed: {e}")
        raise

if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)
    
    # Run tests
    asyncio.run(run_tests())
