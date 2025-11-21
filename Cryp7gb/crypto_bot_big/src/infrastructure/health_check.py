"""
Health Check System for Institutional Crypto Trading System

This module provides a standardized health check system for all microservices
in the trading system. It includes functionality for:
1. Reporting service health
2. Checking dependencies
3. Monitoring resource usage
4. Tracking performance metrics
"""

import os
import time
import asyncio
import logging
import platform
import socket
import psutil
from typing import Dict, List, Optional, Callable, Any, Tuple, Set
from datetime import datetime

import aiohttp
import numpy as np

# Try to import GPU monitoring libraries
try:
    import torch
    HAS_TORCH = torch.cuda.is_available()
except ImportError:
    HAS_TORCH = False

from src.infrastructure.logging_config import get_logger

# Configure logger
logger = get_logger(__name__, "health_check")

class HealthStatus:
    """Health status constants"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    STARTING = "starting"
    STOPPING = "stopping"
    UNKNOWN = "unknown"

class HealthCheck:
    """
    Health check system for microservices.
    Provides functionality for monitoring service health and dependencies.
    """

    def __init__(
        self,
        service_name: str,
        instance_id: str,
        version: str = "1.0.0",
        dependencies: Optional[List[str]] = None,
        check_interval: int = 60,
        metrics_history_size: int = 100
    ):
        """
        Initialize the health check system.

        Args:
            service_name: Name of the service
            instance_id: Unique instance ID
            version: Service version
            dependencies: List of dependent service names
            check_interval: Interval in seconds for health checks
            metrics_history_size: Number of metrics data points to keep
        """
        self.service_name = service_name
        self.instance_id = instance_id
        self.version = version
        self.dependencies = dependencies or []
        self.check_interval = check_interval
        self.metrics_history_size = metrics_history_size

        # Health state
        self.status = HealthStatus.STARTING
        self.status_details = "Service is starting"
        self.start_time = time.time()
        self.last_check_time = 0

        # Custom health checks
        self.health_checks = []

        # Dependency health
        self.dependency_health = {}

        # Performance metrics
        self.metrics = {
            "cpu_usage": [],
            "memory_usage": [],
            "disk_usage": [],
            "network_io": [],
            "response_time": [],
            "error_rate": [],
            "request_rate": []
        }

        # GPU metrics if available
        if HAS_TORCH:
            self.metrics.update({
                "gpu_usage": [],
                "gpu_memory": [],
                "gpu_temperature": []
            })

        # Error tracking
        self.errors = []
        self.max_errors = 100

        # Health check task
        self.health_check_task = None
        self.running = False

    async def start(self):
        """Start the health check system."""
        logger.info(f"Starting health check system for {self.service_name}")
        self.running = True

        # Start health check task
        self.health_check_task = asyncio.create_task(self._health_check_loop())

        # Update status
        self.status = HealthStatus.HEALTHY
        self.status_details = "Service is running"

    async def stop(self):
        """Stop the health check system."""
        logger.info(f"Stopping health check system for {self.service_name}")
        self.running = False

        # Update status
        self.status = HealthStatus.STOPPING
        self.status_details = "Service is stopping"

        # Cancel health check task
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass

    def add_health_check(self, check_func: Callable[[], Tuple[bool, str]]):
        """
        Add a custom health check function.

        Args:
            check_func: Function that returns (is_healthy, details)
        """
        self.health_checks.append(check_func)

    def record_error(self, error: str):
        """
        Record an error.

        Args:
            error: Error message
        """
        self.errors.append({
            "timestamp": time.time(),
            "message": error
        })

        # Limit error history size
        if len(self.errors) > self.max_errors:
            self.errors = self.errors[-self.max_errors:]

    def record_metric(self, name: str, value: float):
        """
        Record a metric value.

        Args:
            name: Metric name
            value: Metric value
        """
        if name in self.metrics:
            self.metrics[name].append(value)

            # Limit metrics history size
            if len(self.metrics[name]) > self.metrics_history_size:
                self.metrics[name] = self.metrics[name][-self.metrics_history_size:]

    async def check_dependency_health(self, registry_client):
        """
        Check the health of dependencies.

        Args:
            registry_client: Service registry client
        """
        for dependency in self.dependencies:
            try:
                # Discover service instances
                instances = await registry_client.discover(dependency)

                if not instances:
                    self.dependency_health[dependency] = {
                        "status": HealthStatus.UNKNOWN,
                        "details": "No instances found"
                    }
                    continue

                # Check health of each instance
                healthy_instances = 0

                for instance in instances:
                    health_url = instance.get("health_check_url")
                    if not health_url:
                        continue

                    try:
                        async with aiohttp.ClientSession() as session:
                            async with session.get(health_url, timeout=5) as response:
                                if response.status == 200:
                                    healthy_instances += 1
                    except Exception:
                        pass

                # Update dependency health
                if healthy_instances == 0:
                    status = HealthStatus.UNHEALTHY
                    details = f"No healthy instances (0/{len(instances)})"
                elif healthy_instances < len(instances):
                    status = HealthStatus.DEGRADED
                    details = f"Some instances unhealthy ({healthy_instances}/{len(instances)})"
                else:
                    status = HealthStatus.HEALTHY
                    details = f"All instances healthy ({healthy_instances}/{len(instances)})"

                self.dependency_health[dependency] = {
                    "status": status,
                    "details": details,
                    "healthy_instances": healthy_instances,
                    "total_instances": len(instances)
                }

            except Exception as e:
                self.dependency_health[dependency] = {
                    "status": HealthStatus.UNKNOWN,
                    "details": f"Error checking health: {str(e)}"
                }

    async def _health_check_loop(self):
        """Periodically check health and collect metrics."""
        try:
            while self.running:
                await self._collect_metrics()
                await self._run_health_checks()
                self.last_check_time = time.time()
                await asyncio.sleep(self.check_interval)
        except asyncio.CancelledError:
            logger.info(f"Health check loop cancelled for {self.service_name}")
        except Exception as e:
            logger.error(f"Error in health check loop for {self.service_name}: {e}")

    async def _collect_metrics(self):
        """Collect system metrics."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_metric("cpu_usage", cpu_percent)

            # Memory usage
            memory = psutil.virtual_memory()
            self.record_metric("memory_usage", memory.percent)

            # Disk usage
            disk = psutil.disk_usage('/')
            self.record_metric("disk_usage", disk.percent)

            # Network IO
            net_io = psutil.net_io_counters()
            self.record_metric("network_io", net_io.bytes_sent + net_io.bytes_recv)

            # GPU metrics if available
            if HAS_TORCH and torch.cuda.is_available():
                try:
                    # GPU memory usage
                    for i in range(torch.cuda.device_count()):
                        memory_allocated = torch.cuda.memory_allocated(i)
                        memory_reserved = torch.cuda.memory_reserved(i)
                        memory_total = torch.cuda.get_device_properties(i).total_memory

                        memory_percent = (memory_allocated / memory_total) * 100
                        self.record_metric("gpu_memory", memory_percent)

                        # Note: GPU utilization and temperature require additional libraries
                        # like pynvml which might not be available in all environments
                except Exception as e:
                    logger.warning(f"Error collecting GPU metrics: {e}")

        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")

    async def _run_health_checks(self):
        """Run custom health checks."""
        all_healthy = True
        issues = []

        # Run custom health checks
        for check_func in self.health_checks:
            try:
                is_healthy, details = check_func()
                if not is_healthy:
                    all_healthy = False
                    issues.append(details)
            except Exception as e:
                all_healthy = False
                issues.append(f"Health check error: {str(e)}")

        # Update status based on health checks
        if all_healthy:
            self.status = HealthStatus.HEALTHY
            self.status_details = "All systems operational"
        else:
            self.status = HealthStatus.DEGRADED
            self.status_details = "; ".join(issues)

    def get_health_status(self) -> Dict:
        """
        Get the current health status.

        Returns:
            Dict: Health status information
        """
        uptime = time.time() - self.start_time

        # Calculate average metrics
        avg_metrics = {}
        for name, values in self.metrics.items():
            if values:
                avg_metrics[name] = sum(values) / len(values)
            else:
                avg_metrics[name] = 0

        # Get system info
        system_info = {
            "hostname": socket.gethostname(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "total_memory": psutil.virtual_memory().total
        }

        # Add GPU info if available
        if HAS_TORCH and torch.cuda.is_available():
            system_info.update({
                "gpu_count": torch.cuda.device_count(),
                "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.device_count() > 0 else "N/A",
                "cuda_version": torch.version.cuda
            })

        return {
            "service": self.service_name,
            "instance_id": self.instance_id,
            "version": self.version,
            "status": self.status,
            "status_details": self.status_details,
            "uptime_seconds": uptime,
            "last_check_time": self.last_check_time,
            "dependencies": self.dependency_health,
            "metrics": avg_metrics,
            "recent_errors": self.errors[-5:] if self.errors else [],
            "system_info": system_info
        }

def create_health_check_routes(app, health_check):
    """
    Create health check routes for a FastAPI application.

    Args:
        app: FastAPI application
        health_check: HealthCheck instance
    """
    @app.get("/health")
    async def health():
        """Health check endpoint."""
        status = health_check.get_health_status()

        # Return appropriate HTTP status code based on health status
        if status["status"] == HealthStatus.HEALTHY:
            return status
        elif status["status"] == HealthStatus.DEGRADED:
            return status
        else:
            from fastapi import HTTPException
            raise HTTPException(status_code=503, detail=status)

    @app.get("/health/details")
    async def health_details():
        """Detailed health check endpoint."""
        return health_check.get_health_status()

    @app.get("/metrics")
    async def metrics():
        """Metrics endpoint."""
        status = health_check.get_health_status()
        return status["metrics"]
