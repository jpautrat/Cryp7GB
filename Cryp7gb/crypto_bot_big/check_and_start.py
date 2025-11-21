#!/usr/bin/env python
"""
Check and Start Script for Institutional Crypto Trading System

This script checks if the services are already running before starting them.
"""

import os
import sys
import subprocess
import time
import logging
import socket
import psutil
import asyncio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/check_and_start.log')
    ]
)
logger = logging.getLogger(__name__)

def create_directories():
    """Create necessary directories."""
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("data/models", exist_ok=True)
    os.makedirs("data/versions", exist_ok=True)
    os.makedirs("data/lifecycle", exist_ok=True)

def set_environment_variables():
    """Set environment variables."""
    os.environ["PYTHONPATH"] = os.getcwd()
    os.environ["USE_SIMPLE_MESSAGE_BUS"] = "true"
    os.environ["DEVELOPMENT_MODE"] = "true"

def apply_event_loop_patch():
    """Apply the event loop patch for Windows."""
    logger.info("Applying event loop patch for Windows...")
    try:
        # Set the event loop policy to use SelectorEventLoop on Windows
        if sys.platform == 'win32':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            logger.info("Applied Windows event loop patch (SelectorEventLoop)")
        return True
    except Exception as e:
        logger.error(f"Error applying Windows event loop patch: {e}")
        return False

def fix_import_paths():
    """Fix import paths."""
    logger.info("Fixing import paths...")
    try:
        subprocess.run([sys.executable, "fix_all_import_paths_comprehensive.py"], check=True)
        logger.info("Import paths fixed successfully")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Error fixing import paths: {e}")
        return False

def is_port_in_use(port):
    """Check if a port is in use."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def kill_process_on_port(port):
    """Kill the process using the specified port."""
    for proc in psutil.process_iter(['pid', 'name', 'connections']):
        try:
            for conn in proc.connections():
                if conn.laddr.port == port:
                    logger.info(f"Killing process {proc.pid} ({proc.name()}) using port {port}")
                    proc.kill()
                    return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return False

def start_service_registry():
    """Start the service registry."""
    # Check if port 8500 is in use
    if is_port_in_use(8500):
        logger.warning("Port 8500 is already in use. Killing the process...")
        if not kill_process_on_port(8500):
            logger.error("Failed to kill the process using port 8500")
            return None
        # Wait for the port to be released
        time.sleep(2)

    logger.info("Starting service registry...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.registry.service_registry"],
            stdout=open("logs/service_registry.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Service registry started with PID {process.pid}")
        time.sleep(5)  # Wait for service registry to start
        return process
    except Exception as e:
        logger.error(f"Error starting service registry: {e}")
        return None

def start_simple_message_bus():
    """Start the simple message bus."""
    logger.info("Starting simple message bus...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.infrastructure.simple_message_bus"],
            stdout=open("logs/simple_message_bus.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Simple message bus started with PID {process.pid}")
        time.sleep(5)  # Wait for message bus to start
        return process
    except Exception as e:
        logger.error(f"Error starting simple message bus: {e}")
        return None

def start_market_data_service():
    """Start the market data service."""
    logger.info("Starting market data service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.market_data.market_data_service"],
            stdout=open("logs/market_data_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Market data service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting market data service: {e}")
        return None

def start_model_service():
    """Start the model service."""
    logger.info("Starting model service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.model.model_service"],
            stdout=open("logs/model_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Model service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting model service: {e}")
        return None

def start_risk_service():
    """Start the risk service."""
    logger.info("Starting risk service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.risk.risk_service"],
            stdout=open("logs/risk_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Risk service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting risk service: {e}")
        return None

def start_portfolio_service():
    """Start the portfolio service."""
    logger.info("Starting portfolio service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.portfolio.portfolio_service"],
            stdout=open("logs/portfolio_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Portfolio service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting portfolio service: {e}")
        return None

def start_strategy_service():
    """Start the strategy service."""
    logger.info("Starting strategy service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.strategy.strategy_service"],
            stdout=open("logs/strategy_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Strategy service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting strategy service: {e}")
        return None

def start_execution_service():
    """Start the execution service."""
    logger.info("Starting execution service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.execution.execution_service", "--live", "true", "--require_approval", "false"],
            stdout=open("logs/execution_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Execution service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting execution service: {e}")
        return None

def start_api_gateway():
    """Start the API gateway."""
    logger.info("Starting API gateway...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.api_gateway.api_gateway_service"],
            stdout=open("logs/api_gateway.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"API gateway started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting API gateway: {e}")
        return None

def start_web_service():
    """Start the web service."""
    logger.info("Starting web service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.web.web_service"],
            stdout=open("logs/web_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Web service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting web service: {e}")
        return None

def start_monitor_service():
    """Start the monitor service."""
    logger.info("Starting monitor service...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "src.services.monitor.monitor_service"],
            stdout=open("logs/monitor_service.log", "w"),
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
        logger.info(f"Monitor service started with PID {process.pid}")
        time.sleep(5)  # Wait for service to start
        return process
    except Exception as e:
        logger.error(f"Error starting monitor service: {e}")
        return None

def kill_all_services():
    """Kill all services."""
    logger.info("Killing all services...")

    # Kill service registry
    if is_port_in_use(8500):
        kill_process_on_port(8500)

    # Kill other services
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.cmdline()
            if len(cmdline) > 1 and "python" in cmdline[0].lower():
                if any(service in " ".join(cmdline) for service in [
                    "service_registry",
                    "simple_message_bus",
                    "market_data_service",
                    "model_service",
                    "risk_service",
                    "portfolio_service",
                    "strategy_service",
                    "execution_service",
                    "api_gateway_service",
                    "web_service",
                    "monitor_service"
                ]):
                    logger.info(f"Killing process {proc.pid} ({proc.name()})")
                    proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    # Wait for processes to terminate
    time.sleep(5)
    logger.info("All services killed")

def main():
    """Run the check and start script."""
    logger.info("Starting check and start script...")

    # Create directories
    create_directories()

    # Set environment variables
    set_environment_variables()

    # Apply event loop patch
    if not apply_event_loop_patch():
        logger.error("Failed to apply event loop patch, aborting")
        return

    # Fix import paths
    if not fix_import_paths():
        logger.error("Failed to fix import paths, aborting")
        return

    # Kill all existing services
    kill_all_services()

    # Start services
    processes = []

    # Start service registry
    registry_process = start_service_registry()
    if registry_process:
        processes.append(("service_registry", registry_process))
    else:
        logger.error("Failed to start service registry, aborting")
        return

    # Start simple message bus
    message_bus_process = start_simple_message_bus()
    if message_bus_process:
        processes.append(("simple_message_bus", message_bus_process))
    else:
        logger.error("Failed to start simple message bus, aborting")
        return

    # Start market data service
    market_data_process = start_market_data_service()
    if market_data_process:
        processes.append(("market_data", market_data_process))

    # Start model service
    model_process = start_model_service()
    if model_process:
        processes.append(("model", model_process))

    # Start risk service
    risk_process = start_risk_service()
    if risk_process:
        processes.append(("risk", risk_process))

    # Start portfolio service
    portfolio_process = start_portfolio_service()
    if portfolio_process:
        processes.append(("portfolio", portfolio_process))

    # Start strategy service
    strategy_process = start_strategy_service()
    if strategy_process:
        processes.append(("strategy", strategy_process))

    # Start execution service
    execution_process = start_execution_service()
    if execution_process:
        processes.append(("execution", execution_process))

    # Start API gateway
    api_gateway_process = start_api_gateway()
    if api_gateway_process:
        processes.append(("api_gateway", api_gateway_process))

    # Start web service
    web_process = start_web_service()
    if web_process:
        processes.append(("web", web_process))

    # Start monitor service
    monitor_process = start_monitor_service()
    if monitor_process:
        processes.append(("monitor", monitor_process))

    logger.info("All services started successfully")

    # Keep the script running
    try:
        while True:
            # Check if processes are still running
            for name, process in processes:
                if process.poll() is not None:
                    logger.warning(f"{name} process exited with code {process.poll()}")

            time.sleep(10)
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    finally:
        # Stop all processes
        for name, process in reversed(processes):
            logger.info(f"Stopping {name} process...")
            try:
                process.terminate()
                process.wait(timeout=5)
            except Exception as e:
                logger.error(f"Error stopping {name} process: {e}")
                try:
                    process.kill()
                except:
                    pass

    logger.info("All services stopped")

if __name__ == "__main__":
    main()
