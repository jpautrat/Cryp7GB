"""
Portfolio Service for Institutional Crypto Trading System

This module implements a microservice for managing portfolio and positions.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Body

from src.infrastructure.microservice import Microservice
from src.infrastructure.config import get_config
from src.services.portfolio.portfolio_manager import PortfolioManager
from src.services.portfolio.position_manager import PositionManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PortfolioService(Microservice):
    """
    Portfolio service for managing portfolio and positions.
    Handles portfolio tracking, position management, and performance analysis.
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8505,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the portfolio service.
        
        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="portfolio",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )
        
        # Portfolio state
        self.portfolio_manager = None
        self.position_manager = None
        self.portfolio_state = {}
        
        # Portfolio settings
        self.update_interval_ms = 1000
        self.simulation_mode = True
        
        # Background tasks
        self.portfolio_update_task = None
        
        # Set up API routes
        self.setup_api_routes()
    
    def setup_api_routes(self):
        """Set up API routes for the portfolio service."""
        router = APIRouter(prefix="/portfolio", tags=["Portfolio"])
        
        @router.get("/")
        async def get_portfolio():
            """Get current portfolio state."""
            return self.portfolio_state
        
        @router.get("/positions")
        async def get_positions(
            symbol: Optional[str] = Query(None, description="Filter by symbol")
        ):
            """Get current positions."""
            positions = await self.position_manager.get_positions(symbol)
            return {"positions": positions}
        
        @router.get("/positions/{position_id}")
        async def get_position(position_id: str):
            """Get position details."""
            position = await self.position_manager.get_position(position_id)
            if not position:
                raise HTTPException(status_code=404, detail=f"Position not found: {position_id}")
            
            return position
        
        @router.get("/performance")
        async def get_performance(
            timeframe: str = Query("1d", description="Timeframe (1h, 1d, 1w, 1m, all)")
        ):
            """Get portfolio performance."""
            performance = await self.portfolio_manager.get_performance(timeframe)
            return performance
        
        @router.post("/positions")
        async def create_position(position: Dict = Body(...)):
            """
            Create a new position.
            
            Args:
                position: Position details
            """
            try:
                position_id = await self.position_manager.create_position(
                    symbol=position.get("symbol"),
                    exchange=position.get("exchange"),
                    amount=position.get("amount"),
                    entry_price=position.get("entry_price"),
                    metadata=position.get("metadata", {})
                )
                
                return {"position_id": position_id, "message": "Position created successfully"}
                
            except Exception as e:
                logger.error(f"Error creating position: {e}")
                raise HTTPException(status_code=500, detail=f"Error creating position: {str(e)}")
        
        @router.post("/positions/{position_id}/close")
        async def close_position(
            position_id: str,
            exit_price: float = Body(..., embed=True)
        ):
            """
            Close a position.
            
            Args:
                position_id: Position ID
                exit_price: Exit price
            """
            try:
                success = await self.position_manager.close_position(
                    position_id=position_id,
                    exit_price=exit_price
                )
                
                if not success:
                    raise HTTPException(status_code=500, detail=f"Failed to close position: {position_id}")
                
                return {"message": f"Position {position_id} closed successfully"}
                
            except Exception as e:
                logger.error(f"Error closing position: {e}")
                raise HTTPException(status_code=500, detail=f"Error closing position: {str(e)}")
        
        @router.post("/positions/{position_id}/update")
        async def update_position(
            position_id: str,
            update: Dict = Body(...)
        ):
            """
            Update a position.
            
            Args:
                position_id: Position ID
                update: Position update
            """
            try:
                success = await self.position_manager.update_position(
                    position_id=position_id,
                    **update
                )
                
                if not success:
                    raise HTTPException(status_code=500, detail=f"Failed to update position: {position_id}")
                
                return {"message": f"Position {position_id} updated successfully"}
                
            except Exception as e:
                logger.error(f"Error updating position: {e}")
                raise HTTPException(status_code=500, detail=f"Error updating position: {str(e)}")
        
        # Add router to app
        self.app.include_router(router)
    
    async def initialize(self):
        """Initialize the portfolio service."""
        logger.info("Initializing portfolio service...")
        
        # Load configuration
        config = get_config()
        self.update_interval_ms = config.get("services.portfolio.update_interval_ms", 1000)
        self.simulation_mode = config.get("system.simulation_mode", True)
        
        # Initialize portfolio manager
        self.portfolio_manager = PortfolioManager()
        await self.portfolio_manager.initialize()
        
        # Initialize position manager
        self.position_manager = PositionManager()
        await self.position_manager.initialize()
        
        # Start portfolio update task
        self.portfolio_update_task = asyncio.create_task(self._portfolio_update_loop())
        
        # Subscribe to market data
        await self.subscribe_to_topic("market_data.ticker", self.handle_market_data)
        
        # Subscribe to order executions
        await self.subscribe_to_topic("order_executions", self.handle_order_execution)
        
        # Subscribe to control messages
        await self.subscribe_to_topic("portfolio_control", self.handle_control_message)
        
        logger.info("Portfolio service initialized successfully")
    
    async def _portfolio_update_loop(self):
        """Periodically update portfolio state."""
        while self.running:
            try:
                # Get current positions
                positions = await self.position_manager.get_positions()
                
                # Calculate portfolio value
                total_value = sum(position.get("value", 0) for position in positions)
                
                # Calculate portfolio metrics
                pnl = sum(position.get("unrealized_pnl", 0) for position in positions)
                pnl_percentage = pnl / total_value if total_value > 0 else 0
                
                # Update portfolio state
                self.portfolio_state = {
                    "total_value": total_value,
                    "pnl": pnl,
                    "pnl_percentage": pnl_percentage,
                    "positions": positions,
                    "position_count": len(positions),
                    "timestamp": time.time()
                }
                
                # Publish portfolio update
                await self.publish_message(
                    topic="portfolio_updates",
                    message={
                        "portfolio": self.portfolio_state
                    }
                )
                
                # Sleep for update interval
                await asyncio.sleep(self.update_interval_ms / 1000)
                
            except Exception as e:
                logger.error(f"Error in portfolio update: {e}")
                await asyncio.sleep(1)  # Longer sleep on error
    
    async def handle_market_data(self, message: Dict):
        """
        Handle market data messages.
        
        Args:
            message: Market data message
        """
        try:
            # Extract market data
            exchange = message.get("exchange")
            symbol = message.get("symbol")
            ticker = message.get("ticker")
            
            if not exchange or not symbol or not ticker:
                logger.warning(f"Invalid market data message: {message}")
                return
            
            # Update positions with current market price
            await self.position_manager.update_positions_price(
                symbol=symbol,
                price=ticker["last"]
            )
            
        except Exception as e:
            logger.error(f"Error handling market data: {e}")
    
    async def handle_order_execution(self, message: Dict):
        """
        Handle order execution messages.
        
        Args:
            message: Order execution message
        """
        try:
            # Extract order data
            order_id = message.get("order_id")
            exchange = message.get("exchange")
            symbol = message.get("symbol")
            side = message.get("side")
            amount = message.get("amount")
            price = message.get("price")
            
            if not order_id or not exchange or not symbol or not side or not amount:
                logger.warning(f"Invalid order execution message: {message}")
                return
            
            # Handle order execution
            if side == "buy":
                # Create new position or add to existing
                await self.position_manager.add_to_position(
                    symbol=symbol,
                    exchange=exchange,
                    amount=amount,
                    price=price,
                    metadata={
                        "order_id": order_id
                    }
                )
            elif side == "sell":
                # Reduce position or close
                await self.position_manager.reduce_position(
                    symbol=symbol,
                    exchange=exchange,
                    amount=amount,
                    price=price,
                    metadata={
                        "order_id": order_id
                    }
                )
            
        except Exception as e:
            logger.error(f"Error handling order execution: {e}")
    
    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the portfolio service.
        
        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return
            
            action = message["action"]
            
            if action == "reset_portfolio":
                # Reset portfolio
                await self.portfolio_manager.reset_portfolio()
                await self.position_manager.reset_positions()
                logger.info("Reset portfolio")
            
            elif action == "update_interval":
                # Update portfolio update interval
                interval_ms = message.get("interval_ms")
                
                if not interval_ms or not isinstance(interval_ms, int):
                    logger.warning(f"Invalid update_interval message: {message}")
                    return
                
                self.update_interval_ms = interval_ms
                logger.info(f"Updated portfolio update interval to {interval_ms} ms")
            
            else:
                logger.warning(f"Unknown control action: {action}")
                
        except Exception as e:
            logger.error(f"Error handling control message: {e}")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up portfolio service...")
        
        # Cancel portfolio update task
        if self.portfolio_update_task:
            self.portfolio_update_task.cancel()
            try:
                await self.portfolio_update_task
            except asyncio.CancelledError:
                pass
        
        # Clean up portfolio manager
        if self.portfolio_manager:
            await self.portfolio_manager.cleanup()
        
        # Clean up position manager
        if self.position_manager:
            await self.position_manager.cleanup()
    
    def get_metrics(self) -> Dict:
        """
        Get service metrics.
        
        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()
        
        # Add portfolio service specific metrics
        metrics.update({
            "update_interval_ms": self.update_interval_ms,
            "position_count": len(self.portfolio_state.get("positions", [])),
            "portfolio_value": self.portfolio_state.get("total_value", 0),
            "portfolio_pnl": self.portfolio_state.get("pnl", 0),
            "portfolio_pnl_percentage": self.portfolio_state.get("pnl_percentage", 0)
        })
        
        return metrics


async def main():
    """Run the portfolio service."""
    service = PortfolioService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
