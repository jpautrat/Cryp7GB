"""
Simple Message Bus for Institutional Crypto Trading System

This module implements a simplified message bus for testing purposes.
It uses in-memory queues instead of Kafka for inter-service communication.
"""

import asyncio
import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Union
from collections import defaultdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleMessageSerializer:
    """
    Simple message serialization/deserialization.
    """

    @staticmethod
    def serialize(data: Any) -> bytes:
        """
        Serialize data to bytes using JSON.

        Args:
            data: The data to serialize

        Returns:
            bytes: Serialized data
        """
        try:
            return json.dumps(data).encode('utf-8')
        except TypeError as e:
            logger.error(f"Error serializing data: {e}")
            return json.dumps({"error": "Serialization error"}).encode('utf-8')

    @staticmethod
    def deserialize(data: bytes) -> Any:
        """
        Deserialize bytes back to original data structure.

        Args:
            data: Serialized data

        Returns:
            Any: Deserialized data
        """
        try:
            return json.loads(data.decode('utf-8'))
        except Exception as e:
            logger.error(f"Error deserializing data: {e}")
            return {"error": "Deserialization error"}


class SimpleMessageBus:
    """
    Simple message bus for inter-service communication.
    Uses in-memory queues instead of Kafka.
    """

    def __init__(
        self,
        bootstrap_servers: str = 'localhost:9092',  # Ignored, kept for compatibility
        client_id: str = 'trading_system',
        max_batch_size: int = 16384,  # Ignored, kept for compatibility
        compression_type: str = 'lz4',  # Ignored, kept for compatibility
        thread_pool_size: int = 8  # Ignored, kept for compatibility
    ):
        """
        Initialize the simple message bus.

        Args:
            bootstrap_servers: Ignored, kept for compatibility
            client_id: Client identifier
            max_batch_size: Ignored, kept for compatibility
            compression_type: Ignored, kept for compatibility
            thread_pool_size: Ignored, kept for compatibility
        """
        self.client_id = client_id
        self.running = False
        self.serializer = SimpleMessageSerializer()
        
        # In-memory message queues
        self.topics = defaultdict(asyncio.Queue)
        
        # Subscribers
        self.subscribers = defaultdict(list)
        
        # Background tasks
        self.tasks = []
        
        # Performance metrics
        self.metrics = {
            'messages_published': 0,
            'messages_consumed': 0,
            'publish_latency_ms': [],
            'consume_latency_ms': [],
            'serialization_time_ms': [],
            'deserialization_time_ms': []
        }

    async def start(self):
        """Start the message bus."""
        logger.info("Starting simple message bus...")
        self.running = True
        logger.info("Simple message bus started")
        return True

    async def stop(self):
        """Stop the message bus."""
        logger.info("Stopping simple message bus...")
        self.running = False
        
        # Cancel all background tasks
        for task in self.tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self.tasks = []
        logger.info("Simple message bus stopped")

    async def publish(
        self,
        topic: str,
        message: Any,
        key: Optional[str] = None,
        headers: Optional[List[tuple]] = None,
        partition: Optional[int] = None
    ) -> bool:
        """
        Publish a message to a topic.

        Args:
            topic: Topic to publish to
            message: Message to publish
            key: Message key (ignored in simple implementation)
            headers: Message headers (ignored in simple implementation)
            partition: Specific partition (ignored in simple implementation)

        Returns:
            bool: Success status
        """
        if not self.running:
            logger.error("Cannot publish: Message bus not running")
            return False

        try:
            start_time = time.time()

            # Serialize message
            ser_start = time.time()
            serialized_message = self.serializer.serialize(message)
            ser_time = (time.time() - ser_start) * 1000
            self.metrics['serialization_time_ms'].append(ser_time)

            # Add message to queue
            await self.topics[topic].put(serialized_message)

            # Update metrics
            self.metrics['messages_published'] += 1
            latency = (time.time() - start_time) * 1000
            self.metrics['publish_latency_ms'].append(latency)

            return True

        except Exception as e:
            logger.error(f"Error publishing message to {topic}: {e}")
            return False

    async def subscribe(
        self,
        topic: str,
        group_id: str,
        callback: Callable[[Dict], None],
        auto_offset_reset: str = 'latest',  # Ignored, kept for compatibility
        enable_auto_commit: bool = True,  # Ignored, kept for compatibility
        max_poll_records: int = 500  # Ignored, kept for compatibility
    ):
        """
        Subscribe to a topic and process messages with the provided callback.

        Args:
            topic: Topic to subscribe to
            group_id: Consumer group ID
            callback: Callback function to process messages
            auto_offset_reset: Ignored, kept for compatibility
            enable_auto_commit: Ignored, kept for compatibility
            max_poll_records: Ignored, kept for compatibility
        """
        if not self.running:
            logger.error("Cannot subscribe: Message bus not running")
            return

        # Add subscriber
        subscriber_key = f"{topic}_{group_id}"
        self.subscribers[topic].append((group_id, callback))
        
        # Start consumer task
        task = asyncio.create_task(self._consume_messages(topic, group_id, callback))
        self.tasks.append(task)
        
        logger.info(f"Subscribed to topic {topic} with group {group_id}")

    async def _consume_messages(
        self,
        topic: str,
        group_id: str,
        callback: Callable[[Dict], None]
    ):
        """
        Consume messages from a topic and process them with the provided callback.

        Args:
            topic: Topic to consume from
            group_id: Consumer group ID
            callback: Callback function to process messages
        """
        try:
            while self.running:
                try:
                    # Get message from queue
                    serialized_message = await self.topics[topic].get()
                    
                    start_time = time.time()

                    # Deserialize message
                    deser_start = time.time()
                    deserialized = self.serializer.deserialize(serialized_message)
                    deser_time = (time.time() - deser_start) * 1000
                    self.metrics['deserialization_time_ms'].append(deser_time)

                    # Process message
                    await callback(deserialized)

                    # Update metrics
                    self.metrics['messages_consumed'] += 1
                    latency = (time.time() - start_time) * 1000
                    self.metrics['consume_latency_ms'].append(latency)
                    
                    # Mark as done
                    self.topics[topic].task_done()
                    
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Error consuming message from {topic}: {e}")
                    await asyncio.sleep(1)  # Sleep on error
                    
        except asyncio.CancelledError:
            logger.info(f"Consumer task for {topic}/{group_id} cancelled")
        except Exception as e:
            logger.error(f"Error in consumer task for {topic}/{group_id}: {e}")

    def get_metrics(self) -> Dict:
        """
        Get message bus metrics.

        Returns:
            Dict: Message bus metrics
        """
        metrics = {
            'messages_published': self.metrics['messages_published'],
            'messages_consumed': self.metrics['messages_consumed']
        }
        
        # Calculate average latencies
        if self.metrics['publish_latency_ms']:
            metrics['avg_publish_latency_ms'] = sum(self.metrics['publish_latency_ms']) / len(self.metrics['publish_latency_ms'])
            # Reset after reporting
            self.metrics['publish_latency_ms'] = []
        else:
            metrics['avg_publish_latency_ms'] = 0
            
        if self.metrics['consume_latency_ms']:
            metrics['avg_consume_latency_ms'] = sum(self.metrics['consume_latency_ms']) / len(self.metrics['consume_latency_ms'])
            # Reset after reporting
            self.metrics['consume_latency_ms'] = []
        else:
            metrics['avg_consume_latency_ms'] = 0
            
        return metrics


# Example usage
async def example():
    # Initialize message bus
    bus = SimpleMessageBus()
    await bus.start()
    
    # Define callback for processing messages
    async def process_message(message):
        print(f"Received message: {message}")
    
    # Subscribe to a topic
    await bus.subscribe("market_data", "market_processor", process_message)
    
    # Publish a message
    await bus.publish("market_data", {"symbol": "BTC/USD", "price": 50000})
    
    # Wait for processing
    await asyncio.sleep(1)
    
    # Stop message bus
    await bus.stop()

if __name__ == "__main__":
    asyncio.run(example())
