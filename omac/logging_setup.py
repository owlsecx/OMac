from __future__ import annotations

import logging
import sys

from .colours import C, color

def _build_logger(verbose: bool) -> logging.Logger:
    logger = logging.getLogger("omac")
    if verbose and not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter(
            "  " + color("%(asctime)s", C.DIM) + "  %(message)s",
            datefmt="%H:%M:%S"
        ))
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.CRITICAL)
    return logger


# ───────────────────────────────────────────────────────────────────────────────
# UTILITY HELPERS
