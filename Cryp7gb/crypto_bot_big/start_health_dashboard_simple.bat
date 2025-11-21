@echo off
echo.
echo Starting Simple System Health Dashboard for Institutional Crypto Trading System
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "static" mkdir static

REM Install required packages
echo Installing required packages...
pip install aiohttp fastapi uvicorn websockets python-dotenv

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Create the dashboard HTML file if it doesn't exist
if not exist "static\dashboard.html" (
  echo Creating dashboard HTML file...
  echo ^<!DOCTYPE html^> > static\dashboard.html
  echo ^<html^> >> static\dashboard.html
  echo ^<head^> >> static\dashboard.html
  echo   ^<title^>System Health Dashboard^</title^> >> static\dashboard.html
  echo   ^<meta charset="UTF-8"^> >> static\dashboard.html
  echo   ^<meta name="viewport" content="width=device-width, initial-scale=1.0"^> >> static\dashboard.html
  echo   ^<style^> >> static\dashboard.html
  echo     body { font-family: Arial, sans-serif; margin: 0; padding: 20px; } >> static\dashboard.html
  echo     .dashboard { display: flex; flex-wrap: wrap; } >> static\dashboard.html
  echo     .card { background: #fff; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin: 10px; padding: 15px; width: 300px; } >> static\dashboard.html
  echo     .healthy { color: green; } >> static\dashboard.html
  echo     .degraded { color: orange; } >> static\dashboard.html
  echo     .unhealthy { color: red; } >> static\dashboard.html
  echo     .alerts { margin-top: 20px; } >> static\dashboard.html
  echo     .alert { padding: 10px; margin-bottom: 10px; border-radius: 5px; } >> static\dashboard.html
  echo     .alert-info { background-color: #d1ecf1; } >> static\dashboard.html
  echo     .alert-warning { background-color: #fff3cd; } >> static\dashboard.html
  echo     .alert-error { background-color: #f8d7da; } >> static\dashboard.html
  echo   ^</style^> >> static\dashboard.html
  echo ^</head^> >> static\dashboard.html
  echo ^<body^> >> static\dashboard.html
  echo   ^<h1^>System Health Dashboard^</h1^> >> static\dashboard.html
  echo   ^<div class="dashboard" id="services-container"^>^</div^> >> static\dashboard.html
  echo   ^<h2^>System Metrics^</h2^> >> static\dashboard.html
  echo   ^<div class="dashboard" id="metrics-container"^>^</div^> >> static\dashboard.html
  echo   ^<h2^>Recent Alerts^</h2^> >> static\dashboard.html
  echo   ^<div class="alerts" id="alerts-container"^>^</div^> >> static\dashboard.html
  echo   ^<script^> >> static\dashboard.html
  echo     // Connect to WebSocket >> static\dashboard.html
  echo     const socket = new WebSocket(`ws://${window.location.hostname}:${window.location.port}/ws`); >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Handle WebSocket messages >> static\dashboard.html
  echo     socket.onmessage = function(event) { >> static\dashboard.html
  echo       const data = JSON.parse(event.data); >> static\dashboard.html
  echo       updateServices(data.services); >> static\dashboard.html
  echo       updateMetrics(data.metrics); >> static\dashboard.html
  echo       updateAlerts(data.alerts); >> static\dashboard.html
  echo     }; >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Update services >> static\dashboard.html
  echo     function updateServices(services) { >> static\dashboard.html
  echo       const container = document.getElementById('services-container'); >> static\dashboard.html
  echo       container.innerHTML = ''; >> static\dashboard.html
  echo       >> static\dashboard.html
  echo       for (const [name, service] of Object.entries(services)) { >> static\dashboard.html
  echo         const card = document.createElement('div'); >> static\dashboard.html
  echo         card.className = 'card'; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         const statusClass = >> static\dashboard.html
  echo           service.status === 'healthy' ? 'healthy' : >> static\dashboard.html
  echo           service.status === 'degraded' ? 'degraded' : 'unhealthy'; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         card.innerHTML = ` >> static\dashboard.html
  echo           <h3>${name}</h3> >> static\dashboard.html
  echo           <p>Status: <span class="${statusClass}">${service.status}</span></p> >> static\dashboard.html
  echo           <p>Instances: ${service.healthy}/${service.total}</p> >> static\dashboard.html
  echo         `; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         container.appendChild(card); >> static\dashboard.html
  echo       } >> static\dashboard.html
  echo     } >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Update metrics >> static\dashboard.html
  echo     function updateMetrics(metrics) { >> static\dashboard.html
  echo       const container = document.getElementById('metrics-container'); >> static\dashboard.html
  echo       container.innerHTML = ''; >> static\dashboard.html
  echo       >> static\dashboard.html
  echo       for (const [name, value] of Object.entries(metrics)) { >> static\dashboard.html
  echo         if (name === 'timestamp') continue; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         const card = document.createElement('div'); >> static\dashboard.html
  echo         card.className = 'card'; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         card.innerHTML = ` >> static\dashboard.html
  echo           <h3>${formatMetricName(name)}</h3> >> static\dashboard.html
  echo           <p>${formatMetricValue(name, value)}</p> >> static\dashboard.html
  echo         `; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         container.appendChild(card); >> static\dashboard.html
  echo       } >> static\dashboard.html
  echo     } >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Update alerts >> static\dashboard.html
  echo     function updateAlerts(alerts) { >> static\dashboard.html
  echo       const container = document.getElementById('alerts-container'); >> static\dashboard.html
  echo       container.innerHTML = ''; >> static\dashboard.html
  echo       >> static\dashboard.html
  echo       for (const alert of alerts) { >> static\dashboard.html
  echo         const alertDiv = document.createElement('div'); >> static\dashboard.html
  echo         alertDiv.className = `alert alert-${alert.level}`; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         alertDiv.innerHTML = ` >> static\dashboard.html
  echo           <strong>${alert.datetime}</strong> - ${alert.source}: ${alert.message} >> static\dashboard.html
  echo         `; >> static\dashboard.html
  echo         >> static\dashboard.html
  echo         container.appendChild(alertDiv); >> static\dashboard.html
  echo       } >> static\dashboard.html
  echo     } >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Format metric name >> static\dashboard.html
  echo     function formatMetricName(name) { >> static\dashboard.html
  echo       return name.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' '); >> static\dashboard.html
  echo     } >> static\dashboard.html
  echo     >> static\dashboard.html
  echo     // Format metric value >> static\dashboard.html
  echo     function formatMetricValue(name, value) { >> static\dashboard.html
  echo       if (name.includes('percentage')) { >> static\dashboard.html
  echo         return `${value.toFixed(2)}%%`; >> static\dashboard.html
  echo       } else { >> static\dashboard.html
  echo         return value; >> static\dashboard.html
  echo       } >> static\dashboard.html
  echo     } >> static\dashboard.html
  echo   ^</script^> >> static\dashboard.html
  echo ^</body^> >> static\dashboard.html
  echo ^</html^> >> static\dashboard.html
)

REM Create a simple health dashboard script
echo Creating simple health dashboard script...
echo import asyncio > simple_health_dashboard.py
echo import aiohttp >> simple_health_dashboard.py
echo import json >> simple_health_dashboard.py
echo import time >> simple_health_dashboard.py
echo import logging >> simple_health_dashboard.py
echo from datetime import datetime >> simple_health_dashboard.py
echo from fastapi import FastAPI, WebSocket, WebSocketDisconnect >> simple_health_dashboard.py
echo from fastapi.responses import HTMLResponse >> simple_health_dashboard.py
echo from fastapi.staticfiles import StaticFiles >> simple_health_dashboard.py
echo import uvicorn >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo # Configure logging >> simple_health_dashboard.py
echo logging.basicConfig(level=logging.INFO, format='%%(asctime)s - %%(levelname)s - %%(message)s') >> simple_health_dashboard.py
echo logger = logging.getLogger("health_dashboard") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo # Health status constants >> simple_health_dashboard.py
echo class HealthStatus: >> simple_health_dashboard.py
echo     HEALTHY = "healthy" >> simple_health_dashboard.py
echo     DEGRADED = "degraded" >> simple_health_dashboard.py
echo     UNHEALTHY = "unhealthy" >> simple_health_dashboard.py
echo     UNKNOWN = "unknown" >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo class SystemHealthDashboard: >> simple_health_dashboard.py
echo     def __init__(self, host="0.0.0.0", port=8510, registry_host="localhost", registry_port=8500): >> simple_health_dashboard.py
echo         self.host = host >> simple_health_dashboard.py
echo         self.port = port >> simple_health_dashboard.py
echo         self.registry_host = registry_host >> simple_health_dashboard.py
echo         self.registry_port = registry_port >> simple_health_dashboard.py
echo         self.registry_url = f"http://{registry_host}:{registry_port}" >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Initialize FastAPI app >> simple_health_dashboard.py
echo         self.app = FastAPI(title="System Health Dashboard") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Health data >> simple_health_dashboard.py
echo         self.services_health = {} >> simple_health_dashboard.py
echo         self.system_metrics = {} >> simple_health_dashboard.py
echo         self.alerts = [] >> simple_health_dashboard.py
echo         self.max_alerts = 100 >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # WebSocket connections >> simple_health_dashboard.py
echo         self.active_connections = set() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Update task >> simple_health_dashboard.py
echo         self.update_task = None >> simple_health_dashboard.py
echo         self.running = False >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Set up routes >> simple_health_dashboard.py
echo         self.setup_routes() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     def setup_routes(self): >> simple_health_dashboard.py
echo         # Serve static files >> simple_health_dashboard.py
echo         self.app.mount("/static", StaticFiles(directory="static"), name="static") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Main dashboard page >> simple_health_dashboard.py
echo         @self.app.get("/", response_class=HTMLResponse) >> simple_health_dashboard.py
echo         async def dashboard(): >> simple_health_dashboard.py
echo             with open("static/dashboard.html", "r") as f: >> simple_health_dashboard.py
echo                 return f.read() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # WebSocket endpoint for real-time updates >> simple_health_dashboard.py
echo         @self.app.websocket("/ws") >> simple_health_dashboard.py
echo         async def websocket_endpoint(websocket: WebSocket): >> simple_health_dashboard.py
echo             await websocket.accept() >> simple_health_dashboard.py
echo             self.active_connections.add(websocket) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             try: >> simple_health_dashboard.py
echo                 # Send initial data >> simple_health_dashboard.py
echo                 await websocket.send_json({ >> simple_health_dashboard.py
echo                     "services": self.services_health, >> simple_health_dashboard.py
echo                     "metrics": self.system_metrics, >> simple_health_dashboard.py
echo                     "alerts": self.alerts >> simple_health_dashboard.py
echo                 }) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Keep connection alive >> simple_health_dashboard.py
echo                 while True: >> simple_health_dashboard.py
echo                     await websocket.receive_text() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             except WebSocketDisconnect: >> simple_health_dashboard.py
echo                 self.active_connections.remove(websocket) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Health data API endpoint >> simple_health_dashboard.py
echo         @self.app.get("/api/health") >> simple_health_dashboard.py
echo         async def health_data(): >> simple_health_dashboard.py
echo             return { >> simple_health_dashboard.py
echo                 "services": self.services_health, >> simple_health_dashboard.py
echo                 "metrics": self.system_metrics, >> simple_health_dashboard.py
echo                 "alerts": self.alerts, >> simple_health_dashboard.py
echo                 "timestamp": time.time() >> simple_health_dashboard.py
echo             } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     async def start(self): >> simple_health_dashboard.py
echo         logger.info("Starting system health dashboard...") >> simple_health_dashboard.py
echo         self.running = True >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Start update task >> simple_health_dashboard.py
echo         self.update_task = asyncio.create_task(self._update_loop()) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Start web server >> simple_health_dashboard.py
echo         config = { >> simple_health_dashboard.py
echo             "app": self.app, >> simple_health_dashboard.py
echo             "host": self.host, >> simple_health_dashboard.py
echo             "port": self.port, >> simple_health_dashboard.py
echo             "log_level": "info" >> simple_health_dashboard.py
echo         } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         server = uvicorn.Server(uvicorn.Config(**config)) >> simple_health_dashboard.py
echo         await server.serve() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     async def _update_loop(self): >> simple_health_dashboard.py
echo         try: >> simple_health_dashboard.py
echo             while self.running: >> simple_health_dashboard.py
echo                 # Update health data >> simple_health_dashboard.py
echo                 await self._update_health_data() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Send updates to clients >> simple_health_dashboard.py
echo                 await self._broadcast_updates() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Sleep for update interval >> simple_health_dashboard.py
echo                 await asyncio.sleep(5) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         except asyncio.CancelledError: >> simple_health_dashboard.py
echo             logger.info("Update loop cancelled") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         except Exception as e: >> simple_health_dashboard.py
echo             logger.error(f"Error in update loop: {e}") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     async def _update_health_data(self): >> simple_health_dashboard.py
echo         try: >> simple_health_dashboard.py
echo             # Get all services from registry >> simple_health_dashboard.py
echo             async with aiohttp.ClientSession() as session: >> simple_health_dashboard.py
echo                 async with session.get(f"{self.registry_url}/services") as response: >> simple_health_dashboard.py
echo                     if response.status != 200: >> simple_health_dashboard.py
echo                         self._add_alert( >> simple_health_dashboard.py
echo                             level="error", >> simple_health_dashboard.py
echo                             message=f"Failed to get services from registry: {response.status}", >> simple_health_dashboard.py
echo                             source="health_dashboard" >> simple_health_dashboard.py
echo                         ) >> simple_health_dashboard.py
echo                         return >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                     all_services = await response.json() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             # Group services by name >> simple_health_dashboard.py
echo             service_groups = {} >> simple_health_dashboard.py
echo             for service in all_services: >> simple_health_dashboard.py
echo                 name = service["name"] >> simple_health_dashboard.py
echo                 if name not in service_groups: >> simple_health_dashboard.py
echo                     service_groups[name] = [] >> simple_health_dashboard.py
echo                 service_groups[name].append(service) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             # Update services health >> simple_health_dashboard.py
echo             for name, instances in service_groups.items(): >> simple_health_dashboard.py
echo                 service_health = { >> simple_health_dashboard.py
echo                     "name": name, >> simple_health_dashboard.py
echo                     "instances": [], >> simple_health_dashboard.py
echo                     "total": len(instances), >> simple_health_dashboard.py
echo                     "healthy": 0, >> simple_health_dashboard.py
echo                     "status": HealthStatus.UNKNOWN >> simple_health_dashboard.py
echo                 } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Check health of each instance >> simple_health_dashboard.py
echo                 for instance in instances: >> simple_health_dashboard.py
echo                     instance_health = await self._check_instance_health(instance) >> simple_health_dashboard.py
echo                     service_health["instances"].append(instance_health) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                     if instance_health["status"] == HealthStatus.HEALTHY: >> simple_health_dashboard.py
echo                         service_health["healthy"] += 1 >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Determine overall service status >> simple_health_dashboard.py
echo                 if service_health["healthy"] == service_health["total"]: >> simple_health_dashboard.py
echo                     service_health["status"] = HealthStatus.HEALTHY >> simple_health_dashboard.py
echo                 elif service_health["healthy"] > 0: >> simple_health_dashboard.py
echo                     service_health["status"] = HealthStatus.DEGRADED >> simple_health_dashboard.py
echo                 else: >> simple_health_dashboard.py
echo                     service_health["status"] = HealthStatus.UNHEALTHY >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Check for status changes >> simple_health_dashboard.py
echo                 if name in self.services_health: >> simple_health_dashboard.py
echo                     old_status = self.services_health[name]["status"] >> simple_health_dashboard.py
echo                     new_status = service_health["status"] >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                     if old_status != new_status: >> simple_health_dashboard.py
echo                         self._add_alert( >> simple_health_dashboard.py
echo                             level="warning" if new_status != HealthStatus.HEALTHY else "info", >> simple_health_dashboard.py
echo                             message=f"Service {name} changed from {old_status} to {new_status}", >> simple_health_dashboard.py
echo                             source=name >> simple_health_dashboard.py
echo                         ) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo                 # Update service health >> simple_health_dashboard.py
echo                 self.services_health[name] = service_health >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             # Update system metrics >> simple_health_dashboard.py
echo             self.system_metrics = { >> simple_health_dashboard.py
echo                 "total_services": len(self.services_health), >> simple_health_dashboard.py
echo                 "healthy_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.HEALTHY), >> simple_health_dashboard.py
echo                 "degraded_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.DEGRADED), >> simple_health_dashboard.py
echo                 "unhealthy_services": sum(1 for s in self.services_health.values() if s["status"] == HealthStatus.UNHEALTHY), >> simple_health_dashboard.py
echo                 "total_instances": sum(s["total"] for s in self.services_health.values()), >> simple_health_dashboard.py
echo                 "healthy_instances": sum(s["healthy"] for s in self.services_health.values()), >> simple_health_dashboard.py
echo                 "timestamp": time.time() >> simple_health_dashboard.py
echo             } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             # Calculate system health percentage >> simple_health_dashboard.py
echo             if self.system_metrics["total_instances"] > 0: >> simple_health_dashboard.py
echo                 self.system_metrics["health_percentage"] = (self.system_metrics["healthy_instances"] / self.system_metrics["total_instances"]) * 100 >> simple_health_dashboard.py
echo             else: >> simple_health_dashboard.py
echo                 self.system_metrics["health_percentage"] = 0 >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         except Exception as e: >> simple_health_dashboard.py
echo             logger.error(f"Error updating health data: {e}") >> simple_health_dashboard.py
echo             self._add_alert( >> simple_health_dashboard.py
echo                 level="error", >> simple_health_dashboard.py
echo                 message=f"Error updating health data: {str(e)}", >> simple_health_dashboard.py
echo                 source="health_dashboard" >> simple_health_dashboard.py
echo             ) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     async def _check_instance_health(self, instance): >> simple_health_dashboard.py
echo         instance_health = { >> simple_health_dashboard.py
echo             "id": instance["id"], >> simple_health_dashboard.py
echo             "host": instance["host"], >> simple_health_dashboard.py
echo             "port": instance["port"], >> simple_health_dashboard.py
echo             "status": HealthStatus.UNKNOWN, >> simple_health_dashboard.py
echo             "details": "Unknown", >> simple_health_dashboard.py
echo             "last_check": time.time() >> simple_health_dashboard.py
echo         } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         try: >> simple_health_dashboard.py
echo             # Get health check URL >> simple_health_dashboard.py
echo             health_url = instance.get("health_check_url") >> simple_health_dashboard.py
echo             if not health_url: >> simple_health_dashboard.py
echo                 health_url = f"http://{instance['host']}:{instance['port']}/health" >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo             # Check health >> simple_health_dashboard.py
echo             async with aiohttp.ClientSession() as session: >> simple_health_dashboard.py
echo                 try: >> simple_health_dashboard.py
echo                     async with session.get(health_url, timeout=2) as response: >> simple_health_dashboard.py
echo                         if response.status == 200: >> simple_health_dashboard.py
echo                             instance_health["status"] = HealthStatus.HEALTHY >> simple_health_dashboard.py
echo                             instance_health["details"] = "Healthy" >> simple_health_dashboard.py
echo                         else: >> simple_health_dashboard.py
echo                             instance_health["status"] = HealthStatus.UNHEALTHY >> simple_health_dashboard.py
echo                             instance_health["details"] = f"Health check failed: {response.status}" >> simple_health_dashboard.py
echo                 except asyncio.TimeoutError: >> simple_health_dashboard.py
echo                     instance_health["status"] = HealthStatus.UNHEALTHY >> simple_health_dashboard.py
echo                     instance_health["details"] = "Health check timed out" >> simple_health_dashboard.py
echo                 except Exception as e: >> simple_health_dashboard.py
echo                     instance_health["status"] = HealthStatus.UNHEALTHY >> simple_health_dashboard.py
echo                     instance_health["details"] = f"Error checking health: {str(e)}" >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         except Exception as e: >> simple_health_dashboard.py
echo             instance_health["status"] = HealthStatus.UNHEALTHY >> simple_health_dashboard.py
echo             instance_health["details"] = f"Error checking health: {str(e)}" >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         return instance_health >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     def _add_alert(self, level, message, source): >> simple_health_dashboard.py
echo         alert = { >> simple_health_dashboard.py
echo             "level": level, >> simple_health_dashboard.py
echo             "message": message, >> simple_health_dashboard.py
echo             "source": source, >> simple_health_dashboard.py
echo             "timestamp": time.time(), >> simple_health_dashboard.py
echo             "datetime": datetime.now().strftime("%%Y-%%m-%%d %%H:%%M:%%S") >> simple_health_dashboard.py
echo         } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         self.alerts.insert(0, alert) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Limit alerts list size >> simple_health_dashboard.py
echo         if len(self.alerts) > self.max_alerts: >> simple_health_dashboard.py
echo             self.alerts = self.alerts[:self.max_alerts] >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         log_level = logging.ERROR if level == "error" else logging.WARNING if level == "warning" else logging.INFO >> simple_health_dashboard.py
echo         logger.log(log_level, f"[{source}] {message}") >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo     async def _broadcast_updates(self): >> simple_health_dashboard.py
echo         if not self.active_connections: >> simple_health_dashboard.py
echo             return >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Prepare update data >> simple_health_dashboard.py
echo         update_data = { >> simple_health_dashboard.py
echo             "services": self.services_health, >> simple_health_dashboard.py
echo             "metrics": self.system_metrics, >> simple_health_dashboard.py
echo             "alerts": self.alerts[:10],  # Send only the 10 most recent alerts >> simple_health_dashboard.py
echo             "timestamp": time.time() >> simple_health_dashboard.py
echo         } >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo         # Send to all clients >> simple_health_dashboard.py
echo         for connection in list(self.active_connections): >> simple_health_dashboard.py
echo             try: >> simple_health_dashboard.py
echo                 await connection.send_json(update_data) >> simple_health_dashboard.py
echo             except Exception: >> simple_health_dashboard.py
echo                 # Remove failed connections >> simple_health_dashboard.py
echo                 self.active_connections.discard(connection) >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo async def main(): >> simple_health_dashboard.py
echo     dashboard = SystemHealthDashboard() >> simple_health_dashboard.py
echo     await dashboard.start() >> simple_health_dashboard.py
echo. >> simple_health_dashboard.py
echo if __name__ == "__main__": >> simple_health_dashboard.py
echo     asyncio.run(main()) >> simple_health_dashboard.py

REM Start the health dashboard
echo Starting the health dashboard...
python simple_health_dashboard.py

echo.
echo System Health Dashboard stopped
echo.

pause
