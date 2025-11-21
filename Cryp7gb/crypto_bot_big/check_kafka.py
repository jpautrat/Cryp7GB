import asyncio
import aiokafka
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def check_kafka_connection():
    """Check if Kafka is running and accessible."""
    try:
        logger.info("Checking Kafka connection...")
        
        # Create a consumer
        consumer = aiokafka.AIOKafkaConsumer(
            bootstrap_servers='localhost:9092',
            group_id='kafka_check',
            auto_offset_reset='earliest'
        )
        
        # Try to start the consumer
        await consumer.start()
        logger.info("Successfully connected to Kafka!")
        
        # Get cluster metadata
        cluster_metadata = await consumer.describe_cluster()
        logger.info(f"Kafka cluster nodes: {cluster_metadata.nodes}")
        logger.info(f"Kafka controller: {cluster_metadata.controller_id}")
        
        # Close the consumer
        await consumer.stop()
        
        return True
    except Exception as e:
        logger.error(f"Failed to connect to Kafka: {e}")
        logger.error("Make sure Kafka is installed and running on localhost:9092")
        return False

if __name__ == "__main__":
    # Fix for Windows event loop
    import platform
    if platform.system() == 'Windows':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    result = asyncio.run(check_kafka_connection())
    
    if result:
        print("\nKafka connection successful! The system should be able to start.")
    else:
        print("\nKafka connection failed. Please install and start Kafka before running the trading system.")
        print("You can download Kafka from: https://kafka.apache.org/downloads")
        print("Quick start guide: https://kafka.apache.org/quickstart")
