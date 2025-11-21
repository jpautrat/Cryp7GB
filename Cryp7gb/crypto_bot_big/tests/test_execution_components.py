"""
Test script for execution components.

This script tests the execution service components.
"""

import asyncio
import json
import logging
import time
from typing import Dict

from services.execution.order_manager import OrderManager
from services.execution.execution_algorithms import ExecutionAlgorithms

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_order_manager():
    """Test the order manager."""
    logger.info("Testing order manager...")
    
    # Create order manager
    order_manager = OrderManager(simulation_mode=True)
    
    # Initialize order manager
    await order_manager.initialize()
    
    # Create some orders
    order1_id = await order_manager.create_order(
        symbol="BTC/USD",
        exchange="kraken",
        order_type="market",
        side="buy",
        amount=0.1,
        price=50000.0
    )
    
    order2_id = await order_manager.create_order(
        symbol="ETH/USD",
        exchange="kraken",
        order_type="limit",
        side="buy",
        amount=1.0,
        price=3000.0
    )
    
    # Get orders
    order1 = await order_manager.get_order(order1_id)
    order2 = await order_manager.get_order(order2_id)
    
    logger.info(f"Order 1: {json.dumps(order1, indent=2)}")
    logger.info(f"Order 2: {json.dumps(order2, indent=2)}")
    
    # Get all orders
    orders = await order_manager.get_orders()
    logger.info(f"All orders: {len(orders)}")
    
    # Update an order
    await order_manager.update_order(
        order_id=order2_id,
        status="partially_filled",
        filled=0.5,
        remaining=0.5
    )
    
    # Get updated order
    order2_updated = await order_manager.get_order(order2_id)
    logger.info(f"Updated order 2: {json.dumps(order2_updated, indent=2)}")
    
    # Cancel an order
    await order_manager.cancel_order(order2_id)
    
    # Get cancelled order
    order2_cancelled = await order_manager.get_order(order2_id)
    logger.info(f"Cancelled order 2: {json.dumps(order2_cancelled, indent=2)}")
    
    # Clean up
    await order_manager.cleanup()
    
    logger.info("Order manager test completed")

async def test_execution_algorithms():
    """Test the execution algorithms."""
    logger.info("Testing execution algorithms...")
    
    # Create order manager
    order_manager = OrderManager(simulation_mode=True)
    
    # Initialize order manager
    await order_manager.initialize()
    
    # Create execution algorithms
    execution_algorithms = ExecutionAlgorithms(
        order_manager=order_manager,
        simulation_mode=True
    )
    
    # Initialize execution algorithms
    await execution_algorithms.initialize()
    
    # Get available algorithms
    algorithms = execution_algorithms.get_algorithms()
    logger.info(f"Available algorithms: {json.dumps(algorithms, indent=2)}")
    
    # Test TWAP algorithm
    twap_params = {
        "symbol": "BTC/USD",
        "exchange": "kraken",
        "side": "buy",
        "amount": 0.1,
        "duration": 10,  # 10 seconds for testing
        "num_slices": 5
    }
    
    twap_result = await execution_algorithms.execute_algorithm(
        algorithm_id="twap",
        params=twap_params
    )
    
    logger.info(f"TWAP execution started: {json.dumps(twap_result, indent=2)}")
    
    # Wait for TWAP to complete
    execution_id = twap_result["execution_id"]
    while execution_id in execution_algorithms.algorithm_tasks:
        logger.info("Waiting for TWAP to complete...")
        await asyncio.sleep(1)
    
    # Get orders created by TWAP
    twap_orders = await order_manager.get_orders()
    logger.info(f"TWAP created {len(twap_orders)} orders")
    
    # Test Iceberg algorithm
    iceberg_params = {
        "symbol": "ETH/USD",
        "exchange": "kraken",
        "side": "buy",
        "amount": 1.0,
        "visible_size": 0.2,
        "price": 3000.0
    }
    
    # In simulation mode, we'll modify the Iceberg algorithm to complete quickly
    # by setting all orders to "closed" immediately
    original_create_order = order_manager.create_order
    
    async def mock_create_order(*args, **kwargs):
        order_id = await original_create_order(*args, **kwargs)
        await order_manager.update_order(order_id, status="closed")
        return order_id
    
    order_manager.create_order = mock_create_order
    
    iceberg_result = await execution_algorithms.execute_algorithm(
        algorithm_id="iceberg",
        params=iceberg_params
    )
    
    logger.info(f"Iceberg execution started: {json.dumps(iceberg_result, indent=2)}")
    
    # Wait for Iceberg to complete
    execution_id = iceberg_result["execution_id"]
    while execution_id in execution_algorithms.algorithm_tasks:
        logger.info("Waiting for Iceberg to complete...")
        await asyncio.sleep(1)
    
    # Restore original create_order method
    order_manager.create_order = original_create_order
    
    # Get all orders
    all_orders = await order_manager.get_orders()
    logger.info(f"Total orders created: {len(all_orders)}")
    
    # Clean up
    await execution_algorithms.cleanup()
    await order_manager.cleanup()
    
    logger.info("Execution algorithms test completed")

async def test_order_lifecycle():
    """Test the order lifecycle."""
    logger.info("Testing order lifecycle...")
    
    # Create order manager
    order_manager = OrderManager(simulation_mode=True)
    
    # Initialize order manager
    await order_manager.initialize()
    
    # Create a limit order
    order_id = await order_manager.create_order(
        symbol="BTC/USD",
        exchange="kraken",
        order_type="limit",
        side="buy",
        amount=0.1,
        price=50000.0
    )
    
    # Get initial order
    order = await order_manager.get_order(order_id)
    logger.info(f"Initial order: {json.dumps(order, indent=2)}")
    
    # Update order to partially filled
    await order_manager.update_order(
        order_id=order_id,
        status="partially_filled",
        filled=0.05,
        remaining=0.05,
        average=49900.0,
        cost=2495.0,
        fee=2.495,
        fee_currency="USD"
    )
    
    # Get partially filled order
    order = await order_manager.get_order(order_id)
    logger.info(f"Partially filled order: {json.dumps(order, indent=2)}")
    
    # Update order to filled
    await order_manager.update_order(
        order_id=order_id,
        status="closed",
        filled=0.1,
        remaining=0.0,
        average=49950.0,
        cost=4995.0,
        fee=4.995,
        fee_currency="USD"
    )
    
    # Get filled order
    order = await order_manager.get_order(order_id)
    logger.info(f"Filled order: {json.dumps(order, indent=2)}")
    
    # Create another order and cancel it
    order_id = await order_manager.create_order(
        symbol="ETH/USD",
        exchange="kraken",
        order_type="limit",
        side="buy",
        amount=1.0,
        price=3000.0
    )
    
    # Get initial order
    order = await order_manager.get_order(order_id)
    logger.info(f"Initial order: {json.dumps(order, indent=2)}")
    
    # Cancel order
    await order_manager.cancel_order(order_id)
    
    # Get cancelled order
    order = await order_manager.get_order(order_id)
    logger.info(f"Cancelled order: {json.dumps(order, indent=2)}")
    
    # Clean up
    await order_manager.cleanup()
    
    logger.info("Order lifecycle test completed")

async def main():
    """Run all tests."""
    await test_order_manager()
    await test_execution_algorithms()
    await test_order_lifecycle()

if __name__ == "__main__":
    asyncio.run(main())
