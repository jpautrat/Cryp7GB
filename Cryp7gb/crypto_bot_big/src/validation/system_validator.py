"""
System Validator for Institutional-Grade Crypto Trading System

This module validates that the system is using real data, real models, and is not in simulation mode.
It performs a series of checks to ensure the system is operating in a true institutional-grade manner.
"""

import os
import sys
import json
import logging
import asyncio
import hashlib
from typing import Dict, List, Optional, Tuple

import torch
import numpy as np
import pandas as pd
import aiohttp

from src.infrastructure.config import get_config
from src.services.registry.service_registry import ServiceRegistryClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SystemValidator:
    """
    Validator for ensuring the system is operating in a true institutional-grade manner.
    Checks for real data, real models, and live trading mode.
    """

    def __init__(self):
        """Initialize the system validator."""
        self.config = get_config()
        self.registry_client = None
        self.validation_results = {}
        self.is_valid = False

    async def initialize(self):
        """Initialize the validator."""
        try:
            logger.info("Initializing system validator...")

            # Initialize registry client
            self.registry_client = ServiceRegistryClient(
                registry_host=self.config.get("registry.host", "localhost"),
                registry_port=self.config.get("registry.port", 8500),
                service_name="system_validator"
            )

            logger.info("System validator initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing system validator: {e}")
            raise

    async def validate_system(self) -> bool:
        """
        Validate the entire system.

        Returns:
            bool: True if the system is valid, False otherwise
        """
        try:
            logger.info("Validating system for institutional-grade requirements...")

            # Validate configuration
            config_valid = await self.validate_configuration()
            self.validation_results["configuration"] = {
                "valid": config_valid,
                "details": "Configuration is set for institutional-grade live trading" if config_valid else "Configuration is not set for institutional-grade live trading"
            }

            # Validate market data service
            market_data_valid = await self.validate_market_data_service()
            self.validation_results["market_data"] = {
                "valid": market_data_valid,
                "details": "Market data service is using real data" if market_data_valid else "Market data service is not using real data"
            }

            # Validate model service
            model_valid = await self.validate_model_service()
            self.validation_results["model"] = {
                "valid": model_valid,
                "details": "Model service is using real models" if model_valid else "Model service is not using real models"
            }

            # Validate execution service
            execution_valid = await self.validate_execution_service()
            self.validation_results["execution"] = {
                "valid": execution_valid,
                "details": "Execution service is in live trading mode" if execution_valid else "Execution service is not in live trading mode"
            }

            # Validate risk service
            risk_valid = await self.validate_risk_service()
            self.validation_results["risk"] = {
                "valid": risk_valid,
                "details": "Risk service is properly configured" if risk_valid else "Risk service is not properly configured"
            }

            # Validate strategy service
            strategy_valid = await self.validate_strategy_service()
            self.validation_results["strategy"] = {
                "valid": strategy_valid,
                "details": "Strategy service is using real strategies" if strategy_valid else "Strategy service is not using real strategies"
            }

            # Validate portfolio service
            portfolio_valid = await self.validate_portfolio_service()
            self.validation_results["portfolio"] = {
                "valid": portfolio_valid,
                "details": "Portfolio service is properly configured" if portfolio_valid else "Portfolio service is not properly configured"
            }

            # Validate data integrity across services
            data_integrity_valid = await self.validate_data_integrity()
            self.validation_results["data_integrity"] = {
                "valid": data_integrity_valid,
                "details": "Data integrity is maintained across services" if data_integrity_valid else "Data integrity issues detected across services"
            }

            # Overall validation result
            self.is_valid = all([
                config_valid,
                market_data_valid,
                model_valid,
                execution_valid,
                risk_valid,
                strategy_valid,
                portfolio_valid,
                data_integrity_valid
            ])

            if self.is_valid:
                logger.info("VALIDATION SUCCESSFUL: The system is operating in a true institutional-grade manner")
                logger.info("All components are using real data, real models, and operating in live trading mode")
            else:
                logger.error("CRITICAL VALIDATION FAILURE: The system is NOT operating in a true institutional-grade manner")
                logger.error("One or more components are not configured for institutional-grade operation")
                logger.error(f"Detailed validation results: {json.dumps(self.validation_results, indent=2)}")
                logger.error("The system cannot proceed in a non-institutional-grade configuration")

            return self.is_valid

        except Exception as e:
            logger.error(f"Error validating system: {e}")
            self.is_valid = False
            return False

    async def validate_configuration(self) -> bool:
        """
        Validate the system configuration.

        Returns:
            bool: True if the configuration is valid, False otherwise
        """
        try:
            # Check if simulation mode is disabled
            simulation_mode = self.config.get("system.simulation_mode", False)
            if simulation_mode:
                logger.error("Simulation mode is enabled")
                return False

            # Check if test mode is disabled
            test_mode = self.config.get("system.test_mode", False)
            if test_mode:
                logger.error("Test mode is enabled")
                return False

            # Check if real data is enabled
            use_real_data = self.config.get("system.use_real_data", True)
            if not use_real_data:
                logger.error("Real data is disabled")
                return False

            # Check if real models are enabled
            use_real_models = self.config.get("system.use_real_models", True)
            if not use_real_models:
                logger.error("Real models are disabled")
                return False

            # Check if model validation is enabled
            validate_models = self.config.get("system.validate_models", True)
            if not validate_models:
                logger.error("Model validation is disabled")
                return False

            # Check if live trading is enabled
            live_trading_only = self.config.get("system.live_trading_only", True)
            if not live_trading_only:
                logger.error("Live trading only is disabled")
                return False

            logger.info("Configuration validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating configuration: {e}")
            return False

    async def validate_market_data_service(self) -> bool:
        """
        Validate the market data service.

        Returns:
            bool: True if the market data service is valid, False otherwise
        """
        try:
            # Discover market data service
            services = await self.registry_client.discover("market_data")
            if not services:
                logger.error("Market data service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if market data service is using real data
            async with aiohttp.ClientSession() as session:
                # Check ticker endpoint
                async with session.get(f"{url}/market-data/ticker?exchange=kraken&symbol=BTC/USD") as response:
                    if response.status != 200:
                        logger.error(f"Error getting ticker data: {response.status}")
                        return False

                    ticker_data = await response.json()
                    if not ticker_data or "last" not in ticker_data:
                        logger.error("Invalid ticker data")
                        return False

                    # Check if price is reasonable (not dummy data)
                    price = float(ticker_data.get("last", 0))
                    if price < 1000 or price > 1000000:  # BTC price should be in a reasonable range
                        logger.error(f"Unreasonable BTC price: {price}")
                        return False

            logger.info("Market data service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating market data service: {e}")
            return False

    async def validate_model_service(self) -> bool:
        """
        Validate the model service.

        Returns:
            bool: True if the model service is valid, False otherwise
        """
        try:
            # Discover model service
            services = await self.registry_client.discover("model")
            if not services:
                logger.error("Model service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if model service is using real models
            async with aiohttp.ClientSession() as session:
                # Check models endpoint
                async with session.get(f"{url}/models/list") as response:
                    if response.status != 200:
                        logger.error(f"Error getting models: {response.status}")
                        return False

                    models_data = await response.json()
                    if not models_data or "models" not in models_data:
                        logger.error("Invalid models data")
                        return False

                    # Check if there are models
                    models = models_data.get("models", [])
                    if not models:
                        logger.error("No models found")
                        return False

                    # Check if models are validated
                    for model in models:
                        if not model.get("validated", False):
                            logger.error(f"Model {model.get('name')} is not validated")
                            return False

            logger.info("Model service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating model service: {e}")
            return False

    async def validate_execution_service(self) -> bool:
        """
        Validate the execution service.

        Returns:
            bool: True if the execution service is valid, False otherwise
        """
        try:
            # Discover execution service
            services = await self.registry_client.discover("execution")
            if not services:
                logger.error("Execution service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if execution service is in live trading mode
            async with aiohttp.ClientSession() as session:
                # Check status endpoint
                async with session.get(f"{url}/execution/status") as response:
                    if response.status != 200:
                        logger.error(f"Error getting execution status: {response.status}")
                        return False

                    status_data = await response.json()
                    if not status_data:
                        logger.error("Invalid execution status data")
                        return False

                    # Check if simulation mode is disabled
                    simulation_mode = status_data.get("simulation_mode", True)
                    if simulation_mode:
                        logger.error("Execution service is in simulation mode")
                        return False

            logger.info("Execution service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating execution service: {e}")
            return False

    async def validate_risk_service(self) -> bool:
        """
        Validate the risk service.

        Returns:
            bool: True if the risk service is valid, False otherwise
        """
        try:
            # Discover risk service
            services = await self.registry_client.discover("risk")
            if not services:
                logger.error("Risk service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if risk service is properly configured
            async with aiohttp.ClientSession() as session:
                # Check limits endpoint
                async with session.get(f"{url}/risk/limits") as response:
                    if response.status != 200:
                        logger.error(f"Error getting risk limits: {response.status}")
                        return False

                    limits_data = await response.json()
                    if not limits_data:
                        logger.error("Invalid risk limits data")
                        return False

                    # Check if position size limit is set to 15%
                    max_position_pct = limits_data.get("max_position_pct", 0)
                    if max_position_pct != 0.15:
                        logger.error(f"Max position size is not 15%: {max_position_pct}")
                        return False

                    # Check if drawdown limit is set to 25%
                    max_drawdown_pct = limits_data.get("max_drawdown_pct", 0)
                    if max_drawdown_pct != 0.25:
                        logger.error(f"Max drawdown is not 25%: {max_drawdown_pct}")
                        return False

            logger.info("Risk service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating risk service: {e}")
            return False

    async def validate_strategy_service(self) -> bool:
        """
        Validate the strategy service.

        Returns:
            bool: True if the strategy service is valid, False otherwise
        """
        try:
            # Discover strategy service
            services = await self.registry_client.discover("strategy")
            if not services:
                logger.error("Strategy service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if strategy service is using real strategies
            async with aiohttp.ClientSession() as session:
                # Check strategies endpoint
                async with session.get(f"{url}/strategies/list") as response:
                    if response.status != 200:
                        logger.error(f"Error getting strategies: {response.status}")
                        return False

                    strategies_data = await response.json()
                    if not strategies_data or "strategies" not in strategies_data:
                        logger.error("Invalid strategies data")
                        return False

                    # Check if there are strategies
                    strategies = strategies_data.get("strategies", [])
                    if not strategies:
                        logger.error("No strategies found")
                        return False

                    # Check if strategies are real (not dummy)
                    for strategy in strategies:
                        if strategy.get("type", "").lower() in ["dummy", "random", "test"]:
                            logger.error(f"Strategy {strategy.get('name')} is not a real strategy")
                            return False

            logger.info("Strategy service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating strategy service: {e}")
            return False

    async def validate_portfolio_service(self) -> bool:
        """
        Validate the portfolio service.

        Returns:
            bool: True if the portfolio service is valid, False otherwise
        """
        try:
            # Discover portfolio service
            services = await self.registry_client.discover("portfolio")
            if not services:
                logger.error("Portfolio service not found")
                return False

            # Get service URL
            service = services[0]
            url = f"http://{service['host']}:{service['port']}"

            # Check if portfolio service is properly configured
            async with aiohttp.ClientSession() as session:
                # Check status endpoint
                async with session.get(f"{url}/portfolio/status") as response:
                    if response.status != 200:
                        logger.error(f"Error getting portfolio status: {response.status}")
                        return False

                    status_data = await response.json()
                    if not status_data:
                        logger.error("Invalid portfolio status data")
                        return False

                    # Check if using real portfolio data
                    using_real_data = status_data.get("using_real_data", False)
                    if not using_real_data:
                        logger.error("Portfolio service is not using real data")
                        return False

            logger.info("Portfolio service validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating portfolio service: {e}")
            return False

    async def validate_data_integrity(self) -> bool:
        """
        Validate data integrity across services.

        Returns:
            bool: True if data integrity is maintained, False otherwise
        """
        try:
            # Check data consistency between market data and model services
            market_data_valid = await self._check_market_data_model_consistency()
            if not market_data_valid:
                logger.error("Data inconsistency between market data and model services")
                return False

            # Check data consistency between portfolio and risk services
            portfolio_risk_valid = await self._check_portfolio_risk_consistency()
            if not portfolio_risk_valid:
                logger.error("Data inconsistency between portfolio and risk services")
                return False

            logger.info("Data integrity validation successful")
            return True

        except Exception as e:
            logger.error(f"Error validating data integrity: {e}")
            return False

    async def _check_market_data_model_consistency(self) -> bool:
        """
        Check data consistency between market data and model services.

        Returns:
            bool: True if data is consistent, False otherwise
        """
        try:
            # Get market data service
            market_data_services = await self.registry_client.discover("market_data")
            if not market_data_services:
                logger.error("Market data service not found")
                return False

            # Get model service
            model_services = await self.registry_client.discover("model")
            if not model_services:
                logger.error("Model service not found")
                return False

            # Get URLs
            market_data_url = f"http://{market_data_services[0]['host']}:{market_data_services[0]['port']}"
            model_url = f"http://{model_services[0]['host']}:{model_services[0]['port']}"

            # Check data consistency
            async with aiohttp.ClientSession() as session:
                # Get market data timestamp
                async with session.get(f"{market_data_url}/market-data/status") as response:
                    if response.status != 200:
                        logger.error(f"Error getting market data status: {response.status}")
                        return False

                    market_data_status = await response.json()
                    market_data_timestamp = market_data_status.get("last_update_timestamp", 0)

                # Get model service timestamp
                async with session.get(f"{model_url}/models/status") as response:
                    if response.status != 200:
                        logger.error(f"Error getting model status: {response.status}")
                        return False

                    model_status = await response.json()
                    model_timestamp = model_status.get("last_data_timestamp", 0)

                # Check if timestamps are reasonably close (within 5 minutes)
                if abs(market_data_timestamp - model_timestamp) > 300:
                    logger.error(f"Market data and model timestamps are too far apart: {market_data_timestamp} vs {model_timestamp}")
                    return False

            return True

        except Exception as e:
            logger.error(f"Error checking market data and model consistency: {e}")
            return False

    async def _check_portfolio_risk_consistency(self) -> bool:
        """
        Check data consistency between portfolio and risk services.

        Returns:
            bool: True if data is consistent, False otherwise
        """
        try:
            # Get portfolio service
            portfolio_services = await self.registry_client.discover("portfolio")
            if not portfolio_services:
                logger.error("Portfolio service not found")
                return False

            # Get risk service
            risk_services = await self.registry_client.discover("risk")
            if not risk_services:
                logger.error("Risk service not found")
                return False

            # Get URLs
            portfolio_url = f"http://{portfolio_services[0]['host']}:{portfolio_services[0]['port']}"
            risk_url = f"http://{risk_services[0]['host']}:{risk_services[0]['port']}"

            # Check data consistency
            async with aiohttp.ClientSession() as session:
                # Get portfolio value
                async with session.get(f"{portfolio_url}/portfolio/value") as response:
                    if response.status != 200:
                        logger.error(f"Error getting portfolio value: {response.status}")
                        return False

                    portfolio_data = await response.json()
                    portfolio_value = portfolio_data.get("total_value", 0)

                # Get risk service portfolio value
                async with session.get(f"{risk_url}/risk/portfolio") as response:
                    if response.status != 200:
                        logger.error(f"Error getting risk portfolio: {response.status}")
                        return False

                    risk_data = await response.json()
                    risk_portfolio_value = risk_data.get("portfolio_value", 0)

                # Check if values are reasonably close (within 1%)
                if abs(portfolio_value - risk_portfolio_value) / max(portfolio_value, risk_portfolio_value) > 0.01:
                    logger.error(f"Portfolio and risk portfolio values are too different: {portfolio_value} vs {risk_portfolio_value}")
                    return False

            return True

        except Exception as e:
            logger.error(f"Error checking portfolio and risk consistency: {e}")
            return False

    def get_validation_results(self) -> Dict:
        """
        Get the validation results.

        Returns:
            Dict: Validation results
        """
        return {
            "is_valid": self.is_valid,
            "results": self.validation_results
        }


async def main():
    """Run the system validator."""
    try:
        logger.info("Starting institutional-grade system validation...")
        logger.info("This validator ensures the system is using real data, real models, and operating in live trading mode only")

        validator = SystemValidator()
        await validator.initialize()

        # Perform validation
        is_valid = await validator.validate_system()

        if not is_valid:
            logger.error("=" * 80)
            logger.error("CRITICAL ERROR: The system is not operating in a true institutional-grade manner")
            logger.error("This system requires:")
            logger.error("  - Real market data (no dummy or random data)")
            logger.error("  - Real trained models (no dummy or random models)")
            logger.error("  - Live trading mode only (no simulation or test modes)")
            logger.error("  - Proper risk management (max position size 15% of portfolio)")
            logger.error("  - Real strategies (no dummy or test strategies)")
            logger.error("=" * 80)
            logger.error("The system will now exit - fix the issues and try again")
            sys.exit(1)

        logger.info("=" * 80)
        logger.info("VALIDATION SUCCESSFUL: The system is operating in a true institutional-grade manner")
        logger.info("All components are using real data, real models, and operating in live trading mode")
        logger.info("The system is ready for institutional-grade trading")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Error during system validation: {e}")
        logger.error("The system cannot start without passing validation")
        sys.exit(1)


if __name__ == "__main__":
    # Set up logging with more visible formatting for critical messages
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('system_validation.log')
        ]
    )

    # Run the validator
    asyncio.run(main())
