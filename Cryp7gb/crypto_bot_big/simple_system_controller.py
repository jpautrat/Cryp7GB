#!/usr/bin/env python
"""
Simple System Controller for Institutional Crypto Trading System

This is a simplified version of the system controller that doesn't rely on the infrastructure module.
It provides basic functionality to start and monitor the trading system services.
"""

import asyncio
import logging
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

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
    Simple system controller for managing trading system services.
    """
    
    def __init__(self):
        """Initialize the system controller."""
        self.running = False
        self.processes = {}
        self.service_order = [
            "registry",
            "message_bus",
            "market_data",
            "feature",
            "model",
            "risk",
            "portfolio",
            "strategy",
            "execution",
            "api_gateway",
            "web",
            "monitor"
        ]
        
        # Set up signal handlers
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown."""
        def handle_signal(sig, frame):
            logger.info(f"Received signal {sig}, shutting down...")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)
    
    async def start(self):
        """Start the trading system."""
        logger.info("Starting trading system...")
        self.running = True
        
        try:
            # Create necessary directories
            os.makedirs("logs", exist_ok=True)
            
            # Start services in order
            for service_name in self.service_order:
                await self._start_service(service_name)
                await asyncio.sleep(3)  # Wait for service to initialize
            
            logger.info("Trading system started successfully")
            
        except Exception as e:
            logger.error(f"Error starting system: {e}")
            self.running = False
            raise
    
    async def stop(self):
        """Stop the trading system."""
        if not self.running:
            return
        
        logger.info("Stopping trading system...")
        self.running = False
        
        try:
            # Stop services in reverse order
            for service_name in reversed(self.service_order):
                await self._stop_service(service_name)
            
            logger.info("Trading system stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping system: {e}")
            raise
    
    async def _start_service(self, service_name):
        """Start a service."""
        logger.info(f"Starting {service_name} service...")
        
        try:
            # Determine service module path
            if service_name == "registry":
                module_path = "src.services.registry.service_registry"
            elif service_name == "message_bus":
                module_path = "src.infrastructure.message_bus"
            else:
                module_path = f"src.services.{service_name}.{service_name}_service"
            
            # Start the service
            cmd = [sys.executable, "-m", module_path]
            log_file = open(f"logs/{service_name}_service.log", "w")
            
            process = subprocess.Popen(
                cmd,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            self.processes[service_name] = {
                "process": process,
                "log_file": log_file,
                "start_time": time.time()
            }
            
            logger.info(f"{service_name} service started with PID {process.pid}")
            
        except Exception as e:
            logger.error(f"Error starting {service_name} service: {e}")
            raise
    
    async def _stop_service(self, service_name):
        """Stop a service."""
        if service_name not in self.processes:
            return
        
        logger.info(f"Stopping {service_name} service...")
        
        try:
            process_info = self.processes[service_name]
            process = process_info["process"]
            
            # Terminate the process
            process.terminate()
            
            # Wait for process to terminate
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate
                process.kill()
            
            # Close log file
            process_info["log_file"].close()
            
            logger.info(f"{service_name} service stopped")
            
        except Exception as e:
            logger.error(f"Error stopping {service_name} service: {e}")
        
        # Remove from processes dict
        del self.processes[service_name]
    
    async def check_status(self):
        """Check the status of all services."""
        status = {
            "running": self.running,
            "services": {}
        }
        
        for service_name in self.service_order:
            if service_name in self.processes:
                process_info = self.processes[service_name]
                process = process_info["process"]
                
                # Check if process is still running
                is_running = process.poll() is None
                
                status["services"][service_name] = {
                    "running": is_running,
                    "pid": process.pid,
                    "uptime": time.time() - process_info["start_time"] if is_running else 0
                }
            else:
                status["services"][service_name] = {
                    "running": False,
                    "pid": None,
                    "uptime": 0
                }
        
        return status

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
                if not service_status["running"] and controller.running:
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
