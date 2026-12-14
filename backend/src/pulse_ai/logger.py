"""Logging setup for pulse-AI (never writes to stdout to keep MCP stdio clean)."""

from __future__ import annotations

import logging
import sys
from pathlib import Path


def configure_logger(log_file: Path | None = None, name: str = "pulse_ai") -> logging.Logger:
    """Create or return a logger that writes to stderr and optionally a file."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter("[%(asctime)s] %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(formatter)
    logger.addHandler(stderr_handler)

    if log_file is not None:
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError as exc:
            logger.warning("Could not initialize log file %s: %s", log_file, exc)

    return logger
