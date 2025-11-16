"""
Logger Configuration

Configures application-wide logging with loguru
"""

import sys
from pathlib import Path
from loguru import logger as loguru_logger
from .config import config


def setup_logger():
    """
    Configure application logger

    Sets up:
    - Console output with colors
    - File output with rotation
    - Appropriate log levels
    """
    # Remove default handler
    loguru_logger.remove()

    # Console handler (with colors)
    loguru_logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=config.LOG_LEVEL,
        colorize=True
    )

    # File handler (with rotation)
    log_path = Path(config.STORAGE_LOGS) / "app.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    loguru_logger.add(
        log_path,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=config.LOG_LEVEL,
        rotation="10 MB",
        retention="30 days",
        compression="zip"
    )

    return loguru_logger


# Global logger instance
logger = setup_logger()


if __name__ == "__main__":
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")
