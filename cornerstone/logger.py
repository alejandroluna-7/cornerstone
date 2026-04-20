"""Centralized logging configuration for Cornerstone."""

from __future__ import annotations

import logging
import sys
from pathlib import Path


def setup_logging(project_root: Path | None = None) -> None:
    """Configure logging to file and console."""
    root = project_root or Path.cwd()
    log_dir = root / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "cornerstone.log"

    # Define log format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    # Console handler (standard UX)
    console_handler = logging.StreamHandler(sys.stdout)
    # Simple format for console to match current UX
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    console_handler.setLevel(logging.INFO)

    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a logger instance for the given name."""
    return logging.getLogger(name)
