"""
Run Model Service

This script runs the model service for the institutional crypto trading system.
"""

import asyncio
import argparse
import json
import logging
import os
import sys

from src.services.model.model_service import ModelService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def main():
    """Run the model service."""
    parser = argparse.ArgumentParser(description='Run the model service')
    parser.add_argument('--host', type=str, help='Host to bind the service to')
    parser.add_argument('--port', type=int, help='Port to bind the service to')
    parser.add_argument('--registry-host', type=str, help='Host of the service registry')
    parser.add_argument('--registry-port', type=int, help='Port of the service registry')
    parser.add_argument('--message-bus-servers', type=str, help='Kafka bootstrap servers')
    parser.add_argument('--config', type=str, help='Path to configuration file')
    
    args = parser.parse_args()
    
    # Load configuration
    config_path = args.config or 'config.json'
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Get service configuration
    service_config = config.get('services', {}).get('model', {})
    
    # Create service
    service = ModelService(
        host=args.host or service_config.get('host', 'localhost'),
        port=args.port or service_config.get('port', 8506),
        registry_host=args.registry_host or config.get('services', {}).get('registry', {}).get('host', 'localhost'),
        registry_port=args.registry_port or config.get('services', {}).get('registry', {}).get('port', 8500),
        message_bus_servers=args.message_bus_servers or config.get('system', {}).get('kafka_servers', 'localhost:9092'),
        config_path=config_path
    )
    
    # Start service
    await service.start()
    
    # Keep service running
    try:
        while service.running:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down model service...")
    finally:
        await service.stop()

if __name__ == '__main__':
    asyncio.run(main())
