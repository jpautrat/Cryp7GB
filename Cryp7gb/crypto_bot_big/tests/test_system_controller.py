"""
Test script for system controller.

This script tests the system controller component.
"""

import asyncio
import json
import logging
import time
from typing import Dict

from src.core.system_controller import SystemController

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_system_controller():
    """Test the system controller."""
    logger.info("Testing system controller...")
    
    # Create system controller
    controller = SystemController()
    
    try:
        # Initialize controller
        await controller.initialize()
        logger.info("System controller initialized")
        
        # Start controller
        await controller.start()
        logger.info("System controller started")
        
        # Wait for services to start
        logger.info("Waiting for services to start...")
        await asyncio.sleep(10)
        
        # Get system status
        status = await controller.get_system_status()
        logger.info(f"System status: {json.dumps(status, indent=2)}")
        
        # Wait a bit
        logger.info("System running, press Ctrl+C to stop...")
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Error in system controller test: {e}")
    finally:
        # Stop controller
        await controller.stop()
        logger.info("System controller stopped")
    
    logger.info("System controller test completed")

async def test_service_registry():
    """Test the service registry."""
    logger.info("Testing service registry...")
    
    # Create system controller
    controller = SystemController()
    
    try:
        # Initialize controller
        await controller.initialize()
        logger.info("System controller initialized")
        
        # Start service registry
        await controller._start_service_registry()
        logger.info("Service registry started")
        
        # Wait for registry to start
        logger.info("Waiting for registry to start...")
        await asyncio.sleep(2)
        
        # Get services
        services = await controller.registry_client.get_all_services()
        logger.info(f"Services: {json.dumps(services, indent=2)}")
        
        # Register a test service
        await controller.registry_client.register()
        logger.info("Registered test service")
        
        # Get services again
        services = await controller.registry_client.get_all_services()
        logger.info(f"Services after registration: {json.dumps(services, indent=2)}")
        
        # Deregister test service
        await controller.registry_client.deregister()
        logger.info("Deregistered test service")
        
        # Get services again
        services = await controller.registry_client.get_all_services()
        logger.info(f"Services after deregistration: {json.dumps(services, indent=2)}")
        
    except Exception as e:
        logger.error(f"Error in service registry test: {e}")
    finally:
        # Stop registry
        await controller._stop_service_registry()
        logger.info("Service registry stopped")
    
    logger.info("Service registry test completed")

async def test_microservice_startup():
    """Test microservice startup."""
    logger.info("Testing microservice startup...")
    
    # Create system controller
    controller = SystemController()
    
    try:
        # Initialize controller
        await controller.initialize()
        logger.info("System controller initialized")
        
        # Start service registry
        await controller._start_service_registry()
        logger.info("Service registry started")
        
        # Wait for registry to start
        logger.info("Waiting for registry to start...")
        await asyncio.sleep(2)
        
        # Register controller with registry
        await controller.registry_client.register()
        logger.info("Registered controller with registry")
        
        # Start a single microservice
        service_name = "risk"
        await controller._start_microservice(service_name)
        logger.info(f"Started {service_name} microservice")
        
        # Wait for service to start
        logger.info(f"Waiting for {service_name} to start...")
        await asyncio.sleep(5)
        
        # Get services
        services = await controller.registry_client.get_all_services()
        logger.info(f"Services: {json.dumps(services, indent=2)}")
        
        # Stop the microservice
        await controller._stop_microservice(service_name)
        logger.info(f"Stopped {service_name} microservice")
        
        # Wait for service to stop
        logger.info(f"Waiting for {service_name} to stop...")
        await asyncio.sleep(2)
        
        # Get services again
        services = await controller.registry_client.get_all_services()
        logger.info(f"Services after stopping {service_name}: {json.dumps(services, indent=2)}")
        
    except Exception as e:
        logger.error(f"Error in microservice startup test: {e}")
    finally:
        # Deregister controller
        await controller.registry_client.deregister()
        
        # Stop registry
        await controller._stop_service_registry()
        logger.info("Service registry stopped")
    
    logger.info("Microservice startup test completed")

async def main():
    """Run all tests."""
    await test_service_registry()
    await test_microservice_startup()
    await test_system_controller()

if __name__ == "__main__":
    asyncio.run(main())
