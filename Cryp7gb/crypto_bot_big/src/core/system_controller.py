"""System Controller for Institutional Crypto Trading System

This module implements the main controller for the trading system.
It orchestrates the startup, shutdown, and coordination of all microservices.
"""

import asyncio
import json
import logging
import os
import signal
import subprocess
import sys
import time
from typing import Dict, List, Optional, Set, Tuple, Union
from datetime import datetime, timedelta

import aiohttp
import yaml
import torch
import numpy as np

from src.infrastructure.config import get_config
from src.services.registry.service_registry import ServiceRegistryClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemController:
    """
    Controller for the trading system.
    Handles startup, shutdown, and coordination of microservices.
    """

    def __init__(
        self,
        config_path: Optional[str] = None,
        registry_host: str = "localhost",
        registry_port: int = 8500
    ):
        """
        Initialize the system controller.

        Args:
            config_path: Path to configuration file
            registry_host: Host of the service registry
            registry_port: Port of the service registry
        """
        self.config_path = config_path
        self.registry_host = registry_host
        self.registry_port = registry_port

        # Load configuration
        self.config = get_config()
        if self.config_path:
            self.config.config_path = self.config_path
            self.config.load_config()

        # Set up device
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # System state
        self.running = False
        self.services = {}
        self.processes = {}
        self.registry_client = None

        # Legacy state (for backward compatibility)
        self.is_running = False
        self.active_models = {}
        self.market_states = {}
        self.trading_signals = {}

        # Set up signal handlers
        self._setup_signal_handlers()

    def _setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown."""
        def handle_signal(sig, frame):
            logger.info(f"Received signal {sig}, shutting down...")
            asyncio.create_task(self.stop())

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)

    async def initialize(self):
        """Initialize the trading system for institutional-grade operation."""
        try:
            logger.info("=" * 80)
            logger.info("INITIALIZING INSTITUTIONAL-GRADE TRADING SYSTEM")
            logger.info("=" * 80)

            # Check if we're in simulation or test mode
            config = get_config()
            simulation_mode = config.get("system.simulation_mode", False)
            test_mode = config.get("system.test_mode", False)
            use_real_data = config.get("system.use_real_data", True)
            use_real_models = config.get("system.use_real_models", True)
            validate_models = config.get("system.validate_models", True)
            live_trading_only = config.get("system.live_trading_only", True)

            # Enforce institutional-grade requirements
            # Override any config settings to ensure we're always in institutional-grade mode
            config.set("system.simulation_mode", False)
            config.set("system.test_mode", False)
            config.set("system.use_real_data", True)
            config.set("system.use_real_models", True)
            config.set("system.validate_models", True)
            config.set("system.live_trading_only", True)

            # Log the institutional-grade configuration
            logger.info("INSTITUTIONAL-GRADE CONFIGURATION:")
            logger.info(f"  - Simulation Mode: DISABLED")
            logger.info(f"  - Test Mode: DISABLED")
            logger.info(f"  - Use Real Data: ENFORCED")
            logger.info(f"  - Use Real Models: ENFORCED")
            logger.info(f"  - Validate Models: ENFORCED")
            logger.info(f"  - Live Trading Only: ENFORCED")

            # Ensure we're in live trading mode only with real data and models
            if simulation_mode or test_mode or not use_real_data or not use_real_models or not validate_models or not live_trading_only:
                error_msg = "CRITICAL ERROR: Non-institutional-grade settings detected. This system requires:"
                error_msg += "\n  - No simulation mode"
                error_msg += "\n  - No test mode"
                error_msg += "\n  - Real market data only"
                error_msg += "\n  - Real trained models only"
                error_msg += "\n  - Model validation enabled"
                error_msg += "\n  - Live trading mode only"
                logger.error(error_msg)
                raise ValueError(error_msg)

            # Initialize registry client with required service port
            self.registry_client = ServiceRegistryClient(
                registry_host=self.registry_host,
                registry_port=self.registry_port,
                service_name="system_controller",
                service_port=8501  # Assign a specific port for the system controller
            )

            # Validate hardware resources
            await self._validate_hardware_resources()

            logger.info("=" * 80)
            logger.info("INSTITUTIONAL-GRADE TRADING SYSTEM INITIALIZED SUCCESSFULLY")
            logger.info("The system is configured for live trading with real data and models")
            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"Error initializing system: {e}")
            raise

    async def _validate_hardware_resources(self):
        """Validate that the system has sufficient hardware resources."""
        logger.info("Validating hardware resources...")

        # Check CPU resources
        import psutil
        cpu_count = psutil.cpu_count(logical=True)
        cpu_physical = psutil.cpu_count(logical=False)
        memory_gb = psutil.virtual_memory().total / (1024 ** 3)

        logger.info(f"CPU Cores: {cpu_physical} physical, {cpu_count} logical")
        logger.info(f"Memory: {memory_gb:.2f} GB")

        # Check GPU resources
        if torch.cuda.is_available():
            gpu_count = torch.cuda.device_count()
            gpu_name = torch.cuda.get_device_name(0) if gpu_count > 0 else "None"
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3) if gpu_count > 0 else 0

            logger.info(f"GPU: {gpu_name}")
            logger.info(f"GPU Count: {gpu_count}")
            logger.info(f"GPU Memory: {gpu_memory:.2f} GB")

            # Set GPU memory limit
            if gpu_memory > 0:
                memory_limit = min(gpu_memory * 0.9, self.config.get("system.gpu_memory_limit", 6) / 1024)
                logger.info(f"Setting GPU memory limit to {memory_limit:.2f} GB")

                # Try to limit GPU memory growth
                try:
                    import tensorflow as tf
                    gpus = tf.config.experimental.list_physical_devices('GPU')
                    if gpus:
                        for gpu in gpus:
                            tf.config.experimental.set_memory_growth(gpu, True)
                        logger.info("TensorFlow GPU memory growth enabled")
                except Exception as e:
                    logger.warning(f"Could not configure TensorFlow GPU memory growth: {e}")
        else:
            logger.warning("No GPU available - using CPU for model inference")

        # Check disk space
        disk_usage = psutil.disk_usage('/')
        disk_total_gb = disk_usage.total / (1024 ** 3)
        disk_free_gb = disk_usage.free / (1024 ** 3)
        disk_percent = disk_usage.percent

        logger.info(f"Disk Total: {disk_total_gb:.2f} GB")
        logger.info(f"Disk Free: {disk_free_gb:.2f} GB ({100 - disk_percent:.1f}% free)")

        # Validate minimum requirements
        if cpu_count < 4:
            logger.warning("Low CPU core count detected - system performance may be degraded")

        if memory_gb < 8:
            logger.warning("Low system memory detected - system performance may be degraded")

        if disk_free_gb < 10:
            logger.warning("Low disk space detected - system operation may be impacted")

        if disk_percent > 90:
            logger.warning("Disk usage is very high - system operation may be impacted")

    async def start(self):
        """Start the trading system."""
        logger.info("Starting trading system...")
        self.running = True
        self.is_running = True  # For backward compatibility

        try:
            # Start service registry
            await self._start_service_registry()

            # Register with service registry
            await self.registry_client.register()

            # Start microservices
            await self._start_microservices()

            logger.info("Trading system started successfully")

        except Exception as e:
            logger.error(f"Error starting system: {e}")
            self.running = False
            self.is_running = False
            raise

    async def _start_service_registry(self):
        """Start the service registry."""
        logger.info("Starting service registry...")

        # Check if registry is already running
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://{self.registry_host}:{self.registry_port}/services") as response:
                    if response.status == 200:
                        logger.info("Service registry already running")
                        return
        except Exception:
            pass

        # Start registry process
        try:
            # Create command
            cmd = [
                sys.executable,
                "-m",
                "services.registry.service_registry"
            ]

            # Start process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Store process
            self.processes["registry"] = process

            # Wait for registry to start
            for _ in range(10):
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(f"http://{self.registry_host}:{self.registry_port}/services") as response:
                            if response.status == 200:
                                logger.info("Service registry started successfully")
                                return
                except Exception:
                    pass

                await asyncio.sleep(1)

            logger.warning("Service registry did not start in time")

        except Exception as e:
            logger.error(f"Error starting service registry: {e}")
            raise

    async def _start_microservices(self):
        """Start all microservices."""
        logger.info("Starting microservices...")

        # Load microservices configuration
        microservices_config = self._load_microservices_config()

        # Start microservices in dependency order
        for service_name in microservices_config.get("startup_order", []):
            await self._start_microservice(service_name)

        logger.info("All microservices started successfully")

    def _load_microservices_config(self) -> Dict:
        """
        Load microservices configuration.

        Returns:
            Dict: Microservices configuration
        """
        # Check if configuration file exists
        config_path = "architecture/microservices.yaml"
        if not os.path.exists(config_path):
            logger.warning(f"Microservices configuration file not found: {config_path}")

            # Return default configuration
            return {
                "startup_order": [
                    "market_data",
                    "model",
                    "feature",
                    "strategy",
                    "risk",
                    "portfolio",
                    "execution",
                    "api_gateway",
                    "web",
                    "monitor"
                ]
            }

        # Load configuration
        try:
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)

            return config

        except Exception as e:
            logger.error(f"Error loading microservices configuration: {e}")

            # Return default configuration
            return {
                "startup_order": [
                    "market_data",
                    "model",
                    "feature",
                    "strategy",
                    "risk",
                    "portfolio",
                    "execution",
                    "api_gateway",
                    "web",
                    "monitor"
                ]
            }

    async def _start_microservice(self, service_name: str):
        """
        Start a microservice.

        Args:
            service_name: Name of the microservice to start
        """
        logger.info(f"Starting microservice: {service_name}")

        # Check if service is already running
        try:
            services = await self.registry_client.discover(service_name)
            if services:
                logger.info(f"Microservice already running: {service_name}")
                return
        except Exception:
            pass

        # Start microservice process
        try:
            # Create command
            cmd = [
                sys.executable,
                "-m",
                f"services.{service_name}.{service_name}_service"
            ]

            # Start process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Store process
            self.processes[service_name] = process

            # Wait for service to register
            for _ in range(10):
                try:
                    services = await self.registry_client.discover(service_name)
                    if services:
                        logger.info(f"Microservice started successfully: {service_name}")
                        return
                except Exception:
                    pass

                await asyncio.sleep(1)

            logger.warning(f"Microservice did not start in time: {service_name}")

        except Exception as e:
            logger.error(f"Error starting microservice {service_name}: {e}")

    async def get_system_status(self) -> Dict:
        """
        Get the status of the trading system.

        Returns:
            Dict: System status
        """
        status = {
            "running": self.running,
            "services": {},
            "gpu_device": str(self.device),
            "last_update": datetime.now().isoformat()
        }

        # Get all services
        try:
            if self.registry_client:
                services = await self.registry_client.get_all_services()

                # Group services by name
                service_groups = {}
                for service in services:
                    name = service["name"]
                    if name not in service_groups:
                        service_groups[name] = []
                    service_groups[name].append(service)

                # Add service status
                for name, instances in service_groups.items():
                    status["services"][name] = {
                        "instances": len(instances),
                        "healthy": sum(1 for s in instances if s.get("healthy", False)),
                        "details": instances
                    }
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            status["error"] = str(e)

        return status

    async def stop(self):
        """Stop the trading system."""
        if not self.running:
            return

        logger.info("Stopping trading system...")
        self.running = False
        self.is_running = False  # For backward compatibility

        try:
            # Stop microservices in reverse order
            microservices_config = self._load_microservices_config()
            startup_order = microservices_config.get("startup_order", [])

            for service_name in reversed(startup_order):
                await self._stop_microservice(service_name)

            # Stop service registry
            await self._stop_service_registry()

            # Deregister from service registry
            if self.registry_client:
                await self.registry_client.deregister()

            logger.info("Trading system stopped successfully")

        except Exception as e:
            logger.error(f"Error stopping system: {e}")
            raise

    async def _stop_microservice(self, service_name: str):
        """
        Stop a microservice.

        Args:
            service_name: Name of the microservice to stop
        """
        logger.info(f"Stopping microservice: {service_name}")

        # Get service instances
        try:
            services = await self.registry_client.discover(service_name)

            # Send shutdown signal to each instance
            for service in services:
                try:
                    async with aiohttp.ClientSession() as session:
                        # Try to send a graceful shutdown request
                        shutdown_url = f"http://{service['host']}:{service['port']}/shutdown"
                        try:
                            async with session.post(shutdown_url) as response:
                                if response.status == 200:
                                    logger.info(f"Sent shutdown signal to {service_name} instance {service['id']}")
                                    continue
                        except Exception:
                            pass

                        # If that fails, try to check if the service is still running
                        health_url = f"http://{service['host']}:{service['port']}/health"
                        try:
                            async with session.get(health_url) as response:
                                if response.status != 200:
                                    logger.info(f"{service_name} instance {service['id']} is not responding")
                                    continue
                        except Exception:
                            logger.info(f"{service_name} instance {service['id']} is not responding")
                            continue
                except Exception as e:
                    logger.error(f"Error stopping {service_name} instance {service['id']}: {e}")
        except Exception as e:
            logger.error(f"Error discovering {service_name} instances: {e}")

        # Kill process if it exists
        if service_name in self.processes:
            process = self.processes[service_name]

            try:
                # Check if process is still running
                if process.poll() is None:
                    # Send SIGTERM
                    process.terminate()

                    # Wait for process to terminate
                    for _ in range(5):
                        if process.poll() is not None:
                            break
                        await asyncio.sleep(1)

                    # If process is still running, send SIGKILL
                    if process.poll() is None:
                        process.kill()

                # Remove process
                del self.processes[service_name]

                logger.info(f"Stopped microservice process: {service_name}")

            except Exception as e:
                logger.error(f"Error stopping microservice process {service_name}: {e}")

    async def _stop_service_registry(self):
        """Stop the service registry."""
        logger.info("Stopping service registry...")

        # Kill process if it exists
        if "registry" in self.processes:
            process = self.processes["registry"]

            try:
                # Check if process is still running
                if process.poll() is None:
                    # Send SIGTERM
                    process.terminate()

                    # Wait for process to terminate
                    for _ in range(5):
                        if process.poll() is not None:
                            break
                        await asyncio.sleep(1)

                    # If process is still running, send SIGKILL
                    if process.poll() is None:
                        process.kill()

                # Remove process
                del self.processes["registry"]

                logger.info("Stopped service registry process")

            except Exception as e:
                logger.error(f"Error stopping service registry process: {e}")

    async def handle_error(self, error: Exception):
        """Handle system errors."""
        try:
            logger.error(f"System error: {error}")

            # Implement error recovery logic
            if isinstance(error, RuntimeError):
                # Hardware-related errors
                if "CUDA" in str(error):
                    logger.info("Attempting GPU recovery...")
                    torch.cuda.empty_cache()
                    await self.initialize()
            elif isinstance(error, ConnectionError):
                # Network-related errors
                logger.info("Attempting network recovery...")
                await asyncio.sleep(5)
                await self.initialize()
            else:
                # Unknown errors
                logger.error("Unknown error occurred. Stopping system...")
                await self.stop()

        except Exception as e:
            logger.error(f"Error in error handler: {e}")
            await self.stop()


async def main():
    """Run the system controller."""
    controller = SystemController()
    await controller.initialize()
    await controller.start()

    try:
        # Keep the controller running
        while controller.running:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        await controller.stop()

if __name__ == "__main__":
    asyncio.run(main())