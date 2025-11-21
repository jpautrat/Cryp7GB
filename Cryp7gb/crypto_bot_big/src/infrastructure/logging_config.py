"""
Centralized Logging Configuration for Institutional Crypto Trading System

This module provides a standardized logging configuration for all microservices
in the trading system. It ensures consistent log formatting, log levels, and
log destinations across the entire system.
"""

import os
import sys
import logging
import logging.handlers
from datetime import datetime
from typing import Dict, Optional, List, Union

# Default log format
DEFAULT_LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - [%(service_name)s] - %(message)s'

# Default log level
DEFAULT_LOG_LEVEL = logging.INFO

class ServiceAdapter(logging.LoggerAdapter):
    """
    Logger adapter that adds service information to log records.
    """
    
    def process(self, msg, kwargs):
        """
        Process the log record by adding service context.
        """
        if 'extra' not in kwargs:
            kwargs['extra'] = {}
        if 'service_name' not in kwargs['extra']:
            kwargs['extra']['service_name'] = self.extra.get('service_name', 'unknown')
        return msg, kwargs

def configure_logging(
    service_name: str,
    log_level: Union[int, str] = DEFAULT_LOG_LEVEL,
    log_format: str = DEFAULT_LOG_FORMAT,
    log_file: Optional[str] = None,
    log_to_console: bool = True,
    log_to_file: bool = True,
    log_dir: str = 'logs',
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5,
    propagate: bool = False
) -> logging.LoggerAdapter:
    """
    Configure logging for a microservice.
    
    Args:
        service_name: Name of the service
        log_level: Logging level (default: INFO)
        log_format: Log message format
        log_file: Log file name (default: {service_name}_{date}.log)
        log_to_console: Whether to log to console
        log_to_file: Whether to log to file
        log_dir: Directory for log files
        max_bytes: Maximum log file size before rotation
        backup_count: Number of backup log files to keep
        propagate: Whether to propagate logs to parent loggers
        
    Returns:
        logging.LoggerAdapter: Configured logger adapter
    """
    # Create logger
    logger = logging.getLogger(service_name)
    logger.setLevel(log_level)
    logger.propagate = propagate
    
    # Clear existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create formatters
    formatter = logging.Formatter(log_format)
    
    # Add console handler if requested
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # Add file handler if requested
    if log_to_file:
        # Create log directory if it doesn't exist
        os.makedirs(log_dir, exist_ok=True)
        
        # Generate log file name if not provided
        if log_file is None:
            date_str = datetime.now().strftime("%Y%m%d")
            log_file = f"{service_name}_{date_str}.log"
        
        # Create rotating file handler
        file_path = os.path.join(log_dir, log_file)
        file_handler = logging.handlers.RotatingFileHandler(
            file_path,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Create and return logger adapter with service context
    adapter = ServiceAdapter(
        logger,
        {'service_name': service_name}
    )
    
    return adapter

def get_logger(
    name: str,
    service_name: Optional[str] = None
) -> logging.LoggerAdapter:
    """
    Get a logger with service context.
    
    Args:
        name: Logger name
        service_name: Service name (optional)
        
    Returns:
        logging.LoggerAdapter: Logger adapter with service context
    """
    logger = logging.getLogger(name)
    
    # If service_name is not provided, try to extract it from the name
    if service_name is None:
        parts = name.split('.')
        if len(parts) > 1:
            service_name = parts[0]
        else:
            service_name = name
    
    return ServiceAdapter(
        logger,
        {'service_name': service_name}
    )
