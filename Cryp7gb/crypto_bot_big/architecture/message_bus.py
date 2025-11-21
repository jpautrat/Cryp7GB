"""
Message Bus System for Institutional Crypto Trading System

This module implements a high-performance message bus using Kafka for inter-service communication.
It provides abstractions for publishing and subscribing to messages with optimized serialization.
"""

import asyncio
import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Union
from concurrent.futures import ThreadPoolExecutor

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
import msgpack
import numpy as np
import torch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageSerializer:
    """
    Message serialization/deserialization with support for numpy arrays and PyTorch tensors.
    Optimized for high-throughput, low-latency communication.
    """
    
    @staticmethod
    def serialize(data: Any) -> bytes:
        """
        Serialize data to bytes using msgpack for efficiency.
        Handles special types like numpy arrays and PyTorch tensors.
        
        Args:
            data: The data to serialize
            
        Returns:
            bytes: Serialized data
        """
        if isinstance(data, np.ndarray):
            return msgpack.packb({
                "type": "numpy.ndarray",
                "dtype": str(data.dtype),
                "shape": data.shape,
                "data": data.tobytes()
            })
        elif isinstance(data, torch.Tensor):
            tensor_numpy = data.cpu().numpy()
            return msgpack.packb({
                "type": "torch.Tensor",
                "dtype": str(tensor_numpy.dtype),
                "shape": tensor_numpy.shape,
                "data": tensor_numpy.tobytes(),
                "device": str(data.device)
            })
        else:
            try:
                return msgpack.packb(data)
            except TypeError:
                # Fall back to JSON for complex types
                return json.dumps(data).encode('utf-8')
    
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
            unpacked = msgpack.unpackb(data)
            
            if isinstance(unpacked, dict) and "type" in unpacked:
                if unpacked["type"] == "numpy.ndarray":
                    return np.frombuffer(
                        unpacked["data"], 
                        dtype=np.dtype(unpacked["dtype"])
                    ).reshape(unpacked["shape"])
                elif unpacked["type"] == "torch.Tensor":
                    tensor_numpy = np.frombuffer(
                        unpacked["data"],
                        dtype=np.dtype(unpacked["dtype"])
                    ).reshape(unpacked["shape"])
                    tensor = torch.from_numpy(tensor_numpy)
                    device_str = unpacked["device"]
                    if device_str != "cpu" and torch.cuda.is_available():
                        tensor = tensor.to(device_str)
                    return tensor
            
            return unpacked
        except Exception:
            # Try JSON deserialization as fallback
            return json.loads(data.decode('utf-8'))


class MessageBus:
    """
    High-performance message bus for inter-service communication.
    Provides publish-subscribe pattern with optimized serialization.
    """
    
    def __init__(
        self, 
        bootstrap_servers: str = 'localhost:9092',
        client_id: str = 'trading_system',
        max_batch_size: int = 16384,
        compression_type: str = 'lz4',
        thread_pool_size: int = 8
    ):
        """
        Initialize the message bus.
        
        Args:
            bootstrap_servers: Kafka bootstrap servers
            client_id: Client identifier
            max_batch_size: Maximum batch size in bytes
            compression_type: Compression algorithm (lz4, snappy, gzip)
            thread_pool_size: Size of thread pool for background tasks
        """
        self.bootstrap_servers = bootstrap_servers
        self.client_id = client_id
        self.max_batch_size = max_batch_size
        self.compression_type = compression_type
        
        self.producer = None
        self.consumers = {}
        self.running = False
        self.thread_pool = ThreadPoolExecutor(max_workers=thread_pool_size)
        self.serializer = MessageSerializer()
        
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
        """Initialize and start the message bus."""
        logger.info("Starting message bus...")
        self.running = True
        
        # Initialize producer
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            client_id=f"{self.client_id}-producer",
            max_batch_size=self.max_batch_size,
            compression_type=self.compression_type,
            acks='all'
        )
        
        await self.producer.start()
        logger.info("Message bus producer started")
    
    async def stop(self):
        """Stop the message bus and clean up resources."""
        logger.info("Stopping message bus...")
        self.running = False
        
        # Stop producer
        if self.producer:
            await self.producer.stop()
        
        # Stop all consumers
        for consumer in self.consumers.values():
            await consumer.stop()
        
        # Shutdown thread pool
        self.thread_pool.shutdown()
        
        logger.info("Message bus stopped")
    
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
            key: Message key for partitioning
            headers: Message headers
            partition: Specific partition (optional)
            
        Returns:
            bool: Success status
        """
        if not self.running or not self.producer:
            logger.error("Cannot publish: Message bus not running")
            return False
        
        try:
            start_time = time.time()
            
            # Serialize message
            ser_start = time.time()
            serialized_message = self.serializer.serialize(message)
            ser_time = (time.time() - ser_start) * 1000
            self.metrics['serialization_time_ms'].append(ser_time)
            
            # Encode key if provided
            encoded_key = key.encode() if key else None
            
            # Publish message
            await self.producer.send_and_wait(
                topic=topic,
                value=serialized_message,
                key=encoded_key,
                headers=headers,
                partition=partition
            )
            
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
        auto_offset_reset: str = 'latest',
        enable_auto_commit: bool = True,
        max_poll_records: int = 500
    ):
        """
        Subscribe to a topic and process messages with the provided callback.
        
        Args:
            topic: Topic to subscribe to
            group_id: Consumer group ID
            callback: Callback function to process messages
            auto_offset_reset: Offset reset strategy ('earliest' or 'latest')
            enable_auto_commit: Whether to auto-commit offsets
            max_poll_records: Maximum number of records per poll
        """
        if not self.running:
            logger.error("Cannot subscribe: Message bus not running")
            return
        
        consumer_key = f"{topic}_{group_id}"
        
        if consumer_key in self.consumers:
            logger.warning(f"Already subscribed to {topic} with group {group_id}")
            return
        
        try:
            # Create consumer
            consumer = AIOKafkaConsumer(
                topic,
                bootstrap_servers=self.bootstrap_servers,
                group_id=group_id,
                client_id=f"{self.client_id}-{group_id}",
                auto_offset_reset=auto_offset_reset,
                enable_auto_commit=enable_auto_commit,
                max_poll_records=max_poll_records
            )
            
            self.consumers[consumer_key] = consumer
            await consumer.start()
            
            # Start consumer task
            asyncio.create_task(self._consume_messages(consumer, callback))
            
            logger.info(f"Subscribed to topic {topic} with group {group_id}")
            
        except Exception as e:
            logger.error(f"Error subscribing to {topic}: {e}")
    
    async def _consume_messages(
        self,
        consumer: AIOKafkaConsumer,
        callback: Callable[[Dict], None]
    ):
        """
        Consume messages from a topic and process them with the callback.
        
        Args:
            consumer: Kafka consumer
            callback: Callback function to process messages
        """
        try:
            while self.running:
                try:
                    # Poll for messages
                    messages = await consumer.getmany(timeout_ms=100)
                    
                    for tp, msgs in messages.items():
                        for msg in msgs:
                            start_time = time.time()
                            
                            # Deserialize message
                            deser_start = time.time()
                            deserialized = self.serializer.deserialize(msg.value)
                            deser_time = (time.time() - deser_start) * 1000
                            self.metrics['deserialization_time_ms'].append(deser_time)
                            
                            # Process message in thread pool to avoid blocking
                            self.thread_pool.submit(callback, deserialized)
                            
                            # Update metrics
                            self.metrics['messages_consumed'] += 1
                            latency = (time.time() - start_time) * 1000
                            self.metrics['consume_latency_ms'].append(latency)
                            
                except Exception as e:
                    logger.error(f"Error consuming messages: {e}")
                    await asyncio.sleep(1)
                    
        except Exception as e:
            logger.error(f"Consumer loop error: {e}")
        finally:
            await consumer.stop()
    
    def get_metrics(self) -> Dict:
        """
        Get performance metrics for the message bus.
        
        Returns:
            Dict: Performance metrics
        """
        metrics = {
            'messages_published': self.metrics['messages_published'],
            'messages_consumed': self.metrics['messages_consumed']
        }
        
        # Calculate averages for latency metrics
        for metric in ['publish_latency_ms', 'consume_latency_ms', 
                      'serialization_time_ms', 'deserialization_time_ms']:
            values = self.metrics[metric]
            if values:
                metrics[f'avg_{metric}'] = sum(values) / len(values)
                metrics[f'max_{metric}'] = max(values)
                # Reset after reporting
                self.metrics[metric] = []
            else:
                metrics[f'avg_{metric}'] = 0
                metrics[f'max_{metric}'] = 0
        
        return metrics


# Example usage
async def example():
    # Initialize message bus
    bus = MessageBus()
    await bus.start()
    
    # Define callback for processing messages
    def process_message(message):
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
