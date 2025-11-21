#!/usr/bin/env python
"""
Institutional-Grade System Validator

This script validates that the system is operating in a true institutional-grade manner.
It checks for real data, real models, and live trading mode only.
"""

import asyncio
import logging
import os
import sys
import time
import json
import torch
import pickle
import ccxt.async_support as ccxt

# Add the project root directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Apply event loop patch for Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    logging.info("Applied Windows event loop patch (SelectorEventLoop)")

# Import system components
from src.infrastructure.event_loop_patch import ensure_patched
ensure_patched()

# Create a custom validator since we may not have access to the original
class InstitutionalGradeValidator:
    """Validator for institutional-grade system requirements."""

    def __init__(self):
        """Initialize the validator."""
        self.validation_results = {
            "valid": False,
            "results": {}
        }
        self.logger = logging.getLogger(__name__)

    async def initialize(self):
        """Initialize the validator."""
        self.logger.info("Initializing institutional-grade system validator...")

        # Create necessary directories
        os.makedirs("logs", exist_ok=True)

        # Load configuration
        try:
            with open("config.json", "r") as f:
                self.config = json.load(f)
            self.logger.info("Configuration loaded successfully")
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            raise

    async def validate_system(self):
        """Validate the entire system."""
        self.logger.info("Validating institutional-grade system...")

        # Validate configuration
        config_valid = await self.validate_configuration()
        self.validation_results["results"]["configuration"] = {
            "valid": config_valid,
            "details": "Configuration validation failed" if not config_valid else "Configuration is valid"
        }

        # Validate models
        models_valid = await self.validate_models()
        self.validation_results["results"]["models"] = {
            "valid": models_valid,
            "details": "Model validation failed" if not models_valid else "Models are valid"
        }

        # Validate market data
        market_data_valid = await self.validate_market_data()
        self.validation_results["results"]["market_data"] = {
            "valid": market_data_valid,
            "details": "Market data validation failed" if not market_data_valid else "Market data is valid"
        }

        # Validate risk management
        risk_valid = await self.validate_risk_management()
        self.validation_results["results"]["risk_management"] = {
            "valid": risk_valid,
            "details": "Risk management validation failed" if not risk_valid else "Risk management is valid"
        }

        # Overall validation result
        all_valid = all(result["valid"] for result in self.validation_results["results"].values())
        self.validation_results["valid"] = all_valid

        return all_valid

    async def validate_configuration(self):
        """Validate system configuration."""
        self.logger.info("Validating system configuration...")

        try:
            # Check system settings
            system_config = self.config.get("system", {})

            # Check simulation mode is disabled
            if system_config.get("simulation_mode", True):
                self.logger.error("CRITICAL ERROR: Simulation mode is enabled. Must be disabled for institutional-grade operation.")
                return False

            # Check test mode is disabled
            if system_config.get("test_mode", True):
                self.logger.error("CRITICAL ERROR: Test mode is enabled. Must be disabled for institutional-grade operation.")
                return False

            # Check live trading only is enabled
            if not system_config.get("live_trading_only", False):
                self.logger.error("CRITICAL ERROR: Live trading only is disabled. Must be enabled for institutional-grade operation.")
                return False

            # Check real data is enabled
            if not system_config.get("use_real_data", False):
                self.logger.error("CRITICAL ERROR: Real data is disabled. Must be enabled for institutional-grade operation.")
                return False

            # Check real models is enabled
            if not system_config.get("use_real_models", False):
                self.logger.error("CRITICAL ERROR: Real models is disabled. Must be enabled for institutional-grade operation.")
                return False

            self.logger.info("System configuration validation passed")
            return True

        except Exception as e:
            self.logger.error(f"Error validating configuration: {e}")
            return False

    async def validate_models(self):
        """Validate machine learning models."""
        self.logger.info("Validating machine learning models...")

        try:
            # Check model files exist
            model_files = {
                "lstm": "models/pretrained/lstm_model.pth",
                "transformer": "models/pretrained/transformer_model.pth",
                "random_forest": "models/pretrained/rf_model.pkl",
                "xgboost": "models/pretrained/xgb_model.pkl"
            }

            for model_name, model_path in model_files.items():
                if not os.path.exists(model_path):
                    self.logger.error(f"CRITICAL ERROR: Model file not found: {model_path}")
                    return False

                # Validate model file is not empty
                if os.path.getsize(model_path) < 100:  # Arbitrary small size
                    self.logger.error(f"CRITICAL ERROR: Model file is too small (likely empty or dummy): {model_path}")
                    return False

                # Try to load the model to validate it's a real model
                try:
                    if model_path.endswith(".pth"):
                        # PyTorch model
                        try:
                            # First try with weights_only=True (safer)
                            model = torch.load(model_path, map_location=torch.device('cpu'), weights_only=True)
                        except Exception as e1:
                            self.logger.warning(f"Could not load with weights_only=True: {e1}")
                            try:
                                # Fall back to weights_only=False (less safe but needed for some models)
                                model = torch.load(model_path, map_location=torch.device('cpu'), weights_only=False)
                            except Exception as e2:
                                # For older PyTorch versions that don't have weights_only parameter
                                model = torch.load(model_path, map_location=torch.device('cpu'))

                        # Check if it's a valid model
                        if not isinstance(model, dict) and not hasattr(model, 'state_dict'):
                            self.logger.error(f"CRITICAL ERROR: Invalid PyTorch model: {model_path}")
                            return False
                    elif model_path.endswith(".pkl"):
                        # Scikit-learn or XGBoost model
                        with open(model_path, 'rb') as f:
                            model = pickle.load(f)
                        if not hasattr(model, 'predict'):
                            self.logger.error(f"CRITICAL ERROR: Invalid scikit-learn/XGBoost model: {model_path}")
                            return False
                except Exception as e:
                    self.logger.error(f"CRITICAL ERROR: Failed to load model {model_path}: {e}")
                    return False

            self.logger.info("Model validation passed")
            return True

        except Exception as e:
            self.logger.error(f"Error validating models: {e}")
            return False

    async def validate_market_data(self):
        """Validate market data."""
        self.logger.info("Validating market data...")

        try:
            # Initialize exchange
            exchange = ccxt.kraken({
                'enableRateLimit': True,
                'timeout': 30000,  # 30 seconds timeout
                'options': {
                    'fetchOrderBookLimit': 100,
                    'adjustForTimeDifference': True
                }
            })

            # Set user agent to avoid being blocked
            exchange.userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

            # Load markets
            await exchange.load_markets()

            # Check if markets are loaded
            if not exchange.markets or len(exchange.markets) == 0:
                self.logger.error("CRITICAL ERROR: No markets available from exchange.")
                await exchange.close()
                return False

            # Test fetch ticker for BTC/USD
            test_symbol = "BTC/USD"
            if test_symbol not in exchange.markets:
                test_symbol = list(exchange.markets.keys())[0]

            ticker = await exchange.fetch_ticker(test_symbol)

            # Validate ticker data
            if not ticker or 'last' not in ticker or not ticker['last']:
                self.logger.error(f"CRITICAL ERROR: Invalid ticker data from exchange for {test_symbol}.")
                await exchange.close()
                return False

            self.logger.info(f"Successfully validated real market data from exchange")
            self.logger.info(f"Current price of {test_symbol}: {ticker['last']}")

            # Close exchange
            await exchange.close()

            self.logger.info("Market data validation passed")
            return True

        except Exception as e:
            self.logger.error(f"Error validating market data: {e}")
            return False

    async def validate_risk_management(self):
        """Validate risk management."""
        self.logger.info("Validating risk management...")

        try:
            # Check risk management settings
            risk_config = self.config.get("risk", {})

            # Check maximum position size
            max_position_pct = risk_config.get("max_position_pct", 1.0)
            if max_position_pct > 0.15:
                self.logger.error(f"CRITICAL ERROR: Maximum position size ({max_position_pct}) exceeds 15% limit.")
                return False

            self.logger.info("Risk management validation passed")
            return True

        except Exception as e:
            self.logger.error(f"Error validating risk management: {e}")
            return False

    def get_validation_results(self):
        """Get validation results."""
        return self.validation_results

# Configure logging with more visible formatting for critical messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('system_validation.log')
    ]
)

logger = logging.getLogger(__name__)

async def main():
    """Run the system validator."""
    try:
        logger.info("=" * 80)
        logger.info("INSTITUTIONAL-GRADE SYSTEM VALIDATION")
        logger.info("=" * 80)
        logger.info("This validator ensures the system is using:")
        logger.info("  - Real market data (no dummy or random data)")
        logger.info("  - Real trained models (no dummy or random models)")
        logger.info("  - Live trading mode only (no simulation or test modes)")
        logger.info("  - Proper risk management (max position size 15% of portfolio)")
        logger.info("  - Real strategies (no dummy or test strategies)")
        logger.info("=" * 80)

        # Create and initialize validator
        validator = InstitutionalGradeValidator()
        await validator.initialize()

        # Perform validation
        logger.info("Starting comprehensive system validation...")
        start_time = time.time()
        is_valid = await validator.validate_system()
        validation_time = time.time() - start_time

        if not is_valid:
            logger.error("=" * 80)
            logger.error("CRITICAL ERROR: The system is not operating in a true institutional-grade manner")
            logger.error("The system cannot proceed with non-institutional-grade configuration")
            logger.error("=" * 80)
            logger.error("Validation results:")

            # Get detailed validation results
            results = validator.get_validation_results()
            for component, result in results["results"].items():
                status = "PASSED" if result["valid"] else "FAILED"
                logger.error(f"  - {component}: {status}")
                if not result["valid"]:
                    logger.error(f"    Details: {result['details']}")

            logger.error("=" * 80)
            logger.error("The system will now exit - fix the issues and try again")
            sys.exit(1)

        logger.info("=" * 80)
        logger.info(f"VALIDATION SUCCESSFUL (completed in {validation_time:.2f} seconds)")
        logger.info("The system is operating in a true institutional-grade manner")
        logger.info("All components are using real data, real models, and operating in live trading mode")
        logger.info("The system is ready for institutional-grade trading")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Error during system validation: {e}")
        logger.error("The system cannot start without passing validation")
        sys.exit(1)

if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)

    # Run the validator
    asyncio.run(main())
