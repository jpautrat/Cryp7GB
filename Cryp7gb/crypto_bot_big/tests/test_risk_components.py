"""
Test script for risk components.

This script tests the risk calculator, limits, and events components.
"""

import asyncio
import json
import logging
import time
from typing import Dict

from services.risk.risk_calculator import RiskCalculator
from services.risk.risk_limits import RiskLimits
from services.risk.risk_events import RiskEventManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_risk_calculator():
    """Test the risk calculator."""
    logger.info("Testing risk calculator...")
    
    # Create risk calculator
    calculator = RiskCalculator()
    await calculator.initialize()
    
    # Create sample portfolio state
    portfolio_state = {
        "total_value": 100000.0,
        "positions": [
            {
                "symbol": "BTC/USD",
                "amount": 1.0,
                "value": 50000.0
            },
            {
                "symbol": "ETH/USD",
                "amount": 10.0,
                "value": 30000.0
            },
            {
                "symbol": "XRP/USD",
                "amount": 10000.0,
                "value": 10000.0
            }
        ]
    }
    
    # Create sample market state
    market_state = {
        "BTC/USD": {
            "symbol": "BTC/USD",
            "ticker": {
                "last": 50000.0,
                "bid": 49900.0,
                "ask": 50100.0,
                "volume": 1000.0
            },
            "timestamp": time.time()
        },
        "ETH/USD": {
            "symbol": "ETH/USD",
            "ticker": {
                "last": 3000.0,
                "bid": 2990.0,
                "ask": 3010.0,
                "volume": 5000.0
            },
            "timestamp": time.time()
        },
        "XRP/USD": {
            "symbol": "XRP/USD",
            "ticker": {
                "last": 1.0,
                "bid": 0.99,
                "ask": 1.01,
                "volume": 10000000.0
            },
            "timestamp": time.time()
        }
    }
    
    # Calculate risk metrics
    risk_metrics = await calculator.calculate_risk_metrics(
        portfolio_state=portfolio_state,
        market_state=market_state
    )
    
    # Print risk metrics
    logger.info("Risk metrics:")
    logger.info(f"Portfolio metrics: {json.dumps(risk_metrics['portfolio'], indent=2)}")
    logger.info(f"Position metrics: {json.dumps(risk_metrics['positions'], indent=2)}")
    
    # Clean up
    await calculator.cleanup()
    
    logger.info("Risk calculator test completed")

async def test_risk_limits():
    """Test the risk limits."""
    logger.info("Testing risk limits...")
    
    # Create risk limits
    limits = RiskLimits()
    await limits.initialize()
    
    # Set some limits
    await limits.set_limit("portfolio_var_limit", 0.05)
    await limits.set_limit("position_limit", 60000.0, "BTC/USD")
    
    # Get limits
    portfolio_var_limit = await limits.get_limit("portfolio_var_limit")
    position_limit = await limits.get_limit("position_limit", "BTC/USD")
    
    logger.info(f"Portfolio VaR limit: {portfolio_var_limit}")
    logger.info(f"BTC/USD position limit: {position_limit}")
    
    # Get all limits
    all_limits = await limits.get_all_limits()
    logger.info(f"All limits: {json.dumps(all_limits, indent=2)}")
    
    # Create sample risk metrics
    risk_metrics = {
        "portfolio": {
            "value": 100000.0,
            "volatility": 0.02,
            "var": 4000.0,
            "es": 5000.0,
            "exposure": 90000.0,
            "exposure_ratio": 0.9,
            "concentration": 0.6
        },
        "positions": {
            "BTC/USD": {
                "amount": 1.0,
                "value": 50000.0,
                "volatility": 0.03,
                "var": 2500.0,
                "es": 3000.0,
                "max_drawdown": 0.2
            },
            "ETH/USD": {
                "amount": 10.0,
                "value": 30000.0,
                "volatility": 0.04,
                "var": 2000.0,
                "es": 2500.0,
                "max_drawdown": 0.25
            }
        }
    }
    
    # Check limits
    breaches = await limits.check_limits(risk_metrics)
    
    logger.info(f"Limit breaches: {json.dumps(breaches, indent=2)}")
    
    # Clean up
    await limits.cleanup()
    
    logger.info("Risk limits test completed")

async def test_risk_events():
    """Test the risk events."""
    logger.info("Testing risk events...")
    
    # Create risk event manager
    event_manager = RiskEventManager()
    await event_manager.initialize()
    
    # Create some events
    event1_id = await event_manager.create_event(
        event_type="limit_breach",
        severity="high",
        details={
            "limit": "portfolio_var_limit",
            "value": 0.06,
            "threshold": 0.05
        }
    )
    
    event2_id = await event_manager.create_event(
        event_type="limit_breach",
        severity="medium",
        details={
            "limit": "position_limit:BTC/USD",
            "value": 70000.0,
            "threshold": 60000.0
        }
    )
    
    # Get events
    events = await event_manager.get_events()
    logger.info(f"All events: {json.dumps(events, indent=2)}")
    
    # Get active events
    active_events = await event_manager.get_active_events()
    logger.info(f"Active events: {json.dumps(active_events, indent=2)}")
    
    # Resolve an event
    await event_manager.resolve_event(
        event_id=event1_id,
        resolved_by="test_user",
        resolution_details={
            "action": "Reduced portfolio exposure"
        }
    )
    
    # Get active events again
    active_events = await event_manager.get_active_events()
    logger.info(f"Active events after resolution: {json.dumps(active_events, indent=2)}")
    
    # Clean up
    await event_manager.cleanup()
    
    logger.info("Risk events test completed")

async def main():
    """Run all tests."""
    await test_risk_calculator()
    await test_risk_limits()
    await test_risk_events()

if __name__ == "__main__":
    asyncio.run(main())
