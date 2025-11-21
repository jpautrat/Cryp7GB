#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Risk Manager for Institutional Crypto Trading System

This module implements risk management rules and constraints for the trading system,
including position sizing, risk limits, and drawdown protection.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Union
import uuid

import numpy as np
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskManager:
    """
    Risk manager for the trading system.
    Enforces risk rules and constraints for trading.
    """

    def __init__(
        self,
        config: Optional[Dict] = None,
        message_bus=None,
        portfolio_service_client=None
    ):
        """
        Initialize the risk manager.

        Args:
            config: Risk management configuration
            message_bus: Message bus for communication
            portfolio_service_client: Portfolio service client
        """
        self.config = config or {}
        self.message_bus = message_bus
        self.portfolio_service_client = portfolio_service_client

        # Default risk limits
        self.default_limits = {
            "max_position_size_pct": 15.0,  # Maximum position size as percentage of portfolio
            "max_drawdown_pct": 25.0,       # Maximum drawdown percentage
            "max_leverage": 1.0,            # Maximum leverage (1.0 = no leverage)
            "min_free_margin_pct": 50.0,    # Minimum free margin percentage
            "max_daily_trades": 50,         # Maximum number of trades per day
            "max_open_positions": 10,       # Maximum number of open positions
            "max_concentration_pct": 30.0,  # Maximum concentration in a single asset
            "require_human_approval": False  # Do not require human approval for trades
        }

        # Load configuration
        self.limits = {**self.default_limits, **self.config.get("limits", {})}

        # Risk state
        self.portfolio_value = 0.0
        self.open_positions = {}
        self.daily_trades = 0
        self.last_trade_reset = time.time()
        self.drawdown_high = 0.0
        self.current_drawdown_pct = 0.0

        # Trade approval queue
        self.pending_approvals = {}

        # Metrics
        self.metrics = {
            "rejected_trades": 0,
            "approved_trades": 0,
            "risk_violations": {},
            "current_exposure_pct": 0.0
        }

        logger.info("Risk manager initialized with limits: %s", self.limits)

    async def initialize(self):
        """Initialize the risk manager."""
        logger.info("Initializing risk manager...")

        # Subscribe to portfolio updates if message bus is available
        if self.message_bus:
            await self.message_bus.subscribe(
                topic="portfolio_updates",
                group_id="risk_manager",
                callback=self.handle_portfolio_update
            )

            # Subscribe to trade requests
            await self.message_bus.subscribe(
                topic="trade_requests",
                group_id="risk_manager",
                callback=self.handle_trade_request
            )

        # Get initial portfolio value
        await self.update_portfolio_state()

        logger.info("Risk manager initialized successfully")

    async def update_portfolio_state(self):
        """Update portfolio state from portfolio service."""
        try:
            if self.portfolio_service_client:
                # Get portfolio summary
                portfolio = await self.portfolio_service_client.get_portfolio_summary()

                # Update portfolio value
                self.portfolio_value = portfolio.get("total_value", 0.0)

                # Update open positions
                self.open_positions = portfolio.get("positions", {})

                # Update drawdown tracking
                if self.portfolio_value > self.drawdown_high:
                    self.drawdown_high = self.portfolio_value

                if self.drawdown_high > 0:
                    self.current_drawdown_pct = (self.drawdown_high - self.portfolio_value) / self.drawdown_high * 100.0

                # Update metrics
                total_exposure = sum(position.get("value", 0.0) for position in self.open_positions.values())
                self.metrics["current_exposure_pct"] = (total_exposure / self.portfolio_value * 100.0) if self.portfolio_value > 0 else 0.0

                logger.debug("Updated portfolio state: value=%.2f, positions=%d, drawdown=%.2f%%",
                           self.portfolio_value, len(self.open_positions), self.current_drawdown_pct)
            else:
                logger.warning("Portfolio service client not available")
        except Exception as e:
            logger.error("Error updating portfolio state: %s", e)

    async def handle_portfolio_update(self, message: Dict):
        """
        Handle portfolio update message.

        Args:
            message: Portfolio update message
        """
        try:
            # Update portfolio value
            if "total_value" in message:
                self.portfolio_value = message["total_value"]

            # Update positions if available
            if "positions" in message:
                self.open_positions = message["positions"]

            # Update drawdown tracking
            if self.portfolio_value > self.drawdown_high:
                self.drawdown_high = self.portfolio_value

            if self.drawdown_high > 0:
                self.current_drawdown_pct = (self.drawdown_high - self.portfolio_value) / self.drawdown_high * 100.0

            # Reset daily trades counter if needed
            current_time = time.time()
            if current_time - self.last_trade_reset > 86400:  # 24 hours
                self.daily_trades = 0
                self.last_trade_reset = current_time

            logger.debug("Portfolio update: value=%.2f, positions=%d, drawdown=%.2f%%",
                       self.portfolio_value, len(self.open_positions), self.current_drawdown_pct)
        except Exception as e:
            logger.error("Error handling portfolio update: %s", e)

    async def handle_trade_request(self, message: Dict):
        """
        Handle trade request message.

        Args:
            message: Trade request message
        """
        try:
            # Extract trade details
            trade_id = message.get("trade_id", str(uuid.uuid4()))
            symbol = message.get("symbol")
            side = message.get("side")
            amount = message.get("amount", 0.0)
            price = message.get("price", 0.0)

            # Check if this is a valid trade request
            if not symbol or not side or amount <= 0:
                logger.warning("Invalid trade request: %s", message)

                # Publish rejection
                if self.message_bus:
                    await self.message_bus.publish(
                        topic="trade_responses",
                        message={
                            "trade_id": trade_id,
                            "status": "rejected",
                            "reason": "Invalid trade request",
                            "timestamp": time.time()
                        }
                    )
                return

            # Check risk limits
            approval, violations = await self.check_risk_limits(symbol, side, amount, price)

            if approval:
                # Trade approved by risk manager
                self.metrics["approved_trades"] += 1

                # Auto-approve all trades that pass risk checks
                if self.message_bus:
                    await self.message_bus.publish(
                        topic="trade_responses",
                        message={
                            "trade_id": trade_id,
                            "status": "approved",
                            "symbol": symbol,
                            "side": side,
                            "amount": amount,
                            "price": price,
                            "timestamp": time.time()
                        }
                    )

                logger.info("Trade request auto-approved: %s %s %.4f %s",
                          side, amount, symbol, trade_id)
            else:
                # Trade rejected due to risk violations
                self.metrics["rejected_trades"] += 1

                # Update violation metrics
                for violation in violations:
                    if violation not in self.metrics["risk_violations"]:
                        self.metrics["risk_violations"][violation] = 0
                    self.metrics["risk_violations"][violation] += 1

                # Publish rejection
                if self.message_bus:
                    await self.message_bus.publish(
                        topic="trade_responses",
                        message={
                            "trade_id": trade_id,
                            "status": "rejected",
                            "reason": "Risk limit violations",
                            "violations": violations,
                            "timestamp": time.time()
                        }
                    )

                logger.warning("Trade request rejected due to risk violations: %s", violations)
        except Exception as e:
            logger.error("Error handling trade request: %s", e)

    async def check_risk_limits(self, symbol: str, side: str, amount: float, price: float) -> tuple:
        """
        Check if a trade complies with risk limits.

        Args:
            symbol: Trading symbol
            side: Trade side (buy/sell)
            amount: Trade amount
            price: Trade price

        Returns:
            tuple: (approval, violations)
        """
        violations = []

        # Calculate trade value
        trade_value = amount * price

        # Check if portfolio value is available
        if self.portfolio_value <= 0:
            violations.append("portfolio_value_unavailable")
            return False, violations

        # Check position size limit (15% of portfolio)
        position_size_pct = trade_value / self.portfolio_value * 100.0
        if position_size_pct > self.limits["max_position_size_pct"]:
            violations.append(f"position_size_exceeded_{self.limits['max_position_size_pct']}pct")

        # Check maximum number of open positions
        if side == "buy" and len(self.open_positions) >= self.limits["max_open_positions"]:
            violations.append(f"max_open_positions_exceeded_{self.limits['max_open_positions']}")

        # Check daily trade limit
        if self.daily_trades >= self.limits["max_daily_trades"]:
            violations.append(f"daily_trade_limit_exceeded_{self.limits['max_daily_trades']}")

        # Check drawdown limit
        if self.current_drawdown_pct >= self.limits["max_drawdown_pct"]:
            violations.append(f"max_drawdown_exceeded_{self.limits['max_drawdown_pct']}pct")

        # Check concentration limit
        if side == "buy":
            # Calculate new position value
            current_position_value = 0
            if symbol in self.open_positions:
                current_position_value = self.open_positions[symbol].get("value", 0.0)

            new_position_value = current_position_value + trade_value
            concentration_pct = new_position_value / self.portfolio_value * 100.0

            if concentration_pct > self.limits["max_concentration_pct"]:
                violations.append(f"concentration_exceeded_{self.limits['max_concentration_pct']}pct")

        # Return approval status and violations
        return len(violations) == 0, violations

    async def approve_trade(self, trade_id: str, approver: str) -> bool:
        """
        Approve a pending trade.

        Args:
            trade_id: Trade ID
            approver: Approver ID or name

        Returns:
            bool: Success status
        """
        if trade_id not in self.pending_approvals:
            logger.warning("Trade not found in pending approvals: %s", trade_id)
            return False

        trade = self.pending_approvals[trade_id]

        # Publish approval
        if self.message_bus:
            await self.message_bus.publish(
                topic="trade_responses",
                message={
                    "trade_id": trade_id,
                    "status": "approved",
                    "symbol": trade["symbol"],
                    "side": trade["side"],
                    "amount": trade["amount"],
                    "price": trade["price"],
                    "approver": approver,
                    "timestamp": time.time()
                }
            )

        # Remove from pending approvals
        del self.pending_approvals[trade_id]

        logger.info("Trade approved by %s: %s", approver, trade_id)
        return True

    async def reject_trade(self, trade_id: str, rejector: str, reason: str = "") -> bool:
        """
        Reject a pending trade.

        Args:
            trade_id: Trade ID
            rejector: Rejector ID or name
            reason: Rejection reason

        Returns:
            bool: Success status
        """
        if trade_id not in self.pending_approvals:
            logger.warning("Trade not found in pending approvals: %s", trade_id)
            return False

        trade = self.pending_approvals[trade_id]

        # Publish rejection
        if self.message_bus:
            await self.message_bus.publish(
                topic="trade_responses",
                message={
                    "trade_id": trade_id,
                    "status": "rejected",
                    "reason": reason or "Rejected by user",
                    "rejector": rejector,
                    "timestamp": time.time()
                }
            )

        # Remove from pending approvals
        del self.pending_approvals[trade_id]

        logger.info("Trade rejected by %s: %s", rejector, trade_id)
        return True

    def get_pending_approvals(self) -> Dict:
        """
        Get pending trade approvals.

        Returns:
            Dict: Pending approvals
        """
        return self.pending_approvals

    def get_metrics(self) -> Dict:
        """
        Get risk manager metrics.

        Returns:
            Dict: Risk metrics
        """
        return {
            "portfolio_value": self.portfolio_value,
            "open_positions": len(self.open_positions),
            "current_drawdown_pct": self.current_drawdown_pct,
            "daily_trades": self.daily_trades,
            "pending_approvals": len(self.pending_approvals),
            "rejected_trades": self.metrics["rejected_trades"],
            "approved_trades": self.metrics["approved_trades"],
            "risk_violations": self.metrics["risk_violations"],
            "current_exposure_pct": self.metrics["current_exposure_pct"]
        }

    async def stop(self):
        """Stop the risk manager."""
        logger.info("Stopping risk manager...")
        # Nothing to clean up
        logger.info("Risk manager stopped")
