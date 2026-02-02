import logging
from typing import Optional
from datetime import datetime


def get_logger(name: str) -> logging.Logger:
    """Get a structured logger"""
    return logging.getLogger(name)


def setup_logging():
    """Setup structured logging for the application"""
    logging.basicConfig(
        level=logging.INFO,
        format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}',
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
