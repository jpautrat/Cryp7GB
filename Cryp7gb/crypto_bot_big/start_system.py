#!/usr/bin/env python
"""
Start script for the Institutional Crypto Trading System.

This script starts the system controller, which in turn starts all microservices.
"""

import asyncio
import argparse
import logging
import os
import sys

from src.core.system_controller import SystemController

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('system.log')
    ]
)
logger = logging.getLogger(__name__)

async def main():
    """Start the trading system."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Start the Institutional Crypto Trading System')
    parser.add_argument('--config', type=str, help='Path to configuration file')
    parser.add_argument('--registry-host', type=str, default='localhost', help='Service registry host')
    parser.add_argument('--registry-port', type=int, default=8500, help='Service registry port')
    args = parser.parse_args()
    
    try:
        # Create system controller
        controller = SystemController(
            config_path=args.config,
            registry_host=args.registry_host,
            registry_port=args.registry_port
        )
        
        # Initialize controller
        await controller.initialize()
        
        # Start controller
        await controller.start()
        
        # Keep the controller running
        while controller.running:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Error starting system: {e}")
    finally:
        # Stop controller
        if 'controller' in locals():
            await controller.stop()

if __name__ == "__main__":
    asyncio.run(main())
