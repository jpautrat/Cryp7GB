"""
Message Bus Factory for Institutional Crypto Trading System

This module provides a factory for creating message bus instances.
It can create either a Kafka-based message bus or a simple in-memory message bus
based on configuration.
"""

import logging
import os
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_message_bus(
    bootstrap_servers: str = 'localhost:9092',
    client_id: str = 'trading_system',
    max_batch_size: int = 16384,
    compression_type: str = 'lz4',
    thread_pool_size: int = 8,
    force_simple: bool = False
):
    """
    Create a message bus instance based on configuration.
    
    Args:
        bootstrap_servers: Kafka bootstrap servers
        client_id: Client identifier
        max_batch_size: Maximum batch size in bytes
        compression_type: Compression algorithm (lz4, snappy, gzip)
        thread_pool_size: Size of thread pool for background tasks
        force_simple: Force using the simple message bus
        
    Returns:
        MessageBus: A message bus instance
    """
    # Check if we should use the simple message bus
    use_simple = force_simple or os.environ.get('USE_SIMPLE_MESSAGE_BUS', 'false').lower() == 'true'
    
    if use_simple:
        logger.info("Using simple message bus")
        from src.infrastructure.simple_message_bus import SimpleMessageBus
        return SimpleMessageBus(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            max_batch_size=max_batch_size,
            compression_type=compression_type,
            thread_pool_size=thread_pool_size
        )
    else:
        logger.info("Using Kafka-based message bus")
        from src.infrastructure.message_bus import MessageBus
        return MessageBus(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            max_batch_size=max_batch_size,
            compression_type=compression_type,
            thread_pool_size=thread_pool_size
        )
