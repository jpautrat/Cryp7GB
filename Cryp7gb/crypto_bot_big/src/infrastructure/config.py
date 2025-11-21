"""
Configuration Management for Institutional Crypto Trading System

This module provides utilities for loading, validating, and accessing configuration.
It supports loading from JSON files, environment variables, and command-line arguments.
"""

import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Union
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConfigurationManager:
    """
    Configuration manager for the trading system.
    Provides methods for loading, validating, and accessing configuration.
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        env_prefix: str = "TRADING_",
        default_config: Optional[Dict] = None
    ):
        """
        Initialize the configuration manager.
        
        Args:
            config_path: Path to configuration file
            env_prefix: Prefix for environment variables
            default_config: Default configuration values
        """
        self.config_path = config_path
        self.env_prefix = env_prefix
        self.default_config = default_config or {}
        
        # Initialize configuration
        self.config = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file, environment variables, and defaults."""
        # Start with default configuration
        self.config = self.default_config.copy()
        
        # Load from file if specified
        if self.config_path:
            self._load_from_file()
        
        # Override with environment variables
        self._load_from_env()
        
        # Log configuration summary
        logger.info(f"Loaded configuration with {len(self.config)} settings")
    
    def _load_from_file(self):
        """Load configuration from file."""
        if not os.path.exists(self.config_path):
            logger.warning(f"Configuration file not found: {self.config_path}")
            return
        
        try:
            file_ext = os.path.splitext(self.config_path)[1].lower()
            
            if file_ext == '.json':
                with open(self.config_path, 'r') as f:
                    file_config = json.load(f)
            elif file_ext in ['.yaml', '.yml']:
                with open(self.config_path, 'r') as f:
                    file_config = yaml.safe_load(f)
            else:
                logger.warning(f"Unsupported configuration file format: {file_ext}")
                return
            
            # Update configuration with file values
            self._update_config(file_config)
            logger.info(f"Loaded configuration from {self.config_path}")
            
        except Exception as e:
            logger.error(f"Error loading configuration from file: {e}")
    
    def _load_from_env(self):
        """Load configuration from environment variables."""
        env_config = {}
        
        for key, value in os.environ.items():
            # Check if the environment variable has the correct prefix
            if key.startswith(self.env_prefix):
                # Remove prefix and convert to lowercase
                config_key = key[len(self.env_prefix):].lower()
                
                # Handle nested keys (e.g., TRADING_DATABASE_URL)
                if '_' in config_key:
                    parts = config_key.split('_')
                    current = env_config
                    for part in parts[:-1]:
                        if part not in current:
                            current[part] = {}
                        current = current[part]
                    
                    # Try to parse as JSON for complex types
                    try:
                        current[parts[-1]] = json.loads(value)
                    except json.JSONDecodeError:
                        current[parts[-1]] = value
                else:
                    # Try to parse as JSON for complex types
                    try:
                        env_config[config_key] = json.loads(value)
                    except json.JSONDecodeError:
                        env_config[config_key] = value
        
        # Update configuration with environment values
        self._update_config(env_config)
    
    def _update_config(self, new_config: Dict, target: Optional[Dict] = None, path: str = ""):
        """
        Recursively update configuration with new values.
        
        Args:
            new_config: New configuration values
            target: Target configuration to update (defaults to self.config)
            path: Current path in the configuration (for logging)
        """
        if target is None:
            target = self.config
        
        for key, value in new_config.items():
            current_path = f"{path}.{key}" if path else key
            
            if isinstance(value, dict) and key in target and isinstance(target[key], dict):
                # Recursively update nested dictionaries
                self._update_config(value, target[key], current_path)
            else:
                # Update value
                target[key] = value
                logger.debug(f"Set configuration {current_path} = {value}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        if '.' in key:
            # Handle nested keys (e.g., "database.url")
            parts = key.split('.')
            current = self.config
            
            for part in parts:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    return default
            
            return current
        else:
            # Simple key
            return self.config.get(key, default)
    
    def set(self, key: str, value: Any):
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (supports dot notation for nested keys)
            value: Configuration value
        """
        if '.' in key:
            # Handle nested keys (e.g., "database.url")
            parts = key.split('.')
            current = self.config
            
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            
            current[parts[-1]] = value
            logger.debug(f"Set configuration {key} = {value}")
        else:
            # Simple key
            self.config[key] = value
            logger.debug(f"Set configuration {key} = {value}")
    
    def get_section(self, section: str) -> Dict:
        """
        Get a configuration section.
        
        Args:
            section: Section name
            
        Returns:
            Configuration section as a dictionary
        """
        return self.config.get(section, {})
    
    def validate_required(self, required_keys: List[str]) -> bool:
        """
        Validate that required configuration keys are present.
        
        Args:
            required_keys: List of required configuration keys
            
        Returns:
            True if all required keys are present, False otherwise
        """
        missing_keys = []
        
        for key in required_keys:
            if self.get(key) is None:
                missing_keys.append(key)
        
        if missing_keys:
            logger.error(f"Missing required configuration keys: {', '.join(missing_keys)}")
            return False
        
        return True
    
    def save_to_file(self, file_path: Optional[str] = None):
        """
        Save configuration to a file.
        
        Args:
            file_path: Path to save configuration to (defaults to self.config_path)
        """
        file_path = file_path or self.config_path
        
        if not file_path:
            logger.warning("No file path specified for saving configuration")
            return
        
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.json':
                with open(file_path, 'w') as f:
                    json.dump(self.config, f, indent=2)
            elif file_ext in ['.yaml', '.yml']:
                with open(file_path, 'w') as f:
                    yaml.dump(self.config, f)
            else:
                logger.warning(f"Unsupported configuration file format: {file_ext}")
                return
            
            logger.info(f"Saved configuration to {file_path}")
            
        except Exception as e:
            logger.error(f"Error saving configuration to file: {e}")
    
    def __getitem__(self, key: str) -> Any:
        """
        Get a configuration value by key using dictionary syntax.
        
        Args:
            key: Configuration key
            
        Returns:
            Configuration value
            
        Raises:
            KeyError: If key not found
        """
        value = self.get(key)
        if value is None:
            raise KeyError(f"Configuration key not found: {key}")
        return value
    
    def __setitem__(self, key: str, value: Any):
        """
        Set a configuration value using dictionary syntax.
        
        Args:
            key: Configuration key
            value: Configuration value
        """
        self.set(key, value)
    
    def __contains__(self, key: str) -> bool:
        """
        Check if a configuration key exists.
        
        Args:
            key: Configuration key
            
        Returns:
            True if key exists, False otherwise
        """
        return self.get(key) is not None
    
    def __str__(self) -> str:
        """
        Get a string representation of the configuration.
        
        Returns:
            String representation
        """
        return json.dumps(self.config, indent=2)


# Default configuration
DEFAULT_CONFIG = {
    "system": {
        "max_threads": 16,
        "gpu_enabled": True,
        "gpu_memory_limit": 6144,
        "log_level": "INFO"
    },
    "trading": {
        "exchanges": ["kraken"],
        "trading_pairs": {
            "kraken": [
                "BTC/USD",
                "ETH/USD",
                "XRP/USD",
                "ADA/USD",
                "DOT/USD",
                "SOL/USD",
                "DOGE/USD",
                "MATIC/USD"
            ]
        },
        "default_leverage": 1,
        "max_leverage": 3,
        "min_order_size": {
            "BTC": 0.0001,
            "ETH": 0.01,
            "default": 0.1
        },
        "timeframes": [
            "1m",
            "5m",
            "15m",
            "1h",
            "4h",
            "1d"
        ]
    },
    "risk": {
        "portfolio_stop_loss": 0.15,
        "position_stop_loss": 0.05,
        "max_correlation": 0.7,
        "volatility_threshold": 0.05,
        "max_exposure": 0.8,
        "min_liquidity": 1000000
    },
    "ml": {
        "model_update_interval": 3600,
        "training_window": 30,
        "batch_size": 64,
        "prediction_horizons": [1, 5, 15, 60],
        "confidence_threshold": 0.75
    },
    "services": {
        "registry": {
            "host": "localhost",
            "port": 8500
        },
        "message_bus": {
            "bootstrap_servers": "localhost:9092",
            "topics": {
                "market_data": 16,
                "trading_signals": 8,
                "orders": 8,
                "executions": 8,
                "risk_events": 4,
                "system_metrics": 4
            }
        },
        "market_data": {
            "host": "localhost",
            "port": 8501,
            "cache_size": 1000,
            "update_interval_ms": 100
        },
        "strategy": {
            "host": "localhost",
            "port": 8502,
            "evaluation_interval_ms": 500
        },
        "execution": {
            "host": "localhost",
            "port": 8503,
            "max_open_orders": 100
        },
        "risk": {
            "host": "localhost",
            "port": 8504,
            "update_interval_ms": 1000
        },
        "portfolio": {
            "host": "localhost",
            "port": 8505,
            "update_interval_ms": 1000
        },
        "model": {
            "host": "localhost",
            "port": 8506,
            "batch_size": 64,
            "update_interval_s": 3600
        },
        "feature": {
            "host": "localhost",
            "port": 8507,
            "cache_size": 1000
        },
        "api_gateway": {
            "host": "localhost",
            "port": 8508,
            "rate_limit": 1000
        },
        "web": {
            "host": "localhost",
            "port": 8509
        },
        "monitor": {
            "host": "localhost",
            "port": 8510,
            "update_interval_ms": 5000
        }
    },
    "databases": {
        "time_series": {
            "url": "http://localhost:8086",
            "token": "your-token-here",
            "org": "trading-system",
            "bucket": "market_data"
        },
        "relational": {
            "url": "postgresql://trading:trading123@localhost:5432/tradingdb",
            "pool_size": 10,
            "max_overflow": 20
        },
        "cache": {
            "url": "redis://localhost:6379/0",
            "ttl": 3600
        }
    }
}

# Global configuration instance
config_manager = ConfigurationManager(
    config_path="config.json",
    env_prefix="TRADING_",
    default_config=DEFAULT_CONFIG
)

def get_config() -> ConfigurationManager:
    """
    Get the global configuration manager instance.
    
    Returns:
        ConfigurationManager: Global configuration manager
    """
    return config_manager

def load_config(config_path: Optional[str] = None) -> Dict:
    """
    Load configuration from file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Dict: Configuration dictionary
    """
    if config_path:
        config_manager.config_path = config_path
        config_manager.load_config()
    
    return config_manager.config
