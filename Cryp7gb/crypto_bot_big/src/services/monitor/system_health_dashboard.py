"""
System Health Dashboard for Institutional Crypto Trading System

This module implements a web-based dashboard for monitoring the health of all microservices
in the trading system. It provides real-time updates on service status, metrics, and alerts.
"""

import asyncio
import json
import logging
import os
import sys
import time
from typing import Dict, List, Optional, Set
from datetime import datetime

# Add the project root directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

import aiohttp
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from src.infrastructure.logging_config import configure_logging
from src.infrastructure.health_check import HealthStatus
from src.services.registry.service_registry import ServiceRegistryClient

# Configure logger
logger = configure_logging("system_health_dashboard", log_level="INFO")

class SystemHealthDashboard:
    """
    System health dashboard for monitoring all microservices.
    Provides a web interface for viewing service health and metrics.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8510,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        update_interval: int = 5
    ):
        """
        Initialize the system health dashboard.

        Args:
            host: Host to bind the dashboard to
            port: Port to bind the dashboard to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            update_interval: Interval in seconds for updating health data
        """
        self.host = host
        self.port = port
        self.registry_host = registry_host
        self.registry_port = registry_port
        self.update_interval = update_interval

        # Initialize FastAPI app
        self.app = FastAPI(title="System Health Dashboard")

        # Initialize registry client
        self.registry_client = ServiceRegistryClient(
            registry_host=registry_host,
            registry_port=registry_port,
            service_name="system_health_dashboard",
            service_host=host,
            service_port=port
        )

        # Health data
        self.services_health = {}
        self.system_metrics = {}
        self.alerts = []
        self.max_alerts = 100

        # WebSocket connections
        self.active_connections: Set[WebSocket] = set()

        # Update task
        self.update_task = None
        self.running = False

        # Set up routes
        self.setup_routes()

    def setup_routes(self):
        """Set up API routes for the dashboard."""
        # Serve static files
        self.app.mount("/static", StaticFiles(directory="static"), name="static")

        # Main dashboard page
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard():
            with open("static/dashboard.html", "r") as f:
                return f.read()

        # WebSocket endpoint for real-time updates
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            await websocket.accept()
            self.active_connections.add(websocket)

            try:
                # Send initial data
                await websocket.send_json({
                    "services": self.services_health,
                    "metrics": self.system_metrics,
                    "alerts": self.alerts
                })

                # Keep connection alive
                while True:
                    await websocket.receive_text()

            except WebSocketDisconnect:
                self.active_connections.remove(websocket)

        # Health data API endpoint
        @self.app.get("/api/health")
        async def health_data():
            return {
                "services": self.services_health,
                "metrics": self.system_metrics,
                "alerts": self.alerts,
                "timestamp": time.time()
            }

    async def start(self):
        """Start the system health dashboard."""
        logger.info("Starting system health dashboard...")
        self.running = True

        # Register with service registry
        await self.registry_client.register()

        # Start update task
        self.update_task = asyncio.create_task(self._update_loop())

        # Start web server
        config = {
            "app": self.app,
            "host": self.host,
            "port": self.port,
            "log_level": "info"
        }

        server = uvicorn.Server(uvicorn.Config(**config))
        await server.serve()

    async def stop(self):
        """Stop the system health dashboard."""
        logger.info("Stopping system health dashboard...")
        self.running = False

        # Cancel update task
        if self.update_task:
            self.update_task.cancel()
            try:
                await self.update_task
            except asyncio.CancelledError:
                pass

        # Deregister from service registry
        await self.registry_client.deregister()

        # Close WebSocket connections
        for connection in self.active_connections:
            await connection.close()

        self.active_connections.clear()

    async def _update_loop(self):
        """Periodically update health data and send to clients."""
        try:
            while self.running:
                # Update health data
                await self._update_health_data()

                # Send updates to clients
                await self._broadcast_updates()

                # Sleep for update interval
                await asyncio.sleep(self.update_interval)

        except asyncio.CancelledError:
            logger.info("Update loop cancelled")

        except Exception as e:
            logger.error(f"Error in update loop: {e}")

    async def _update_health_data(self):
        """Update health data for all services."""
        try:
            # Get all services from registry
            all_services = await self.registry_client.get_all_services()

            # Group services by name
            service_groups = {}
            for service in all_services:
                name = service["name"]
                if name not in service_groups:
                    service_groups[name] = []
                service_groups[name].append(service)

            # Update services health
            for name, instances in service_groups.items():
                service_health = {
                    "name": name,
                    "instances": [],
                    "total": len(instances),
                    "healthy": 0,
                    "status": HealthStatus.UNKNOWN
                }

                # Check health of each instance
                for instance in instances:
                    instance_health = await self._check_instance_health(instance)
                    service_health["instances"].append(instance_health)

                    if instance_health["status"] == HealthStatus.HEALTHY:
                        service_health["healthy"] += 1

                # Determine overall service status
                if service_health["healthy"] == service_health["total"]:
                    service_health["status"] = HealthStatus.HEALTHY
                elif service_health["healthy"] > 0:
                    service_health["status"] = HealthStatus.DEGRADED
                else:
                    service_health["status"] = HealthStatus.UNHEALTHY

                # Check for status changes
                if name in self.services_health:
                    old_status = self.services_health[name]["status"]
                    new_status = service_health["status"]

                    if old_status != new_status:
                        self._add_alert(
                            level="warning" if new_status != HealthStatus.HEALTHY else "info",
                            message=f"Service {name} changed from {old_status} to {new_status}",
                            source=name
                        )

                # Update service health
                self.services_health[name] = service_health

            # Remove services that no longer exist
            for name in list(self.services_health.keys()):
                if name not in service_groups:
                    self._add_alert(
                        level="warning",
                        message=f"Service {name} is no longer registered",
                        source=name
                    )
                    del self.services_health[name]

            # Update system metrics
            self.system_metrics = await self._collect_system_metrics()

        except Exception as e:
            logger.error(f"Error updating health data: {e}")
            self._add_alert(
                level="error",
                message=f"Error updating health data: {str(e)}",
                source="system_health_dashboard"
            )

    async def _check_instance_health(self, instance):
        """
        Check the health of a service instance.

        Args:
            instance: Service instance data

        Returns:
            Dict: Instance health data
        """
        instance_health = {
            "id": instance["id"],
            "host": instance["host"],
            "port": instance["port"],
            "status": HealthStatus.UNKNOWN,
            "details": "Unknown",
            "metrics": {},
            "last_check": time.time()
        }

        try:
            # Get health check URL
            health_url = instance.get("health_check_url")
            if not health_url:
                health_url = f"http://{instance['host']}:{instance['port']}/health"

            # Check health
            async with aiohttp.ClientSession() as session:
                async with session.get(health_url, timeout=5) as response:
                    if response.status == 200:
                        health_data = await response.json()
                        instance_health["status"] = health_data.get("status", HealthStatus.HEALTHY)
                        instance_health["details"] = health_data.get("status_details", "Healthy")

                        # Get detailed metrics
                        try:
                            metrics_url = f"http://{instance['host']}:{instance['port']}/metrics"
                            async with session.get(metrics_url, timeout=5) as metrics_response:
                                if metrics_response.status == 200:
                                    instance_health["metrics"] = await metrics_response.json()
                        except Exception:
                            pass
                    else:
                        instance_health["status"] = HealthStatus.UNHEALTHY
                        instance_health["details"] = f"Health check failed: {response.status}"

        except Exception as e:
            instance_health["status"] = HealthStatus.UNHEALTHY
            instance_health["details"] = f"Error checking health: {str(e)}"

        return instance_health

    async def _collect_system_metrics(self):
        """
        Collect system-wide metrics.

        Returns:
            Dict: System metrics
        """
        metrics = {
            "total_services": len(self.services_health),
            "healthy_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.HEALTHY),
            "degraded_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.DEGRADED),
            "unhealthy_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.UNHEALTHY),
            "total_instances": sum(s["total"] for s in self.services_health.values()),
            "healthy_instances": sum(s["healthy"] for s in self.services_health.values()),
            "timestamp": time.time()
        }

        # Calculate system health percentage
        if metrics["total_instances"] > 0:
            metrics["health_percentage"] = (metrics["healthy_instances"] / metrics["total_instances"]) * 100
        else:
            metrics["health_percentage"] = 0

        return metrics

    def _add_alert(self, level: str, message: str, source: str):
        """
        Add an alert to the alerts list.

        Args:
            level: Alert level (info, warning, error)
            message: Alert message
            source: Alert source
        """
        alert = {
            "level": level,
            "message": message,
            "source": source,
            "timestamp": time.time(),
            "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        self.alerts.insert(0, alert)

        # Limit alerts list size
        if len(self.alerts) > self.max_alerts:
            self.alerts = self.alerts[:self.max_alerts]

        logger.log(
            logging.ERROR if level == "error" else
            logging.WARNING if level == "warning" else
            logging.INFO,
            f"[{source}] {message}"
        )

    async def _broadcast_updates(self):
        """Broadcast updates to all connected clients."""
        if not self.active_connections:
            return

        # Prepare update data
        update_data = {
            "services": self.services_health,
            "metrics": self.system_metrics,
            "alerts": self.alerts[:10],  # Send only the 10 most recent alerts
            "timestamp": time.time()
        }

        # Send to all clients
        for connection in list(self.active_connections):
            try:
                await connection.send_json(update_data)
            except Exception:
                # Remove failed connections
                self.active_connections.discard(connection)

async def main():
    """Run the system health dashboard."""
    dashboard = SystemHealthDashboard()
    await dashboard.start()

if __name__ == "__main__":
    asyncio.run(main())
