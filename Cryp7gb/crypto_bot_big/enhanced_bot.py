#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Institutional-Grade Cryptocurrency Trading Bot

This bot implements advanced trading strategies using multiple ML models,
comprehensive risk management, and high-performance execution.
"""

import os
import sys
import time
import json
import logging
import datetime
import argparse
import numpy as np
import pandas as pd
import ccxt
from dotenv import load_dotenv
import torch

# Import custom modules
from models.model_manager import ModelManager

# Try to import feature engineering with TA-Lib first
try:
    from models.feature_engineering import (
        add_technical_indicators,
        add_talib_indicators,
        add_advanced_features,
        prepare_features_for_models
    )
    HAS_TALIB = True
except ImportError:
    # Fall back to non-TA-Lib version
    from models.feature_engineering_no_talib import (
        add_technical_indicators,
        add_custom_indicators as add_talib_indicators,
        add_advanced_features,
        prepare_features_for_models
    )
    HAS_TALIB = False
from models.risk_management import RiskManager
from models.model_downloader import ModelDownloader

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("trading_bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Suppress warnings
import warnings
warnings.filterwarnings("ignore")

class EnhancedTradingBot:
    """
    Enhanced Trading Bot with advanced ML models and risk management.
    """

    def __init__(
        self,
        exchange_id: str = "kraken",
        symbol: str = "BTC/USD",
        timeframe: str = "1m",
        config_path: str = "config.json",
        use_gpu: bool = True,
        max_position_pct: float = 0.15,  # Maximum 15% of portfolio per position
        api_key: str = None,
        api_secret: str = None
    ):
        """
        Initialize the trading bot.

        Args:
            exchange_id: Exchange ID (e.g., 'kraken')
            symbol: Trading symbol (e.g., 'BTC/USD')
            timeframe: Candlestick timeframe (e.g., '1m', '5m', '1h')
            config_path: Path to configuration file
            use_gpu: Whether to use GPU acceleration if available
            max_position_pct: Maximum position size as percentage of portfolio
            api_key: API key for exchange
            api_secret: API secret for exchange
        """
        self.exchange_id = exchange_id
        self.symbol = symbol
        self.timeframe = timeframe
        self.config_path = config_path
        self.use_gpu = use_gpu and torch.cuda.is_available()
        self.max_position_pct = max_position_pct

        # Load configuration
        self.config = self._load_config()

        # Initialize exchange
        self.exchange = self._initialize_exchange(api_key, api_secret)

        # Initialize model manager
        self.model_manager = ModelManager(config_path=config_path, use_gpu=use_gpu)

        # Initialize risk manager
        self.risk_manager = RiskManager(max_position_pct=max_position_pct)

        # Trading state
        self.is_trading = False
        self.last_update_time = 0
        self.cached_data = None
        self.trading_stats = {
            "trades_executed": 0,
            "successful_trades": 0,
            "failed_trades": 0,
            "total_profit": 0.0,
            "start_time": datetime.datetime.now(),
            "last_trade_time": None
        }

        # Performance tracking
        self.prediction_times = []
        self.execution_times = []

        logger.info(f"Initialized Enhanced Trading Bot for {symbol} on {exchange_id}")
        logger.info(f"Using GPU: {self.use_gpu}")
        logger.info(f"Max position size: {max_position_pct:.1%} of portfolio")

    def _load_config(self) -> dict:
        """
        Load configuration from file.

        Returns:
            dict: Configuration dictionary
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                logger.info(f"Configuration loaded from {self.config_path}")
                return config
            else:
                logger.warning(f"Configuration file {self.config_path} not found. Using defaults.")
                return {
                    "trading": {
                        "candle_limit": 200,
                        "update_interval": 10,  # Seconds between data updates
                        "scan_interval": 0.05,  # Seconds between trading scans
                        "trading_fee": 0.0026,  # 0.26% trading fee on Kraken
                        "min_order_size_btc": 0.00005,  # Minimum order size in BTC
                        "max_open_orders": 80,  # Maximum number of open orders allowed on Kraken
                        "confidence_threshold": 0.6  # Minimum confidence for trading
                    },
                    "risk": {
                        "max_position_pct": self.max_position_pct,
                        "max_drawdown_pct": 0.25,
                        "max_open_positions": 10,
                        "var_confidence": 0.95,
                        "var_window": 100
                    }
                }
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return {}

    def _initialize_exchange(self, api_key=None, api_secret=None):
        """
        Initialize exchange API.

        Args:
            api_key: API key for exchange
            api_secret: API secret for exchange

        Returns:
            ccxt.Exchange: Exchange instance
        """
        # Use provided API credentials or load from environment
        if not api_key or not api_secret:
            load_dotenv()
            api_key = api_key or os.getenv(f'{self.exchange_id.upper()}_API_KEY')
            api_secret = api_secret or os.getenv(f'{self.exchange_id.upper()}_API_SECRET')

        # Initialize exchange
        exchange_class = getattr(ccxt, self.exchange_id)

        if api_key and api_secret:
            exchange = exchange_class({
                'apiKey': api_key,
                'secret': api_secret,
                'enableRateLimit': True,
                'options': {'adjustForTimeDifference': True}
            })
            logger.info(f"Initialized {self.exchange_id} with API credentials")
        else:
            exchange = exchange_class({
                'enableRateLimit': True,
                'options': {'adjustForTimeDifference': True}
            })
            logger.warning(f"Initialized {self.exchange_id} without API credentials (read-only)")

        return exchange

    def fetch_market_data(self, verbose=False) -> pd.DataFrame:
        """
        Fetch market data from exchange.

        Args:
            verbose: Whether to print verbose output

        Returns:
            pd.DataFrame: Market data
        """
        current_time = time.time()
        update_interval = self.config.get("trading", {}).get("update_interval", 10)
        candle_limit = self.config.get("trading", {}).get("candle_limit", 200)

        # Only fetch new data if it's been more than update_interval seconds
        # or if we don't have any cached data
        if self.cached_data is None or (current_time - self.last_update_time) > update_interval:
            if verbose:
                logger.info(f"Fetching market data for {self.symbol}...")

            try:
                # Fetch OHLCV data
                candles = self.exchange.fetch_ohlcv(
                    symbol=self.symbol,
                    timeframe=self.timeframe,
                    limit=candle_limit
                )

                if verbose:
                    logger.info(f"Received {len(candles)} candles")

                # Create DataFrame
                df = pd.DataFrame(
                    candles,
                    columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
                )

                # Convert timestamp to datetime
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

                # Add technical indicators
                df = add_technical_indicators(df)

                # Try to add TA-Lib indicators if available
                try:
                    df = add_talib_indicators(df)
                except Exception as e:
                    if verbose:
                        logger.warning(f"Error adding TA-Lib indicators: {e}")

                # Add advanced features
                df = add_advanced_features(df)

                # Update cache
                self.cached_data = df
                self.last_update_time = current_time

            except Exception as e:
                logger.error(f"Error fetching market data: {e}")

                # If we have cached data, use it rather than failing
                if self.cached_data is None:
                    raise

                logger.warning("Using cached data instead")

        elif verbose:
            logger.info(f"Using cached data ({len(self.cached_data)} candles)")

        return self.cached_data

    def analyze_market(self, df: pd.DataFrame) -> dict:
        """
        Analyze market data and make trading decisions.

        Args:
            df: Market data DataFrame

        Returns:
            dict: Analysis results
        """
        # Prepare features for models
        features = prepare_features_for_models(df)

        # Select appropriate models based on market conditions
        selected_models = self.model_manager.select_models(df)

        # Make predictions
        start_time = time.time()
        prediction = self.model_manager.predict(features, selected_models)
        prediction_time = time.time() - start_time
        self.prediction_times.append(prediction_time)

        # Get current price
        current_price = df['close'].iloc[-1]

        # Calculate volatility
        volatility = df['close'].pct_change().std() * np.sqrt(252)  # Annualized volatility

        # Calculate position size
        position_size = self.risk_manager.calculate_position_size(
            symbol=self.symbol,
            price=current_price,
            confidence=prediction['confidence'],
            volatility=volatility
        )

        # Check risk limits
        risk_check = self.risk_manager.check_risk_limits(
            symbol=self.symbol,
            price=current_price,
            size=position_size['position_size']
        )

        # Determine trading signal
        signal = 0  # 0 = no action, 1 = buy, -1 = sell

        if prediction['signal'] == 1 and risk_check['approved']:
            signal = 1  # Buy signal
        elif self.symbol in self.risk_manager.open_positions:
            # Check if we should sell an existing position
            position = self.risk_manager.open_positions[self.symbol]
            entry_price = position['price']

            # Calculate potential profit
            profit_pct = (current_price / entry_price - 1) - self.config.get("trading", {}).get("trading_fee", 0.0026) * 2

            # Sell if profit is sufficient or if model predicts price decrease
            if profit_pct > 0.01 or prediction['signal'] == 0:
                signal = -1  # Sell signal

        return {
            "timestamp": df['timestamp'].iloc[-1],
            "current_price": current_price,
            "prediction": prediction,
            "volatility": volatility,
            "position_size": position_size,
            "risk_check": risk_check,
            "signal": signal,
            "prediction_time_ms": prediction_time * 1000
        }

    def execute_trade(self, analysis: dict) -> dict:
        """
        Execute a trade based on analysis in live mode.

        Args:
            analysis: Analysis results

        Returns:
            dict: Trade execution results
        """
        signal = analysis['signal']
        current_price = analysis['current_price']
        position_size = analysis['position_size']['position_size']

        # No action
        if signal == 0:
            return {
                "action": "none",
                "reason": "No trading signal"
            }

        start_time = time.time()

        try:
            # Buy signal
            if signal == 1:
                # Execute real buy order
                order = self.exchange.create_market_buy_order(
                    symbol=self.symbol,
                    amount=position_size
                )

                # Update risk manager
                self.risk_manager.add_position(
                    symbol=self.symbol,
                    price=current_price,
                    size=position_size
                )

                # Update trading stats
                self.trading_stats['trades_executed'] += 1
                self.trading_stats['successful_trades'] += 1
                self.trading_stats['last_trade_time'] = datetime.datetime.now()

                logger.info(f"BUY ORDER EXECUTED: {position_size} {self.symbol} @ {current_price}")
                logger.info(f"Order ID: {order['id']}")

                return {
                    "action": "buy",
                    "order": order,
                    "amount": position_size,
                    "price": current_price,
                    "value": position_size * current_price,
                    "execution_time_ms": (time.time() - start_time) * 1000
                }

            # Sell signal
            elif signal == -1:
                # Get position details
                if self.symbol not in self.risk_manager.open_positions:
                    return {
                        "action": "none",
                        "reason": "No position to sell"
                    }

                position = self.risk_manager.open_positions[self.symbol]
                position_size = position['size']

                # Execute real sell order
                order = self.exchange.create_market_sell_order(
                    symbol=self.symbol,
                    amount=position_size
                )

                # Update risk manager
                result = self.risk_manager.remove_position(
                    symbol=self.symbol,
                    price=current_price
                )

                # Update trading stats
                self.trading_stats['trades_executed'] += 1
                self.trading_stats['successful_trades'] += 1
                self.trading_stats['total_profit'] += result['profit']
                self.trading_stats['last_trade_time'] = datetime.datetime.now()

                logger.info(f"SELL ORDER EXECUTED: {position_size} {self.symbol} @ {current_price}")
                logger.info(f"Order ID: {order['id']}")
                logger.info(f"Profit: {result['profit']:.2f} ({result['profit_pct']:.2%})")

                return {
                    "action": "sell",
                    "order": order,
                    "amount": position_size,
                    "price": current_price,
                    "value": position_size * current_price,
                    "profit": result['profit'],
                    "profit_pct": result['profit_pct'],
                    "execution_time_ms": (time.time() - start_time) * 1000
                }

        except Exception as e:
            logger.error(f"Error executing trade: {e}")

            # Update trading stats
            self.trading_stats['trades_executed'] += 1
            self.trading_stats['failed_trades'] += 1

            return {
                "action": "error",
                "error": str(e),
                "execution_time_ms": (time.time() - start_time) * 1000
            }

    def update_portfolio(self):
        """Update portfolio balance and risk metrics."""
        try:
            # Fetch balance
            balance = self.exchange.fetch_balance()

            # Calculate total portfolio value in USD
            total_value = 0.0

            # Add USD balance
            usd_balance = balance.get('USD', {}).get('free', 0)
            total_value += usd_balance

            # Add value of crypto holdings
            for symbol, position in self.risk_manager.open_positions.items():
                total_value += position['value']

            # Update risk manager
            self.risk_manager.update_portfolio_balance(total_value)

            logger.info(f"Portfolio value: ${total_value:.2f}")
            logger.info(f"Current drawdown: {self.risk_manager.current_drawdown:.2%}")

        except Exception as e:
            logger.error(f"Error updating portfolio: {e}")

    def get_performance_metrics(self) -> dict:
        """
        Get performance metrics.

        Returns:
            dict: Performance metrics
        """
        # Calculate average prediction and execution times
        avg_prediction_time = np.mean(self.prediction_times) if self.prediction_times else 0
        avg_execution_time = np.mean(self.execution_times) if self.execution_times else 0

        # Calculate win rate
        win_rate = 0
        if self.trading_stats['trades_executed'] > 0:
            win_rate = self.trading_stats['successful_trades'] / self.trading_stats['trades_executed']

        # Calculate uptime
        uptime = (datetime.datetime.now() - self.trading_stats['start_time']).total_seconds()

        return {
            "trading_stats": self.trading_stats,
            "risk_metrics": self.risk_manager.get_risk_metrics(),
            "model_metrics": self.model_manager.get_metrics(),
            "performance": {
                "avg_prediction_time_ms": avg_prediction_time * 1000,
                "avg_execution_time_ms": avg_execution_time * 1000,
                "win_rate": win_rate,
                "uptime_seconds": uptime
            }
        }

    def run(self, scan_interval: float = 0.05):
        """
        Run the trading bot in live mode.

        Args:
            scan_interval: Interval between trading scans in seconds
        """
        logger.info(f"Starting Enhanced Trading Bot in LIVE mode")
        logger.info(f"Trading {self.symbol} on {self.exchange_id}")
        logger.info(f"Scanning market every {scan_interval} seconds ({1/scan_interval:.1f} times per second)")

        self.is_trading = True
        last_status_time = time.time()

        try:
            # Initial market data fetch
            df = self.fetch_market_data(verbose=True)

            # Update portfolio
            self.update_portfolio()

            # Main trading loop
            while self.is_trading:
                current_time = time.time()

                try:
                    # Fetch latest market data
                    df = self.fetch_market_data()

                    # Analyze market and make trading decisions
                    analysis = self.analyze_market(df)

                    # Execute trade if signal is present
                    if analysis['signal'] != 0:
                        result = self.execute_trade(analysis)

                        if 'execution_time_ms' in result:
                            self.execution_times.append(result['execution_time_ms'] / 1000)

                    # Print status update every 5 minutes
                    if current_time - last_status_time > 300:
                        metrics = self.get_performance_metrics()

                        logger.info("\n" + "=" * 50)
                        logger.info(f"Status update at {datetime.datetime.now()}")
                        logger.info(f"Trading {self.symbol} | LIVE mode")
                        logger.info(f"Current price: {analysis['current_price']}")
                        logger.info(f"Portfolio value: ${metrics['risk_metrics']['portfolio_balance']:.2f}")
                        logger.info(f"Current drawdown: {metrics['risk_metrics']['current_drawdown']:.2%}")
                        logger.info(f"Trades executed: {metrics['trading_stats']['trades_executed']}")
                        logger.info(f"Total profit: ${metrics['trading_stats']['total_profit']:.2f}")
                        logger.info(f"Win rate: {metrics['performance']['win_rate']:.2%}")
                        logger.info(f"Avg prediction time: {metrics['performance']['avg_prediction_time_ms']:.2f} ms")
                        logger.info(f"Avg execution time: {metrics['performance']['avg_execution_time_ms']:.2f} ms")
                        logger.info(f"Uptime: {metrics['performance']['uptime_seconds'] / 3600:.2f} hours")
                        logger.info("=" * 50 + "\n")

                        # Update portfolio
                        self.update_portfolio()

                        # Update last status time
                        last_status_time = current_time

                except Exception as e:
                    logger.error(f"Error during trading cycle: {e}")

                # Sleep for the specified interval
                time.sleep(scan_interval)

        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Error running bot: {e}")
        finally:
            self.is_trading = False
            logger.info("Bot stopped")

    def stop(self):
        """Stop the trading bot."""
        self.is_trading = False
        logger.info("Stopping bot...")


def download_models():
    """Download pre-trained models."""
    logger.info("Downloading pre-trained models...")

    downloader = ModelDownloader()
    results = downloader.download_all_models()

    # Check if all downloads were successful
    if all(results.values()):
        logger.info("All models downloaded successfully")
    else:
        logger.warning("Some models failed to download")

        # Print failed models
        failed = [model for model, success in results.items() if not success]
        logger.warning(f"Failed models: {failed}")


def main():
    """Main function."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Enhanced Cryptocurrency Trading Bot")
    parser.add_argument("--exchange", type=str, default="kraken", help="Exchange ID (default: kraken)")
    parser.add_argument("--symbol", type=str, default="BTC/USD", help="Trading symbol (default: BTC/USD)")
    parser.add_argument("--timeframe", type=str, default="1m", help="Candlestick timeframe (default: 1m)")
    parser.add_argument("--interval", type=float, default=0.05, help="Scanning interval in seconds (default: 0.05)")
    parser.add_argument("--config", type=str, default="config.json", help="Path to configuration file")
    parser.add_argument("--no-gpu", action="store_true", help="Disable GPU acceleration")
    parser.add_argument("--max-position", type=float, default=0.15, help="Maximum position size as percentage of portfolio (default: 0.15)")
    parser.add_argument("--download-models", action="store_true", help="Download pre-trained models")

    args = parser.parse_args()

    # Download models if requested
    if args.download_models:
        download_models()

    # Create and run bot
    bot = EnhancedTradingBot(
        exchange_id=args.exchange,
        symbol=args.symbol,
        timeframe=args.timeframe,
        config_path=args.config,
        use_gpu=not args.no_gpu,
        max_position_pct=args.max_position
    )

    bot.run(scan_interval=args.interval)


if __name__ == "__main__":
    main()
