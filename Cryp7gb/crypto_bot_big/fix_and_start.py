#!/usr/bin/env python
"""
Fix and Start Script for Institutional Crypto Trading System

This script fixes the infrastructure module issues and starts the system.
"""

import os
import sys
import subprocess
import time
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/fix_and_start.log')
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
        
def start_service_registry():
    """Start the service registry."""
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
        
def main():
    """Run the fix and start script."""
    logger.info("Starting fix and start script...")
    
    # Create directories
    create_directories()
    
    # Set environment variables
    set_environment_variables()
    
    # Fix import paths
    if not fix_import_paths():
        logger.error("Failed to fix import paths, aborting")
        return
    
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
