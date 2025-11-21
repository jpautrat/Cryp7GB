"""
Strategy Service for Institutional Crypto Trading System

This module implements a microservice for executing trading strategies
and generating trading signals.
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
from src.services.strategy.strategy_registry import StrategyRegistry
from src.services.strategy.strategy_evaluator import StrategyEvaluator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StrategyService(Microservice):
    """
    Strategy service for executing trading strategies and generating signals.
    Handles strategy management, execution, and evaluation.
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8502,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the strategy service.
        
        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="strategy",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )
        
        # Strategy state
        self.strategy_registry = None
        self.strategy_evaluator = None
        self.active_strategies = {}
        self.strategy_metrics = {}
        self.signal_count = 0
        
        # Execution settings
        self.evaluation_interval_ms = 500
        
        # Background tasks
        self.strategy_execution_tasks = []
        
        # Set up API routes
        self.setup_api_routes()
    
    def setup_api_routes(self):
        """Set up API routes for the strategy service."""
        router = APIRouter(prefix="/strategies", tags=["Strategies"])
        
        @router.get("/")
        async def get_strategies():
            """Get available strategies."""
            strategies = await self.strategy_registry.list_strategies()
            return {"strategies": strategies}
        
        @router.get("/{strategy_id}")
        async def get_strategy(strategy_id: str):
            """Get strategy details."""
            strategy_info = await self.strategy_registry.get_strategy(strategy_id)
            if not strategy_info:
                raise HTTPException(status_code=404, detail=f"Strategy not found: {strategy_id}")
            
            return strategy_info
        
        @router.post("/")
        async def create_strategy(strategy: Dict = Body(...)):
            """
            Create a new strategy.
            
            Args:
                strategy: Strategy definition
            """
            try:
                strategy_id = await self.strategy_registry.register_strategy(
                    name=strategy.get("name"),
                    description=strategy.get("description"),
                    config=strategy.get("config", {}),
                    metadata=strategy.get("metadata", {})
                )
                
                return {"strategy_id": strategy_id, "message": "Strategy created successfully"}
                
            except Exception as e:
                logger.error(f"Error creating strategy: {e}")
                raise HTTPException(status_code=500, detail=f"Error creating strategy: {str(e)}")
        
        @router.post("/{strategy_id}/activate")
        async def activate_strategy(strategy_id: str):
            """
            Activate a strategy.
            
            Args:
                strategy_id: Strategy ID
            """
            try:
                success = await self.activate_strategy(strategy_id)
                if not success:
                    raise HTTPException(status_code=500, detail=f"Failed to activate strategy: {strategy_id}")
                
                return {"message": f"Strategy {strategy_id} activated successfully"}
                
            except Exception as e:
                logger.error(f"Error activating strategy: {e}")
                raise HTTPException(status_code=500, detail=f"Error activating strategy: {str(e)}")
        
        @router.post("/{strategy_id}/deactivate")
        async def deactivate_strategy(strategy_id: str):
            """
            Deactivate a strategy.
            
            Args:
                strategy_id: Strategy ID
            """
            try:
                success = await self.deactivate_strategy(strategy_id)
                if not success:
                    raise HTTPException(status_code=500, detail=f"Failed to deactivate strategy: {strategy_id}")
                
                return {"message": f"Strategy {strategy_id} deactivated successfully"}
                
            except Exception as e:
                logger.error(f"Error deactivating strategy: {e}")
                raise HTTPException(status_code=500, detail=f"Error deactivating strategy: {str(e)}")
        
        @router.get("/{strategy_id}/signals")
        async def get_strategy_signals(
            strategy_id: str,
            limit: int = Query(10, description="Number of signals to return")
        ):
            """
            Get recent signals from a strategy.
            
            Args:
                strategy_id: Strategy ID
                limit: Number of signals to return
            """
            try:
                signals = await self.strategy_evaluator.get_recent_signals(strategy_id, limit)
                return {"signals": signals}
                
            except Exception as e:
                logger.error(f"Error getting strategy signals: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting strategy signals: {str(e)}")
        
        @router.get("/{strategy_id}/performance")
        async def get_strategy_performance(strategy_id: str):
            """
            Get strategy performance metrics.
            
            Args:
                strategy_id: Strategy ID
            """
            try:
                performance = await self.strategy_evaluator.get_performance(strategy_id)
                return performance
                
            except Exception as e:
                logger.error(f"Error getting strategy performance: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting strategy performance: {str(e)}")
        
        # Add router to app
        self.app.include_router(router)
    
    async def initialize(self):
        """Initialize the strategy service."""
        logger.info("Initializing strategy service...")
        
        # Load configuration
        config = get_config()
        self.evaluation_interval_ms = config.get("services.strategy.evaluation_interval_ms", 500)
        
        # Initialize strategy registry
        self.strategy_registry = StrategyRegistry()
        await self.strategy_registry.initialize()
        
        # Initialize strategy evaluator
        self.strategy_evaluator = StrategyEvaluator(self.strategy_registry)
        await self.strategy_evaluator.initialize()
        
        # Subscribe to market data
        await self.subscribe_to_topic("market_data.ticker", self.handle_market_data)
        
        # Subscribe to control messages
        await self.subscribe_to_topic("strategy_control", self.handle_control_message)
        
        # Activate default strategies
        await self.activate_default_strategies()
        
        logger.info("Strategy service initialized successfully")
    
    async def activate_default_strategies(self):
        """Activate default strategies."""
        logger.info("Activating default strategies...")
        
        # Get list of strategies
        strategies = await self.strategy_registry.list_strategies()
        
        for strategy_info in strategies:
            strategy_id = strategy_info["id"]
            
            # Check if strategy is marked as default
            if strategy_info.get("metadata", {}).get("default", False):
                await self.activate_strategy(strategy_id)
    
    async def activate_strategy(self, strategy_id: str) -> bool:
        """
        Activate a strategy.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            bool: Success status
        """
        # Check if strategy is already active
        if strategy_id in self.active_strategies:
            logger.warning(f"Strategy already active: {strategy_id}")
            return True
        
        try:
            # Get strategy info
            strategy_info = await self.strategy_registry.get_strategy(strategy_id)
            if not strategy_info:
                logger.warning(f"Strategy not found: {strategy_id}")
                return False
            
            # Create strategy instance
            strategy = await self.strategy_evaluator.create_strategy(strategy_id)
            
            # Store strategy
            self.active_strategies[strategy_id] = {
                "strategy": strategy,
                "info": strategy_info,
                "activated_at": time.time(),
                "last_execution": None,
                "execution_count": 0
            }
            
            # Initialize strategy metrics
            self.strategy_metrics[strategy_id] = {
                "signals_generated": 0,
                "execution_time_ms": [],
                "signal_quality": []
            }
            
            # Start strategy execution task
            task = asyncio.create_task(self._strategy_execution_loop(strategy_id))
            self.strategy_execution_tasks.append(task)
            
            logger.info(f"Activated strategy: {strategy_id} ({strategy_info['name']})")
            
            return True
            
        except Exception as e:
            logger.error(f"Error activating strategy {strategy_id}: {e}")
            return False
    
    async def deactivate_strategy(self, strategy_id: str) -> bool:
        """
        Deactivate a strategy.
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            bool: Success status
        """
        # Check if strategy is active
        if strategy_id not in self.active_strategies:
            logger.warning(f"Strategy not active: {strategy_id}")
            return True
        
        try:
            # Remove strategy
            del self.active_strategies[strategy_id]
            
            logger.info(f"Deactivated strategy: {strategy_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error deactivating strategy {strategy_id}: {e}")
            return False
    
    async def _strategy_execution_loop(self, strategy_id: str):
        """
        Background task for executing a strategy.
        
        Args:
            strategy_id: Strategy ID
        """
        while self.running and strategy_id in self.active_strategies:
            try:
                # Get strategy
                strategy_entry = self.active_strategies[strategy_id]
                strategy = strategy_entry["strategy"]
                
                # Execute strategy
                start_time = time.time()
                signals = await self.strategy_evaluator.execute_strategy(strategy_id)
                execution_time = (time.time() - start_time) * 1000
                
                # Update metrics
                if strategy_id in self.strategy_metrics:
                    self.strategy_metrics[strategy_id]["execution_time_ms"].append(execution_time)
                    self.strategy_metrics[strategy_id]["signals_generated"] += len(signals)
                
                # Update strategy state
                strategy_entry["last_execution"] = time.time()
                strategy_entry["execution_count"] += 1
                
                # Publish signals
                for signal in signals:
                    await self.publish_message(
                        topic="trading_signals",
                        message={
                            "strategy_id": strategy_id,
                            "signal_id": str(uuid.uuid4()),
                            "timestamp": time.time(),
                            "signal": signal
                        }
                    )
                    
                    self.signal_count += 1
                
                # Sleep for evaluation interval
                await asyncio.sleep(self.evaluation_interval_ms / 1000)
                
            except Exception as e:
                logger.error(f"Error executing strategy {strategy_id}: {e}")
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
            
            # Update market data in strategy evaluator
            await self.strategy_evaluator.update_market_data(exchange, symbol, ticker)
            
        except Exception as e:
            logger.error(f"Error handling market data: {e}")
    
    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the strategy service.
        
        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return
            
            action = message["action"]
            
            if action == "activate_strategy":
                # Activate a strategy
                strategy_id = message.get("strategy_id")
                
                if not strategy_id:
                    logger.warning(f"Invalid activate_strategy message: {message}")
                    return
                
                await self.activate_strategy(strategy_id)
            
            elif action == "deactivate_strategy":
                # Deactivate a strategy
                strategy_id = message.get("strategy_id")
                
                if not strategy_id:
                    logger.warning(f"Invalid deactivate_strategy message: {message}")
                    return
                
                await self.deactivate_strategy(strategy_id)
            
            elif action == "update_interval":
                # Update evaluation interval
                interval_ms = message.get("interval_ms")
                
                if not interval_ms or not isinstance(interval_ms, int):
                    logger.warning(f"Invalid update_interval message: {message}")
                    return
                
                self.evaluation_interval_ms = interval_ms
                logger.info(f"Updated evaluation interval to {interval_ms} ms")
            
            else:
                logger.warning(f"Unknown control action: {action}")
                
        except Exception as e:
            logger.error(f"Error handling control message: {e}")
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up strategy service...")
        
        # Cancel strategy execution tasks
        for task in self.strategy_execution_tasks:
            task.cancel()
        
        # Clean up strategy registry
        if self.strategy_registry:
            await self.strategy_registry.cleanup()
        
        # Clean up strategy evaluator
        if self.strategy_evaluator:
            await self.strategy_evaluator.cleanup()
    
    def get_metrics(self) -> Dict:
        """
        Get service metrics.
        
        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()
        
        # Add strategy service specific metrics
        metrics.update({
            "active_strategies": len(self.active_strategies),
            "signal_count": self.signal_count,
            "evaluation_interval_ms": self.evaluation_interval_ms
        })
        
        # Add strategy-specific metrics
        strategy_metrics = {}
        for strategy_id, strategy_metric in self.strategy_metrics.items():
            strategy_name = self.active_strategies.get(strategy_id, {}).get("info", {}).get("name", strategy_id)
            
            # Calculate average execution time
            execution_times = strategy_metric["execution_time_ms"]
            avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
            
            strategy_metrics[strategy_id] = {
                "name": strategy_name,
                "signals_generated": strategy_metric["signals_generated"],
                "avg_execution_time_ms": avg_execution_time
            }
            
            # Reset execution times after reporting
            strategy_metric["execution_time_ms"] = []
        
        metrics["strategy_metrics"] = strategy_metrics
        
        return metrics


async def main():
    """Run the strategy service."""
    service = StrategyService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
