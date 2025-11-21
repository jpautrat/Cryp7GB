#!/usr/bin/env python
"""
Simple System Controller for Institutional Crypto Trading System

This script monitors and manages the trading system services.
It can detect crashed services and restart them automatically.
"""

import asyncio
import logging
import os
import signal
import subprocess
import sys
import time
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/simple_system_controller.log')
    ]
)
logger = logging.getLogger(__name__)

class SimpleSystemController:
    """
    Simple system controller for monitoring and managing trading system services.
    """
    
    def __init__(self):
        """Initialize the system controller."""
        self.running = False
        self.services = {
            "service_registry": {
                "command": "python -m src.services.registry.service_registry",
                "process": None,
                "pid": None,
                "log_file": "logs/service_registry.log",
                "required": True,
                "dependencies": []
            },
            "simple_message_bus": {
                "command": "python -m src.infrastructure.simple_message_bus",
                "process": None,
                "pid": None,
                "log_file": "logs/simple_message_bus.log",
                "required": True,
                "dependencies": ["service_registry"]
            },
            "market_data": {
                "command": "python -m src.services.market_data.market_data_service",
                "process": None,
                "pid": None,
                "log_file": "logs/market_data_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus"]
            },
            "model": {
                "command": "python -m src.services.model.model_service",
                "process": None,
                "pid": None,
                "log_file": "logs/model_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus"]
            },
            "risk": {
                "command": "python -m src.services.risk.risk_service",
                "process": None,
                "pid": None,
                "log_file": "logs/risk_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus"]
            },
            "portfolio": {
                "command": "python -m src.services.portfolio.portfolio_service",
                "process": None,
                "pid": None,
                "log_file": "logs/portfolio_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus", "risk"]
            },
            "strategy": {
                "command": "python -m src.services.strategy.strategy_service",
                "process": None,
                "pid": None,
                "log_file": "logs/strategy_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus", "market_data", "model"]
            },
            "execution": {
                "command": "python -m src.services.execution.execution_service --live true --require_approval false",
                "process": None,
                "pid": None,
                "log_file": "logs/execution_service.log",
                "required": True,
                "dependencies": ["service_registry", "simple_message_bus", "portfolio", "risk"]
            },
            "api_gateway": {
                "command": "python -m src.services.api_gateway.api_gateway_service",
                "process": None,
                "pid": None,
                "log_file": "logs/api_gateway.log",
                "required": False,
                "dependencies": ["service_registry"]
            },
            "web": {
                "command": "python -m src.services.web.web_service",
                "process": None,
                "pid": None,
                "log_file": "logs/web_service.log",
                "required": False,
                "dependencies": ["service_registry", "api_gateway"]
            },
            "monitor": {
                "command": "python -m src.services.monitor.monitor_service",
                "process": None,
                "pid": None,
                "log_file": "logs/monitor_service.log",
                "required": False,
                "dependencies": ["service_registry"]
            }
        }
        
        # Create logs directory if it doesn't exist
        os.makedirs("logs", exist_ok=True)
        
        # Set up signal handlers
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)
    
    def _handle_signal(self, sig, frame):
        """Handle signals for graceful shutdown."""
        logger.info(f"Received signal {sig}, shutting down...")
        asyncio.create_task(self.stop())
    
    async def start(self):
        """Start the system controller."""
        logger.info("Starting system controller...")
        self.running = True
        
        # Start services in dependency order
        await self._start_services_in_order()
        
        logger.info("System controller started")
    
    async def stop(self):
        """Stop the system controller and all services."""
        if not self.running:
            return
        
        logger.info("Stopping system controller...")
        self.running = False
        
        # Stop services in reverse dependency order
        service_names = list(self.services.keys())
        service_names.reverse()
        
        for service_name in service_names:
            await self._stop_service(service_name)
        
        logger.info("System controller stopped")
    
    async def _start_services_in_order(self):
        """Start services in dependency order."""
        # Determine service start order based on dependencies
        start_order = self._get_service_start_order()
        
        # Start services in order
        for service_name in start_order:
            await self._start_service(service_name)
            # Wait a bit between service starts
            await asyncio.sleep(3)
    
    def _get_service_start_order(self) -> List[str]:
        """
        Determine service start order based on dependencies.
        
        Returns:
            List[str]: Service names in start order
        """
        # Simple topological sort
        visited = set()
        start_order = []
        
        def visit(service_name):
            if service_name in visited:
                return
            
            visited.add(service_name)
            
            # Visit dependencies first
            for dep in self.services[service_name]["dependencies"]:
                visit(dep)
            
            start_order.append(service_name)
        
        # Visit all services
        for service_name in self.services:
            visit(service_name)
        
        return start_order
    
    async def _start_service(self, service_name: str) -> bool:
        """
        Start a service.
        
        Args:
            service_name: Name of the service to start
            
        Returns:
            bool: Success status
        """
        if service_name not in self.services:
            logger.error(f"Unknown service: {service_name}")
            return False
        
        service = self.services[service_name]
        
        # Check if service is already running
        if service["process"] is not None and service["process"].poll() is None:
            logger.info(f"{service_name} service is already running")
            return True
        
        # Start service
        try:
            logger.info(f"Starting {service_name} service...")
            
            # Open log file
            log_file = open(service["log_file"], "a")
            
            # Start process
            process = subprocess.Popen(
                service["command"],
                shell=True,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            # Update service info
            service["process"] = process
            service["pid"] = process.pid
            
            logger.info(f"{service_name} service started with PID {process.pid}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting {service_name} service: {e}")
            return False
    
    async def _stop_service(self, service_name: str) -> bool:
        """
        Stop a service.
        
        Args:
            service_name: Name of the service to stop
            
        Returns:
            bool: Success status
        """
        if service_name not in self.services:
            logger.error(f"Unknown service: {service_name}")
            return False
        
        service = self.services[service_name]
        
        # Check if service is running
        if service["process"] is None or service["process"].poll() is not None:
            logger.info(f"{service_name} service is not running")
            return True
        
        # Stop service
        try:
            logger.info(f"Stopping {service_name} service...")
            
            # Send SIGTERM
            service["process"].terminate()
            
            # Wait for process to terminate
            for _ in range(10):
                if service["process"].poll() is not None:
                    break
                await asyncio.sleep(0.5)
            
            # Force kill if still running
            if service["process"].poll() is None:
                logger.warning(f"{service_name} service did not terminate, killing...")
                service["process"].kill()
            
            # Update service info
            service["process"] = None
            service["pid"] = None
            
            logger.info(f"{service_name} service stopped")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping {service_name} service: {e}")
            return False
    
    async def check_status(self) -> Dict:
        """
        Check the status of all services.
        
        Returns:
            Dict: System status
        """
        status = {
            "running": self.running,
            "services": {}
        }
        
        # Check each service
        for service_name, service in self.services.items():
            # Check if process is running
            is_running = False
            if service["process"] is not None:
                is_running = service["process"].poll() is None
            
            # Update service status
            status["services"][service_name] = {
                "running": is_running,
                "pid": service["pid"] if is_running else None,
                "required": service["required"]
            }
        
        return status
    
    async def restart_service(self, service_name: str) -> bool:
        """
        Restart a service.
        
        Args:
            service_name: Name of the service to restart
            
        Returns:
            bool: Success status
        """
        # Stop service
        await self._stop_service(service_name)
        
        # Wait a bit
        await asyncio.sleep(2)
        
        # Start service
        return await self._start_service(service_name)


async def main():
    """Run the system controller."""
    controller = SimpleSystemController()
    
    try:
        # Start controller
        await controller.start()
        
        # Keep the controller running
        while controller.running:
            # Check status every 10 seconds
            status = await controller.check_status()
            logger.info(f"System status: {status['running']}")
            
            # Check for crashed services and restart them
            for service_name, service_status in status["services"].items():
                if not service_status["running"] and controller.running and service_status["required"]:
                    logger.warning(f"{service_name} service crashed, restarting...")
                    await controller._start_service(service_name)
            
            await asyncio.sleep(10)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Error in system controller: {e}")
    finally:
        # Stop controller
        await controller.stop()


if __name__ == "__main__":
    asyncio.run(main())
