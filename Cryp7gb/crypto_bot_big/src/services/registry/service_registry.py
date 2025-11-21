"""
Service Registry for Institutional Crypto Trading System

This module implements a service registry for service discovery and health checking.
It allows services to register themselves and discover other services.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set
import uuid
import aiohttp
from aiohttp import web
import socket

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServiceRegistry:
    """
    Service registry for service discovery and health checking.
    Provides service registration, discovery, and health checking.
    """

    def __init__(
        self,
        host: str = '0.0.0.0',
        port: int = 8500,
        health_check_interval: int = 10,
        service_ttl: int = 30
    ):
        """
        Initialize the service registry.

        Args:
            host: Host to bind the registry server to
            port: Port to bind the registry server to
            health_check_interval: Interval in seconds for health checks
            service_ttl: Time-to-live in seconds for service registrations
        """
        self.host = host
        self.port = port
        self.health_check_interval = health_check_interval
        self.service_ttl = service_ttl

        # Service registry data
        self.services = {}
        self.service_health = {}
        self.service_metadata = {}
        self.service_last_seen = {}

        # Web server
        self.app = web.Application()
        self.setup_routes()

        # Health check task
        self.health_check_task = None
        self.running = False

    def setup_routes(self):
        """Set up API routes for the registry server."""
        self.app.router.add_post('/register', self.register_service)
        self.app.router.add_get('/services', self.get_services)
        self.app.router.add_get('/services/{service_name}', self.get_service)
        self.app.router.add_post('/heartbeat', self.service_heartbeat)
        self.app.router.add_delete('/services/{service_id}', self.deregister_service)

    async def start(self):
        """Start the service registry server."""
        logger.info(f"Starting service registry on {self.host}:{self.port}")
        self.running = True

        # Start health check task
        self.health_check_task = asyncio.create_task(self._health_check_loop())

        # Start web server
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.port)
        await site.start()

        logger.info("Service registry started")

    async def stop(self):
        """Stop the service registry server."""
        logger.info("Stopping service registry")
        self.running = False

        # Cancel health check task
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass

        logger.info("Service registry stopped")

    async def register_service(self, request):
        """
        Register a service with the registry.

        Expected request body:
        {
            "name": "service_name",
            "host": "service_host",
            "port": service_port,
            "health_check_url": "http://service_host:port/health",
            "metadata": {
                "version": "1.0.0",
                "capabilities": ["feature1", "feature2"]
            }
        }
        """
        try:
            data = await request.json()

            # Validate required fields
            required_fields = ['name', 'host', 'port']
            for field in required_fields:
                if field not in data:
                    return web.json_response(
                        {'error': f"Missing required field: {field}"},
                        status=400
                    )

            # Generate service ID
            service_id = str(uuid.uuid4())

            # Register service
            service_info = {
                'id': service_id,
                'name': data['name'],
                'host': data['host'],
                'port': data['port'],
                'health_check_url': data.get('health_check_url', f"http://{data['host']}:{data['port']}/health"),
                'registered_at': time.time()
            }

            # Store service information
            if data['name'] not in self.services:
                self.services[data['name']] = []

            self.services[data['name']].append(service_info)
            self.service_health[service_id] = True
            self.service_metadata[service_id] = data.get('metadata', {})
            self.service_last_seen[service_id] = time.time()

            logger.info(f"Registered service: {data['name']} ({service_id})")

            return web.json_response({
                'service_id': service_id,
                'message': 'Service registered successfully'
            })

        except Exception as e:
            logger.error(f"Error registering service: {e}")
            return web.json_response({'error': str(e)}, status=500)

    async def get_services(self, request):
        """Get all registered services."""
        try:
            # Flatten services for response
            services_list = []
            for service_name, service_instances in self.services.items():
                for service in service_instances:
                    service_id = service['id']
                    services_list.append({
                        **service,
                        'healthy': self.service_health.get(service_id, False),
                        'metadata': self.service_metadata.get(service_id, {})
                    })

            return web.json_response({'services': services_list})

        except Exception as e:
            logger.error(f"Error getting services: {e}")
            return web.json_response({'error': str(e)}, status=500)

    async def get_service(self, request):
        """Get instances of a specific service by name."""
        try:
            service_name = request.match_info['service_name']

            if service_name not in self.services:
                return web.json_response(
                    {'error': f"Service not found: {service_name}"},
                    status=404
                )

            # Get service instances
            service_instances = []
            for service in self.services[service_name]:
                service_id = service['id']
                service_instances.append({
                    **service,
                    'healthy': self.service_health.get(service_id, False),
                    'metadata': self.service_metadata.get(service_id, {})
                })

            return web.json_response({'services': service_instances})

        except Exception as e:
            logger.error(f"Error getting service: {e}")
            return web.json_response({'error': str(e)}, status=500)

    async def service_heartbeat(self, request):
        """
        Process a service heartbeat to update its last seen time.

        Expected request body:
        {
            "service_id": "service_id"
        }
        """
        try:
            data = await request.json()

            if 'service_id' not in data:
                return web.json_response(
                    {'error': "Missing required field: service_id"},
                    status=400
                )

            service_id = data['service_id']

            # Check if service exists
            service_exists = False
            for service_instances in self.services.values():
                for service in service_instances:
                    if service['id'] == service_id:
                        service_exists = True
                        break
                if service_exists:
                    break

            if not service_exists:
                return web.json_response(
                    {'error': f"Service not found: {service_id}"},
                    status=404
                )

            # Update last seen time
            self.service_last_seen[service_id] = time.time()

            return web.json_response({'message': 'Heartbeat received'})

        except Exception as e:
            logger.error(f"Error processing heartbeat: {e}")
            return web.json_response({'error': str(e)}, status=500)

    async def deregister_service(self, request):
        """Deregister a service by its ID."""
        try:
            service_id = request.match_info['service_id']

            # Find and remove service
            service_found = False
            for service_name, service_instances in list(self.services.items()):
                for i, service in enumerate(service_instances):
                    if service['id'] == service_id:
                        self.services[service_name].pop(i)
                        service_found = True
                        break

                # Remove service name if no instances left
                if service_found and not self.services[service_name]:
                    del self.services[service_name]

                if service_found:
                    break

            if not service_found:
                return web.json_response(
                    {'error': f"Service not found: {service_id}"},
                    status=404
                )

            # Clean up service data
            if service_id in self.service_health:
                del self.service_health[service_id]
            if service_id in self.service_metadata:
                del self.service_metadata[service_id]
            if service_id in self.service_last_seen:
                del self.service_last_seen[service_id]

            logger.info(f"Deregistered service: {service_id}")

            return web.json_response({'message': 'Service deregistered successfully'})

        except Exception as e:
            logger.error(f"Error deregistering service: {e}")
            return web.json_response({'error': str(e)}, status=500)

    async def _health_check_loop(self):
        """Periodically check the health of registered services."""
        try:
            while self.running:
                await self._check_service_health()
                await self._clean_stale_services()
                await asyncio.sleep(self.health_check_interval)
        except asyncio.CancelledError:
            logger.info("Health check loop cancelled")
        except Exception as e:
            logger.error(f"Error in health check loop: {e}")

    async def _check_service_health(self):
        """Check the health of all registered services."""
        async with aiohttp.ClientSession() as session:
            for service_instances in self.services.values():
                for service in service_instances:
                    service_id = service['id']
                    health_check_url = service['health_check_url']

                    try:
                        async with session.get(health_check_url, timeout=5) as response:
                            healthy = response.status == 200
                            self.service_health[service_id] = healthy

                            if healthy:
                                self.service_last_seen[service_id] = time.time()

                    except Exception as e:
                        logger.warning(f"Health check failed for service {service_id}: {e}")
                        self.service_health[service_id] = False

    async def _clean_stale_services(self):
        """Remove services that haven't been seen for too long."""
        current_time = time.time()
        stale_services = []

        # Find stale services
        for service_id, last_seen in self.service_last_seen.items():
            if current_time - last_seen > self.service_ttl:
                stale_services.append(service_id)

        # Remove stale services
        for service_id in stale_services:
            for service_name, service_instances in list(self.services.items()):
                for i, service in enumerate(service_instances):
                    if service['id'] == service_id:
                        self.services[service_name].pop(i)
                        logger.info(f"Removed stale service: {service_name} ({service_id})")
                        break

                # Remove service name if no instances left
                if not self.services[service_name]:
                    del self.services[service_name]

            # Clean up service data
            if service_id in self.service_health:
                del self.service_health[service_id]
            if service_id in self.service_metadata:
                del self.service_metadata[service_id]
            if service_id in self.service_last_seen:
                del self.service_last_seen[service_id]


class ServiceRegistryClient:
    """
    Client for interacting with the service registry.
    Provides methods for registering, discovering, and deregistering services.
    """

    def __init__(
        self,
        registry_host: str = 'localhost',
        registry_port: int = 8500,
        service_name: str = None,
        service_host: str = None,
        service_port: int = None,
        health_check_url: str = None,
        metadata: Dict = None,
        heartbeat_interval: int = 10
    ):
        """
        Initialize the service registry client.

        Args:
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            service_name: Name of this service
            service_host: Host of this service
            service_port: Port of this service
            health_check_url: URL for health checks
            metadata: Additional metadata for this service
            heartbeat_interval: Interval in seconds for sending heartbeats
        """
        self.registry_url = f"http://{registry_host}:{registry_port}"
        self.service_name = service_name
        self.service_host = service_host or socket.gethostname()
        self.service_port = service_port
        self.health_check_url = health_check_url
        self.metadata = metadata or {}
        self.heartbeat_interval = heartbeat_interval

        self.service_id = None
        self.heartbeat_task = None
        self.running = False

    async def register(self):
        """Register this service with the registry."""
        if not self.service_name or not self.service_port:
            raise ValueError("Service name and port are required for registration")

        try:
            async with aiohttp.ClientSession() as session:
                data = {
                    'name': self.service_name,
                    'host': self.service_host,
                    'port': self.service_port,
                    'metadata': self.metadata
                }

                if self.health_check_url:
                    data['health_check_url'] = self.health_check_url

                async with session.post(f"{self.registry_url}/register", json=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        self.service_id = result['service_id']
                        logger.info(f"Registered service {self.service_name} with ID {self.service_id}")

                        # Start heartbeat task
                        self.running = True
                        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())

                        return self.service_id
                    else:
                        error = await response.text()
                        logger.error(f"Failed to register service: {error}")
                        return None

        except Exception as e:
            logger.error(f"Error registering service: {e}")
            return None

    async def discover(self, service_name: str) -> List[Dict]:
        """
        Discover instances of a service by name.

        Args:
            service_name: Name of the service to discover

        Returns:
            List of service instances
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.registry_url}/services/{service_name}") as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get('services', [])
                    else:
                        error = await response.text()
                        logger.error(f"Failed to discover service {service_name}: {error}")
                        return []

        except Exception as e:
            logger.error(f"Error discovering service {service_name}: {e}")
            return []

    async def get_all_services(self) -> List[Dict]:
        """
        Get all registered services.

        Returns:
            List of all service instances
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.registry_url}/services") as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get('services', [])
                    else:
                        error = await response.text()
                        logger.error(f"Failed to get all services: {error}")
                        return []

        except Exception as e:
            logger.error(f"Error getting all services: {e}")
            return []

    async def deregister(self):
        """Deregister this service from the registry."""
        if not self.service_id:
            logger.warning("Service not registered, cannot deregister")
            return False

        try:
            # Stop heartbeat task
            self.running = False
            if self.heartbeat_task:
                self.heartbeat_task.cancel()
                try:
                    await self.heartbeat_task
                except asyncio.CancelledError:
                    pass

            async with aiohttp.ClientSession() as session:
                async with session.delete(f"{self.registry_url}/services/{self.service_id}") as response:
                    if response.status == 200:
                        logger.info(f"Deregistered service {self.service_name} with ID {self.service_id}")
                        self.service_id = None
                        return True
                    else:
                        error = await response.text()
                        logger.error(f"Failed to deregister service: {error}")
                        return False

        except Exception as e:
            logger.error(f"Error deregistering service: {e}")
            return False

    async def _heartbeat_loop(self):
        """Periodically send heartbeats to the registry."""
        try:
            while self.running and self.service_id:
                await self._send_heartbeat()
                await asyncio.sleep(self.heartbeat_interval)
        except asyncio.CancelledError:
            logger.info("Heartbeat loop cancelled")
        except Exception as e:
            logger.error(f"Error in heartbeat loop: {e}")

    async def _send_heartbeat(self):
        """Send a heartbeat to the registry."""
        try:
            async with aiohttp.ClientSession() as session:
                data = {'service_id': self.service_id}
                async with session.post(f"{self.registry_url}/heartbeat", json=data) as response:
                    if response.status != 200:
                        error = await response.text()
                        logger.warning(f"Failed to send heartbeat: {error}")

        except Exception as e:
            logger.warning(f"Error sending heartbeat: {e}")


# Example usage
async def run_registry_server():
    registry = ServiceRegistry()
    await registry.start()

    try:
        # Keep the server running
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        await registry.stop()

if __name__ == "__main__":
    # Fix for Windows event loop
    import platform
    if platform.system() == 'Windows':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    asyncio.run(run_registry_server())
