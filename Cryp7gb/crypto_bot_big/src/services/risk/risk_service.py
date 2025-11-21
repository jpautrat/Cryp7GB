"""
Risk Service for Institutional Crypto Trading System

This module implements a microservice for risk management and monitoring with
advanced features including market regime detection, correlation-based position sizing,
drawdown protection, circuit breakers, and multi-timeframe risk analysis.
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
from src.services.risk.risk_calculator import RiskCalculator
from src.services.risk.risk_limits import RiskLimits
from src.services.risk.risk_events import RiskEventManager
from src.services.risk.market_regime import MarketRegimeDetector, MarketRegime
from src.services.risk.correlation_manager import CorrelationManager
from src.services.risk.drawdown_protection import DrawdownProtection, CircuitBreakerState
from src.services.risk.multi_timeframe_risk import MultiTimeframeRisk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskService(Microservice):
    """
    Risk service for institutional-grade risk management and monitoring.

    Features:
    - Advanced risk metrics calculation
    - Market regime detection
    - Correlation-based position sizing
    - Drawdown protection and circuit breakers
    - Multi-timeframe risk analysis
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8504,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the risk service.

        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="risk",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )

        # Risk state
        self.risk_calculator = None
        self.risk_limits = None
        self.risk_event_manager = None
        self.portfolio_state = {}
        self.market_state = {}
        self.risk_metrics = {}

        # Advanced risk components
        self.market_regime_detector = None
        self.correlation_manager = None
        self.drawdown_protection = None
        self.multi_timeframe_risk = None

        # Risk settings
        self.update_interval_ms = 1000

        # Background tasks
        self.risk_calculation_task = None

        # Set up API routes
        self.setup_api_routes()

    def setup_api_routes(self):
        """Set up API routes for the risk service."""
        router = APIRouter(prefix="/risk", tags=["Risk"])

        @router.get("/metrics")
        async def get_risk_metrics():
            """Get current risk metrics."""
            return self.risk_metrics

        @router.get("/limits")
        async def get_risk_limits():
            """Get current risk limits."""
            return await self.risk_limits.get_limits()

        @router.post("/limits")
        async def update_risk_limits(limits: Dict = Body(...)):
            """
            Update risk limits.

            Args:
                limits: Risk limits
            """
            try:
                await self.risk_limits.update_limits(limits)
                return {"message": "Risk limits updated successfully"}

            except Exception as e:
                logger.error(f"Error updating risk limits: {e}")
                raise HTTPException(status_code=500, detail=f"Error updating risk limits: {str(e)}")

        @router.get("/events")
        async def get_risk_events(
            event_type: Optional[str] = Query(None, description="Filter by event type"),
            severity: Optional[str] = Query(None, description="Filter by severity"),
            limit: int = Query(100, description="Number of events to return")
        ):
            """Get risk events."""
            events = await self.risk_event_manager.get_events(
                event_type=event_type,
                severity=severity,
                limit=limit
            )
            return {"events": events}

        @router.post("/check")
        async def check_risk(order: Dict = Body(...)):
            """
            Check if an order passes risk checks.

            Args:
                order: Order details
            """
            try:
                result = await self.check_order_risk(order)
                return result

            except Exception as e:
                logger.error(f"Error checking order risk: {e}")
                raise HTTPException(status_code=500, detail=f"Error checking order risk: {str(e)}")

        # Advanced risk management endpoints
        @router.get("/market-regime/{symbol}")
        async def get_market_regime(symbol: str):
            """
            Get current market regime for a symbol.

            Args:
                symbol: Trading symbol
            """
            try:
                regime = await self.market_regime_detector.get_regime(symbol)
                return {
                    "symbol": symbol,
                    "regime": regime.value if hasattr(regime, "value") else str(regime),
                    "timestamp": time.time()
                }

            except Exception as e:
                logger.error(f"Error getting market regime: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting market regime: {str(e)}")

        @router.get("/correlation/{symbol}")
        async def get_correlation(symbol: str):
            """
            Get correlation data for a symbol.

            Args:
                symbol: Trading symbol
            """
            try:
                # Get correlation matrix
                correlation_matrix = await self.correlation_manager.get_correlation_matrix()

                # Get cluster for this symbol
                cluster = await self.correlation_manager.get_cluster(symbol)

                return {
                    "symbol": symbol,
                    "cluster": cluster,
                    "correlation_matrix": correlation_matrix,
                    "timestamp": time.time()
                }

            except Exception as e:
                logger.error(f"Error getting correlation data: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting correlation data: {str(e)}")

        @router.get("/drawdown")
        async def get_drawdown_status():
            """Get current drawdown status and circuit breaker state."""
            try:
                circuit_breaker_state = await self.drawdown_protection.get_circuit_breaker_state()
                drawdown_metrics = await self.drawdown_protection.get_drawdown_metrics()

                return {
                    "circuit_breaker": circuit_breaker_state,
                    "metrics": drawdown_metrics,
                    "timestamp": time.time()
                }

            except Exception as e:
                logger.error(f"Error getting drawdown status: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting drawdown status: {str(e)}")

        @router.get("/multi-timeframe/{symbol}")
        async def get_multi_timeframe_risk(symbol: str):
            """
            Get multi-timeframe risk metrics for a symbol.

            Args:
                symbol: Trading symbol
            """
            try:
                metrics = await self.multi_timeframe_risk.get_risk_metrics(symbol)
                aggregated = await self.multi_timeframe_risk.get_aggregated_risk(symbol)

                return {
                    "symbol": symbol,
                    "metrics": metrics,
                    "aggregated": aggregated,
                    "timestamp": time.time()
                }

            except Exception as e:
                logger.error(f"Error getting multi-timeframe risk: {e}")
                raise HTTPException(status_code=500, detail=f"Error getting multi-timeframe risk: {str(e)}")

        # Add router to app
        self.app.include_router(router)

    async def initialize(self):
        """Initialize the risk service."""
        logger.info("Initializing risk service...")

        # Load configuration
        config = get_config()
        self.update_interval_ms = config.get("services.risk.update_interval_ms", 1000)

        # Ensure we're in live trading mode only - no simulation or test modes allowed
        if config.get("system.simulation_mode", False) or config.get("system.test_mode", False):
            raise ValueError("CRITICAL ERROR: Simulation and test modes are not allowed in this institutional-grade system. Only live trading with real data is supported.")

        # Initialize basic risk components
        self.risk_calculator = RiskCalculator()
        self.risk_limits = RiskLimits()
        self.risk_event_manager = RiskEventManager()

        # Initialize advanced risk components
        self.market_regime_detector = MarketRegimeDetector(
            lookback_window=config.get("risk.market_regime.lookback_window", 100),
            volatility_window=config.get("risk.market_regime.volatility_window", 20),
            trend_window=config.get("risk.market_regime.trend_window", 50),
            extreme_vol_percentile=config.get("risk.market_regime.extreme_vol_percentile", 0.95),
            breakout_threshold=config.get("risk.market_regime.breakout_threshold", 2.0),
            update_interval_ms=self.update_interval_ms
        )

        self.correlation_manager = CorrelationManager(
            lookback_window=config.get("risk.correlation.lookback_window", 100),
            correlation_threshold=config.get("risk.correlation.threshold", 0.7),
            max_cluster_exposure=config.get("risk.correlation.max_cluster_exposure", 0.3),
            update_interval_ms=self.update_interval_ms,
            use_gpu=config.get("system.gpu_enabled", True)
        )

        self.drawdown_protection = DrawdownProtection(
            max_drawdown_pct=config.get("risk.drawdown.max_drawdown_pct", 0.25),
            warning_drawdown_pct=config.get("risk.drawdown.warning_drawdown_pct", 0.15),
            cooldown_period_s=config.get("risk.drawdown.cooldown_period_s", 3600),
            recovery_threshold_pct=config.get("risk.drawdown.recovery_threshold_pct", 0.05),
            position_scale_factor=config.get("risk.drawdown.position_scale_factor", 0.5),
            update_interval_ms=self.update_interval_ms
        )

        self.multi_timeframe_risk = MultiTimeframeRisk(
            timeframes=config.get("risk.timeframes", ["1m", "5m", "15m", "1h", "4h", "1d"]),
            var_confidence=config.get("risk.var_confidence", 0.95),
            es_confidence=config.get("risk.es_confidence", 0.95),
            max_lookback_bars=config.get("risk.max_lookback_bars", 500),
            update_interval_ms=self.update_interval_ms
        )

        # Initialize all risk components
        await self.risk_calculator.initialize()
        await self.risk_limits.initialize()
        await self.risk_event_manager.initialize()
        await self.market_regime_detector.initialize()
        await self.correlation_manager.initialize()
        await self.drawdown_protection.initialize()
        await self.multi_timeframe_risk.initialize()

        # Start risk calculation task
        self.risk_calculation_task = asyncio.create_task(self._risk_calculation_loop())

        # Subscribe to portfolio updates
        await self.subscribe_to_topic("portfolio_updates", self.handle_portfolio_update)

        # Subscribe to market data
        await self.subscribe_to_topic("market_data.ticker", self.handle_market_data)

        # Subscribe to order executions
        await self.subscribe_to_topic("order_executions", self.handle_order_execution)

        # Subscribe to control messages
        await self.subscribe_to_topic("risk_control", self.handle_control_message)

        logger.info("Risk service initialized successfully")

    async def _risk_calculation_loop(self):
        """Periodically calculate risk metrics."""
        while self.running:
            try:
                # Calculate basic risk metrics
                self.risk_metrics = await self.risk_calculator.calculate_risk_metrics(
                    portfolio_state=self.portfolio_state,
                    market_state=self.market_state
                )

                # Update advanced risk components with latest data
                await self._update_advanced_risk_components()

                # Enhance risk metrics with advanced components
                await self._enhance_risk_metrics()

                # Check risk limits
                limit_breaches = await self.risk_limits.check_limits(self.risk_metrics)

                # Check circuit breakers
                circuit_breaker_state = await self.drawdown_protection.get_circuit_breaker_state()
                if circuit_breaker_state["state"] == CircuitBreakerState.TRIGGERED.value:
                    # Create circuit breaker event
                    await self.risk_event_manager.create_event(
                        event_type="circuit_breaker_triggered",
                        severity="critical",
                        details=circuit_breaker_state
                    )

                    # Publish circuit breaker event
                    await self.publish_message(
                        topic="risk_events",
                        message={
                            "event_type": "circuit_breaker_triggered",
                            "severity": "critical",
                            "timestamp": time.time(),
                            "details": circuit_breaker_state
                        }
                    )

                # Handle limit breaches
                if limit_breaches:
                    for breach in limit_breaches:
                        # Create risk event
                        await self.risk_event_manager.create_event(
                            event_type="limit_breach",
                            severity="high",
                            details={
                                "limit": breach["limit"],
                                "value": breach["value"],
                                "threshold": breach["threshold"]
                            }
                        )

                        # Publish risk event
                        await self.publish_message(
                            topic="risk_events",
                            message={
                                "event_type": "limit_breach",
                                "severity": "high",
                                "timestamp": time.time(),
                                "details": {
                                    "limit": breach["limit"],
                                    "value": breach["value"],
                                    "threshold": breach["threshold"]
                                }
                            }
                        )

                # Sleep for update interval
                await asyncio.sleep(self.update_interval_ms / 1000)

            except Exception as e:
                logger.error(f"Error in risk calculation: {e}")
                await asyncio.sleep(1)  # Longer sleep on error

    async def _update_advanced_risk_components(self):
        """Update advanced risk components with latest data."""
        try:
            # Update portfolio value in drawdown protection
            portfolio_value = self.portfolio_state.get("total_value", 0)
            if portfolio_value > 0:
                await self.drawdown_protection.update_portfolio_value(portfolio_value)

            # Update market data in all components
            for key, data in self.market_state.items():
                exchange = data.get("exchange")
                symbol = data.get("symbol")
                ticker = data.get("ticker")

                if not ticker:
                    continue

                # Extract price and volume
                price = ticker.get("last", 0)
                volume = ticker.get("volume", 0)

                if price <= 0:
                    continue

                # Update market regime detector
                await self.market_regime_detector.update_market_data(
                    symbol=symbol,
                    price=price,
                    volume=volume
                )

                # Update drawdown protection
                await self.drawdown_protection.update_price(
                    symbol=symbol,
                    price=price
                )

                # Update multi-timeframe risk
                if "ohlcv" in data:
                    ohlcv = data["ohlcv"]
                    for timeframe, candle in ohlcv.items():
                        await self.multi_timeframe_risk.update_ohlcv(
                            symbol=symbol,
                            timeframe=timeframe,
                            ohlcv=candle
                        )

            # Update correlation manager with returns data
            for symbol, metrics in self.risk_metrics.get("positions", {}).items():
                if "returns" in metrics:
                    await self.correlation_manager.update_returns(
                        symbol=symbol,
                        returns=metrics["returns"]
                    )

        except Exception as e:
            logger.error(f"Error updating advanced risk components: {e}")

    async def _enhance_risk_metrics(self):
        """Enhance risk metrics with data from advanced components."""
        try:
            # Add market regime data
            market_regimes = {}
            for symbol in self.risk_metrics.get("positions", {}):
                regime = await self.market_regime_detector.get_regime(symbol)
                market_regimes[symbol] = regime.value

            self.risk_metrics["market_regimes"] = market_regimes

            # Add correlation data
            correlation_matrix = await self.correlation_manager.get_correlation_matrix()
            asset_clusters = await self.correlation_manager.get_asset_clusters()

            self.risk_metrics["correlations"] = {
                "matrix": correlation_matrix,
                "clusters": asset_clusters
            }

            # Add drawdown protection data
            circuit_breaker_state = await self.drawdown_protection.get_circuit_breaker_state()
            drawdown_metrics = await self.drawdown_protection.get_drawdown_metrics()

            self.risk_metrics["drawdown"] = {
                "circuit_breaker": circuit_breaker_state,
                "metrics": drawdown_metrics
            }

            # Add multi-timeframe risk data
            multi_timeframe_metrics = {}
            for symbol in self.risk_metrics.get("positions", {}):
                multi_timeframe_metrics[symbol] = await self.multi_timeframe_risk.get_risk_metrics(symbol)

            self.risk_metrics["multi_timeframe"] = multi_timeframe_metrics

            # Add position scaling based on drawdown
            position_scaling = await self.drawdown_protection.get_position_scaling()
            self.risk_metrics["position_scaling"] = position_scaling

        except Exception as e:
            logger.error(f"Error enhancing risk metrics: {e}")

    async def handle_portfolio_update(self, message: Dict):
        """
        Handle portfolio update messages.

        Args:
            message: Portfolio update message
        """
        try:
            # Extract portfolio data
            portfolio = message.get("portfolio")

            if not portfolio:
                logger.warning(f"Invalid portfolio update message: {message}")
                return

            # Update portfolio state
            self.portfolio_state = portfolio

        except Exception as e:
            logger.error(f"Error handling portfolio update: {e}")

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

            # Update market state
            key = f"{exchange}:{symbol}"
            self.market_state[key] = {
                "exchange": exchange,
                "symbol": symbol,
                "ticker": ticker,
                "timestamp": time.time()
            }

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

            if not order_id or not exchange or not symbol or not side or not amount:
                logger.warning(f"Invalid order execution message: {message}")
                return

            # Check order risk
            risk_result = await self.check_order_risk({
                "exchange": exchange,
                "symbol": symbol,
                "side": side,
                "amount": amount
            })

            # Handle risk check result
            if not risk_result["approved"]:
                # Create risk event
                await self.risk_event_manager.create_event(
                    event_type="order_risk_violation",
                    severity="high",
                    details={
                        "order_id": order_id,
                        "exchange": exchange,
                        "symbol": symbol,
                        "side": side,
                        "amount": amount,
                        "reason": risk_result["reason"]
                    }
                )

                # Publish risk event
                await self.publish_message(
                    topic="risk_events",
                    message={
                        "event_type": "order_risk_violation",
                        "severity": "high",
                        "timestamp": time.time(),
                        "details": {
                            "order_id": order_id,
                            "exchange": exchange,
                            "symbol": symbol,
                            "side": side,
                            "amount": amount,
                            "reason": risk_result["reason"]
                        }
                    }
                )

        except Exception as e:
            logger.error(f"Error handling order execution: {e}")

    async def check_order_risk(self, order: Dict) -> Dict:
        """
        Check if an order passes risk checks using advanced risk management.

        Args:
            order: Order details
                - exchange: Exchange name
                - symbol: Trading pair symbol
                - side: Order side (buy, sell)
                - amount: Order amount

        Returns:
            Dict: Risk check result
        """
        try:
            # Extract order details
            exchange = order.get("exchange")
            symbol = order.get("symbol")
            side = order.get("side")
            amount = order.get("amount")

            # Validate parameters
            if not exchange or not symbol or not side or not amount:
                return {
                    "approved": False,
                    "reason": "Missing required parameters"
                }

            # Check circuit breaker state
            circuit_breaker_state = await self.drawdown_protection.get_circuit_breaker_state()
            if circuit_breaker_state["state"] in [CircuitBreakerState.TRIGGERED.value, CircuitBreakerState.COOLDOWN.value]:
                return {
                    "approved": False,
                    "reason": f"Circuit breaker active: {circuit_breaker_state['state']} - {circuit_breaker_state['triggered_reason']}"
                }

            # Apply position scaling based on drawdown
            position_scaling = await self.drawdown_protection.get_position_scaling()
            if position_scaling < 1.0:
                # Scale down position size
                scaled_amount = amount * position_scaling
                if scaled_amount < amount:
                    logger.info(f"Scaling down order amount due to drawdown: {amount} -> {scaled_amount} (scaling: {position_scaling:.2f})")
                    amount = scaled_amount

            # Check position limits
            position_limit = await self.risk_limits.get_limit("position_limit", symbol)

            # Get current position
            current_position = 0
            current_positions = {}
            for position in self.portfolio_state.get("positions", []):
                if position["symbol"] == symbol:
                    current_position = position["amount"]

                # Store all positions for correlation check
                current_positions[position["symbol"]] = position["value"]

            # Calculate new position
            new_position = current_position
            if side == "buy":
                new_position += amount
            else:
                new_position -= amount

            # Check if new position exceeds limit
            if abs(new_position) > position_limit:
                return {
                    "approved": False,
                    "reason": f"Position limit exceeded: {abs(new_position)} > {position_limit}"
                }

            # Check market regime
            market_regime = await self.market_regime_detector.get_regime(symbol)
            if market_regime == MarketRegime.EXTREME_VOLATILITY:
                return {
                    "approved": False,
                    "reason": f"Extreme market volatility detected for {symbol}"
                }

            # Adjust position size based on market regime
            if market_regime in [MarketRegime.RANGING_HIGH_VOL, MarketRegime.BREAKOUT, MarketRegime.BREAKDOWN]:
                # Reduce position size in volatile regimes
                regime_scaling = 0.7  # 70% of normal size
                scaled_amount = amount * regime_scaling
                if scaled_amount < amount:
                    logger.info(f"Scaling down order amount due to market regime {market_regime.value}: {amount} -> {scaled_amount}")
                    amount = scaled_amount

            # Check correlation-based position sizing
            symbol_price = 0
            key = f"{exchange}:{symbol}"
            if key in self.market_state:
                symbol_price = self.market_state[key]["ticker"]["last"]

            # Calculate position value
            position_value = amount * symbol_price

            # Get base position size as percentage of portfolio
            portfolio_value = self.portfolio_state.get("total_value", 0)
            if portfolio_value > 0:
                base_position_pct = position_value / portfolio_value

                # Calculate correlation-adjusted position size
                adjusted_position_pct = await self.correlation_manager.calculate_position_size(
                    symbol=symbol,
                    base_size=base_position_pct,
                    portfolio_positions=current_positions
                )

                # Apply correlation adjustment
                if adjusted_position_pct < base_position_pct:
                    adjusted_amount = (adjusted_position_pct * portfolio_value) / symbol_price
                    logger.info(f"Adjusting position size due to correlation: {amount} -> {adjusted_amount}")
                    amount = adjusted_amount

            # Check order size limits
            order_size_limit = await self.risk_limits.get_limit("order_size_limit", symbol)
            if amount > order_size_limit:
                return {
                    "approved": False,
                    "reason": f"Order size limit exceeded: {amount} > {order_size_limit}"
                }

            # Check portfolio exposure
            portfolio_exposure_limit = await self.risk_limits.get_limit("portfolio_exposure_limit")

            # Calculate current exposure
            current_exposure = 0
            for position in self.portfolio_state.get("positions", []):
                current_exposure += abs(position["value"])

            # Calculate new exposure
            new_exposure = current_exposure + amount * symbol_price

            # Check if new exposure exceeds limit
            if portfolio_value > 0 and new_exposure / portfolio_value > portfolio_exposure_limit:
                return {
                    "approved": False,
                    "reason": f"Portfolio exposure limit exceeded: {new_exposure / portfolio_value:.2f} > {portfolio_exposure_limit}"
                }

            # Check multi-timeframe risk metrics
            multi_timeframe_metrics = await self.multi_timeframe_risk.get_aggregated_risk(symbol)
            if multi_timeframe_metrics:
                # Check volatility across timeframes
                volatility = multi_timeframe_metrics.get("volatility", 0)
                volatility_limit = await self.risk_limits.get_limit("volatility_limit", symbol)

                if volatility > volatility_limit:
                    return {
                        "approved": False,
                        "reason": f"Multi-timeframe volatility exceeded limit: {volatility:.4f} > {volatility_limit:.4f}"
                    }

            # All checks passed
            return {
                "approved": True,
                "message": "Order approved",
                "adjusted_amount": amount,
                "market_regime": market_regime.value if hasattr(market_regime, "value") else str(market_regime),
                "position_scaling": position_scaling
            }

        except Exception as e:
            logger.error(f"Error checking order risk: {e}")
            return {
                "approved": False,
                "reason": f"Error checking order risk: {str(e)}"
            }

    async def handle_control_message(self, message: Dict):
        """
        Handle control messages for the risk service.

        Args:
            message: Control message
        """
        try:
            if "action" not in message:
                logger.warning(f"Received control message without action: {message}")
                return

            action = message["action"]

            if action == "update_limits":
                # Update risk limits
                limits = message.get("limits")

                if not limits:
                    logger.warning(f"Invalid update_limits message: {message}")
                    return

                await self.risk_limits.update_limits(limits)
                logger.info(f"Updated risk limits: {limits}")

            elif action == "update_interval":
                # Update risk calculation interval
                interval_ms = message.get("interval_ms")

                if not interval_ms or not isinstance(interval_ms, int):
                    logger.warning(f"Invalid update_interval message: {message}")
                    return

                self.update_interval_ms = interval_ms
                logger.info(f"Updated risk calculation interval to {interval_ms} ms")

            else:
                logger.warning(f"Unknown control action: {action}")

        except Exception as e:
            logger.error(f"Error handling control message: {e}")

    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up risk service...")

        # Cancel risk calculation task
        if self.risk_calculation_task:
            self.risk_calculation_task.cancel()
            try:
                await self.risk_calculation_task
            except asyncio.CancelledError:
                pass

        # Clean up basic risk components
        if self.risk_calculator:
            await self.risk_calculator.cleanup()

        if self.risk_limits:
            await self.risk_limits.cleanup()

        if self.risk_event_manager:
            await self.risk_event_manager.cleanup()

        # Clean up advanced risk components
        if self.market_regime_detector:
            await self.market_regime_detector.cleanup()

        if self.correlation_manager:
            await self.correlation_manager.cleanup()

        if self.drawdown_protection:
            await self.drawdown_protection.cleanup()

        if self.multi_timeframe_risk:
            await self.multi_timeframe_risk.cleanup()

    def get_metrics(self) -> Dict:
        """
        Get service metrics.

        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()

        # Add risk service specific metrics
        metrics.update({
            "update_interval_ms": self.update_interval_ms
        })

        # Add risk metrics
        metrics.update(self.risk_metrics)

        return metrics


async def main():
    """Run the risk service."""
    service = RiskService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
