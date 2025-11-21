"""
Test script for portfolio components.

This script tests the portfolio manager and position manager components.
"""

import asyncio
import json
import logging
import time
from typing import Dict

from services.portfolio.portfolio_manager import PortfolioManager
from services.portfolio.position_manager import PositionManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_position_manager():
    """Test the position manager."""
    logger.info("Testing position manager...")
    
    # Create position manager
    position_manager = PositionManager()
    await position_manager.initialize()
    
    # Create some positions
    btc_position_id = await position_manager.create_position(
        symbol="BTC/USD",
        exchange="kraken",
        amount=1.0,
        entry_price=50000.0,
        metadata={
            "strategy": "trend_following",
            "signal": "buy"
        }
    )
    
    eth_position_id = await position_manager.create_position(
        symbol="ETH/USD",
        exchange="kraken",
        amount=10.0,
        entry_price=3000.0,
        metadata={
            "strategy": "mean_reversion",
            "signal": "buy"
        }
    )
    
    # Get positions
    positions = await position_manager.get_positions()
    logger.info(f"All positions: {json.dumps(positions, indent=2)}")
    
    # Get specific position
    btc_position = await position_manager.get_position(btc_position_id)
    logger.info(f"BTC position: {json.dumps(btc_position, indent=2)}")
    
    # Update position price
    await position_manager.update_positions_price("BTC/USD", 52000.0)
    await position_manager.update_positions_price("ETH/USD", 3200.0)
    
    # Get updated positions
    positions = await position_manager.get_positions()
    logger.info(f"Updated positions: {json.dumps(positions, indent=2)}")
    
    # Add to position
    await position_manager.add_to_position(
        symbol="BTC/USD",
        exchange="kraken",
        amount=0.5,
        price=52000.0,
        metadata={
            "strategy": "trend_following",
            "signal": "buy"
        }
    )
    
    # Get updated position
    btc_position = await position_manager.get_position(btc_position_id)
    logger.info(f"BTC position after adding: {json.dumps(btc_position, indent=2)}")
    
    # Reduce position
    await position_manager.reduce_position(
        symbol="ETH/USD",
        exchange="kraken",
        amount=5.0,
        price=3200.0,
        metadata={
            "strategy": "mean_reversion",
            "signal": "sell"
        }
    )
    
    # Get updated position
    eth_position = await position_manager.get_position(eth_position_id)
    logger.info(f"ETH position after reducing: {json.dumps(eth_position, indent=2)}")
    
    # Close position
    await position_manager.close_position(
        position_id=btc_position_id,
        exit_price=53000.0
    )
    
    # Get all positions including closed
    positions = await position_manager.get_positions(status="all")
    logger.info(f"All positions including closed: {json.dumps(positions, indent=2)}")
    
    # Clean up
    await position_manager.cleanup()
    
    logger.info("Position manager test completed")

async def test_portfolio_manager():
    """Test the portfolio manager."""
    logger.info("Testing portfolio manager...")
    
    # Create portfolio manager
    portfolio_manager = PortfolioManager()
    await portfolio_manager.initialize()
    
    # Create sample positions
    positions = [
        {
            "symbol": "BTC/USD",
            "amount": 1.0,
            "value": 50000.0,
            "unrealized_pnl": 5000.0
        },
        {
            "symbol": "ETH/USD",
            "amount": 10.0,
            "value": 30000.0,
            "unrealized_pnl": 2000.0
        },
        {
            "symbol": "XRP/USD",
            "amount": 10000.0,
            "value": 10000.0,
            "unrealized_pnl": -500.0
        }
    ]
    
    # Update portfolio with positions
    await portfolio_manager.update_portfolio(positions)
    
    # Update cash
    await portfolio_manager.update_cash(10000.0)
    
    # Take snapshot
    await portfolio_manager._take_snapshot()
    
    # Get performance
    performance = await portfolio_manager.get_performance("1d")
    logger.info(f"Portfolio performance: {json.dumps(performance, indent=2)}")
    
    # Clean up
    await portfolio_manager.cleanup()
    
    logger.info("Portfolio manager test completed")

async def test_integrated_portfolio():
    """Test integrated portfolio and position management."""
    logger.info("Testing integrated portfolio and position management...")
    
    # Create managers
    portfolio_manager = PortfolioManager()
    position_manager = PositionManager()
    
    # Initialize managers
    await portfolio_manager.initialize()
    await position_manager.initialize()
    
    # Create some positions
    btc_position_id = await position_manager.create_position(
        symbol="BTC/USD",
        exchange="kraken",
        amount=1.0,
        entry_price=50000.0
    )
    
    eth_position_id = await position_manager.create_position(
        symbol="ETH/USD",
        exchange="kraken",
        amount=10.0,
        entry_price=3000.0
    )
    
    # Get positions
    positions = await position_manager.get_positions()
    
    # Update portfolio with positions
    await portfolio_manager.update_portfolio(positions)
    
    # Update position prices
    await position_manager.update_positions_price("BTC/USD", 52000.0)
    await position_manager.update_positions_price("ETH/USD", 3200.0)
    
    # Get updated positions
    positions = await position_manager.get_positions()
    
    # Update portfolio with updated positions
    await portfolio_manager.update_portfolio(positions)
    
    # Close a position
    await position_manager.close_position(
        position_id=btc_position_id,
        exit_price=53000.0
    )
    
    # Get updated positions
    positions = await position_manager.get_positions()
    
    # Update portfolio with updated positions
    await portfolio_manager.update_portfolio(positions)
    
    # Take snapshot
    await portfolio_manager._take_snapshot()
    
    # Clean up
    await portfolio_manager.cleanup()
    await position_manager.cleanup()
    
    logger.info("Integrated portfolio test completed")

async def main():
    """Run all tests."""
    await test_position_manager()
    await test_portfolio_manager()
    await test_integrated_portfolio()

if __name__ == "__main__":
    asyncio.run(main())
