from __future__ import annotations

import sys

# ───────────────────────────────────────────────────────────────────────────────
# TERMINAL COLORS & STYLING
# ───────────────────────────────────────────────────────────────────────────────
class C:
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BOLD    = "\033[1m"
    RESET   = "\033[0m"
    MAGENTA = "\033[95m"
    BLUE    = "\033[94m"
    DIM     = "\033[2m"
    ORANGE  = "\033[38;5;214m"
    PINK    = "\033[38;5;205m"
    TEAL    = "\033[38;5;37m"
    GRAY    = "\033[38;5;244m"
    ITALIC  = "\033[3m"
    UNDER   = "\033[4m"
    BLINK   = "\033[5m"
    INVERT  = "\033[7m"

    # True-color gradients
    @staticmethod
    def rgb(r: int, g: int, b: int) -> str:
        return f"\033[38;2;{r};{g};{b}m"

    @staticmethod
    def bg_rgb(r: int, g: int, b: int) -> str:
        return f"\033[48;2;{r};{g};{b}m"


_NO_COLOR: bool = False


def set_no_color(value: bool) -> None:
    """Disable all ANSI colour output at runtime (used by --no-color)."""
    global _NO_COLOR
    _NO_COLOR = bool(value)


def no_color() -> bool:
    """Current colour-disabled state (kept live across modules)."""
    return _NO_COLOR


def color(text: str, *styles: str) -> str:
    if _NO_COLOR:
        return str(text)
    return "".join(styles) + str(text) + C.RESET


def supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
