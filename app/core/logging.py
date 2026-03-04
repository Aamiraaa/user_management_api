"""
Logging configuration for the application.
Provides structured logging with appropriate severity levels.
"""
import logging
import sys
from typing import Optional

from app.core.config import get_settings


def setup_logging(log_level: Optional[str] = None) -> logging.Logger:
    """
    Configure and return the application logger.
    
    Args:
        log_level: Optional override for log level
        
    Returns:
        Configured logger instance
    """
    settings = get_settings()
    level = log_level or settings.LOG_LEVEL
    
    # Create logger
    logger = logging.getLogger("user_management_api")
    logger.setLevel(getattr(logging, level.upper()))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper()))
    
    # Formatter
    formatter = logging.Formatter(settings.LOG_FORMAT)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str = "user_management_api") -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Logger name, typically __name__ of the calling module
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)
