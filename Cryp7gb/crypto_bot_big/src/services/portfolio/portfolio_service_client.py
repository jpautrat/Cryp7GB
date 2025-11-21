#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Portfolio Service Client

This module implements a client for interacting with the portfolio service.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any

import aiohttp

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PortfolioServiceClient:
    """
    Client for interacting with the portfolio service.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8503,
        timeout: int = 10
    ):
        """
        Initialize the portfolio service client.

        Args:
            host: Portfolio service host
            port: Portfolio service port
            timeout: Request timeout in seconds
        """
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.timeout = timeout
        self.session = None

    async def connect(self):
        """Connect to the portfolio service."""
        if self.session is None:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )
            logger.info(f"Connected to portfolio service at {self.base_url}")

    async def close(self):
        """Close the connection to the portfolio service."""
        if self.session:
            await self.session.close()
            self.session = None
            logger.info("Closed connection to portfolio service")

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict:
        """
        Make a request to the portfolio service.

        Args:
            method: HTTP method
            path: API path
            params: Query parameters
            data: Request data

        Returns:
            Dict: Response data
        """
        if self.session is None:
            await self.connect()

        url = f"{self.base_url}{path}"

        try:
            async with self.session.request(
                method=method,
                url=url,
                params=params,
                json=data
            ) as response:
                response_data = await response.json()

                if response.status >= 400:
                    logger.error(f"Error from portfolio service: {response_data}")
                    raise Exception(f"Portfolio service error: {response_data.get('detail', 'Unknown error')}")

                return response_data
        except asyncio.TimeoutError:
            logger.error(f"Timeout connecting to portfolio service at {url}")
            raise Exception("Portfolio service timeout")
        except Exception as e:
            logger.error(f"Error connecting to portfolio service: {e}")
            raise

    async def get_portfolio_summary(self) -> Dict:
        """
        Get portfolio summary.

        Returns:
            Dict: Portfolio summary
        """
        return await self._request(
            method="GET",
            path="/portfolio/summary"
        )

    async def get_positions(self) -> List[Dict]:
        """
        Get all positions.

        Returns:
            List[Dict]: Positions
        """
        response = await self._request(
            method="GET",
            path="/portfolio/positions"
        )
        return response.get("positions", [])

    async def get_position(self, symbol: str) -> Optional[Dict]:
        """
        Get position for a symbol.

        Args:
            symbol: Symbol

        Returns:
            Optional[Dict]: Position or None if not found
        """
        response = await self._request(
            method="GET",
            path=f"/portfolio/positions/{symbol}"
        )
        return response.get("position")

    async def get_balance(self, asset: str) -> float:
        """
        Get balance for an asset.

        Args:
            asset: Asset symbol

        Returns:
            float: Balance
        """
        response = await self._request(
            method="GET",
            path=f"/portfolio/balances/{asset}"
        )
        return response.get("balance", 0.0)

    async def get_balances(self) -> Dict[str, float]:
        """
        Get all balances.

        Returns:
            Dict[str, float]: Balances
        """
        response = await self._request(
            method="GET",
            path="/portfolio/balances"
        )
        return response.get("balances", {})

    async def get_portfolio_value(self) -> float:
        """
        Get total portfolio value.

        Returns:
            float: Portfolio value
        """
        response = await self._request(
            method="GET",
            path="/portfolio/value"
        )
        return response.get("value", 0.0)

    async def get_portfolio_history(
        self,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        interval: str = "1h"
    ) -> List[Dict]:
        """
        Get portfolio value history.

        Args:
            start_time: Start time (Unix timestamp)
            end_time: End time (Unix timestamp)
            interval: Interval (1m, 5m, 15m, 1h, 4h, 1d)

        Returns:
            List[Dict]: Portfolio history
        """
        params = {"interval": interval}
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time

        response = await self._request(
            method="GET",
            path="/portfolio/history",
            params=params
        )
        return response.get("history", [])

    async def get_performance_metrics(self) -> Dict:
        """
        Get portfolio performance metrics.

        Returns:
            Dict: Performance metrics
        """
        return await self._request(
            method="GET",
            path="/portfolio/metrics"
        )

    async def update_position(
        self,
        symbol: str,
        amount: float,
        price: float,
        side: str,
        order_id: Optional[str] = None
    ) -> Dict:
        """
        Update a position.

        Args:
            symbol: Symbol
            amount: Amount
            price: Price
            side: Side (buy/sell)
            order_id: Order ID

        Returns:
            Dict: Updated position
        """
        data = {
            "symbol": symbol,
            "amount": amount,
            "price": price,
            "side": side
        }
        if order_id:
            data["order_id"] = order_id

        return await self._request(
            method="POST",
            path="/portfolio/positions/update",
            data=data
        )
