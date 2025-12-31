"""
Logger configuration for CV Service
"""

import sys
from loguru import logger
from config.settings import settings


def setup_logger():
    """Setup loguru logger with custom configuration"""

    # Remove default logger
    logger.remove()

    # Add console logger with colors
    logger.add(
        sys.stdout,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.LOG_LEVEL
    )

    # Add file logger
    logger.add(
        settings.LOG_FILE,
        rotation="500 MB",
        retention="10 days",
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=settings.LOG_LEVEL
    )

    logger.info("Logger initialized")
    return logger
