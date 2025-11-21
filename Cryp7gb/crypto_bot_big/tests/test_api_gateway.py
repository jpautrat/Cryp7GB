"""
Test script for API gateway.

This script tests the API gateway service.
"""

import asyncio
import json
import logging
import time
from typing import Dict

import aiohttp
import jwt

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API gateway settings
API_HOST = "localhost"
API_PORT = 8508
API_URL = f"http://{API_HOST}:{API_PORT}"

# Test user credentials
USERNAME = "admin"
PASSWORD = "password"

async def get_token() -> str:
    """
    Get an access token.
    
    Returns:
        str: Access token
    """
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{API_URL}/auth/token",
            data={"username": USERNAME, "password": PASSWORD}
        ) as response:
            if response.status != 200:
                raise Exception(f"Failed to get token: {await response.text()}")
            
            data = await response.json()
            return data["access_token"]

async def test_authentication():
    """Test authentication."""
    logger.info("Testing authentication...")
    
    # Get token
    token = await get_token()
    logger.info(f"Got token: {token}")
    
    # Decode token
    decoded = jwt.decode(token, options={"verify_signature": False})
    logger.info(f"Decoded token: {decoded}")
    
    # Test unauthorized access
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{API_URL}/system/status") as response:
            logger.info(f"Unauthorized access status: {response.status}")
    
    # Test authorized access
    async with aiohttp.ClientSession() as session:
        headers = {"Authorization": f"Bearer {token}"}
        async with session.get(f"{API_URL}/system/status", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"System status: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get system status: {await response.text()}")
    
    logger.info("Authentication test completed")

async def test_system_endpoints():
    """Test system endpoints."""
    logger.info("Testing system endpoints...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    async with aiohttp.ClientSession() as session:
        # Get system status
        async with session.get(f"{API_URL}/system/status", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"System status: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get system status: {await response.text()}")
        
        # Get services
        async with session.get(f"{API_URL}/system/services", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Services: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get services: {await response.text()}")
    
    logger.info("System endpoints test completed")

async def test_market_data_endpoints():
    """Test market data endpoints."""
    logger.info("Testing market data endpoints...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    async with aiohttp.ClientSession() as session:
        # Get exchanges
        async with session.get(f"{API_URL}/market-data/exchanges", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Exchanges: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get exchanges: {await response.text()}")
        
        # Get trading pairs
        async with session.get(f"{API_URL}/market-data/pairs?exchange=kraken", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Trading pairs: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get trading pairs: {await response.text()}")
        
        # Get ticker
        async with session.get(f"{API_URL}/market-data/ticker?exchange=kraken&symbol=BTC/USD", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Ticker: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get ticker: {await response.text()}")
    
    logger.info("Market data endpoints test completed")

async def test_portfolio_endpoints():
    """Test portfolio endpoints."""
    logger.info("Testing portfolio endpoints...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    async with aiohttp.ClientSession() as session:
        # Get portfolio
        async with session.get(f"{API_URL}/portfolio", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Portfolio: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get portfolio: {await response.text()}")
        
        # Get positions
        async with session.get(f"{API_URL}/portfolio/positions", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Positions: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get positions: {await response.text()}")
        
        # Get performance
        async with session.get(f"{API_URL}/portfolio/performance?timeframe=1d", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Performance: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get performance: {await response.text()}")
    
    logger.info("Portfolio endpoints test completed")

async def test_risk_endpoints():
    """Test risk endpoints."""
    logger.info("Testing risk endpoints...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    async with aiohttp.ClientSession() as session:
        # Get risk metrics
        async with session.get(f"{API_URL}/risk/metrics", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Risk metrics: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get risk metrics: {await response.text()}")
        
        # Get risk limits
        async with session.get(f"{API_URL}/risk/limits", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Risk limits: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get risk limits: {await response.text()}")
        
        # Get risk events
        async with session.get(f"{API_URL}/risk/events", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Risk events: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get risk events: {await response.text()}")
    
    logger.info("Risk endpoints test completed")

async def test_execution_endpoints():
    """Test execution endpoints."""
    logger.info("Testing execution endpoints...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    async with aiohttp.ClientSession() as session:
        # Get orders
        async with session.get(f"{API_URL}/execution/orders", headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Orders: {json.dumps(data, indent=2)}")
            else:
                logger.error(f"Failed to get orders: {await response.text()}")
        
        # Create order
        order = {
            "symbol": "BTC/USD",
            "exchange": "kraken",
            "type": "limit",
            "side": "buy",
            "amount": 0.1,
            "price": 50000.0
        }
        
        async with session.post(f"{API_URL}/execution/orders", json=order, headers=headers) as response:
            if response.status == 200:
                data = await response.json()
                logger.info(f"Create order response: {json.dumps(data, indent=2)}")
                
                # Cancel order
                if "order_id" in data:
                    order_id = data["order_id"]
                    async with session.post(f"{API_URL}/execution/orders/{order_id}/cancel", headers=headers) as cancel_response:
                        if cancel_response.status == 200:
                            cancel_data = await cancel_response.json()
                            logger.info(f"Cancel order response: {json.dumps(cancel_data, indent=2)}")
                        else:
                            logger.error(f"Failed to cancel order: {await cancel_response.text()}")
            else:
                logger.error(f"Failed to create order: {await response.text()}")
    
    logger.info("Execution endpoints test completed")

async def test_rate_limiting():
    """Test rate limiting."""
    logger.info("Testing rate limiting...")
    
    # Get token
    token = await get_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    # Make many requests
    async with aiohttp.ClientSession() as session:
        tasks = []
        for _ in range(1100):  # Assuming rate limit is 1000
            tasks.append(session.get(f"{API_URL}/system/status", headers=headers))
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count response statuses
        status_counts = {}
        for response in responses:
            if isinstance(response, Exception):
                status = "error"
            else:
                status = response.status
            
            if status not in status_counts:
                status_counts[status] = 0
            status_counts[status] += 1
        
        logger.info(f"Response status counts: {status_counts}")
    
    logger.info("Rate limiting test completed")

async def main():
    """Run all tests."""
    try:
        await test_authentication()
        await test_system_endpoints()
        await test_market_data_endpoints()
        await test_portfolio_endpoints()
        await test_risk_endpoints()
        await test_execution_endpoints()
        await test_rate_limiting()
    except Exception as e:
        logger.error(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
