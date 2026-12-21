from __future__ import annotations

import os
from datetime import datetime

from .colours import C, color

def clear() -> None:
    os.system("clear")


def stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def iso_stamp() -> str:
    return datetime.now().isoformat(timespec="seconds")


def hr(char: str = "─", width: int = 70, clr: str = C.CYAN) -> None:
    print(color(char * width, clr))


def print_header(title: str, subtitle: str = "") -> None:
    print()
    hr("═", 70)
    print(color(f"  {title}", C.BOLD + C.CYAN))
    if subtitle:
        print(color(f"  {subtitle}", C.DIM))
    hr("═", 70)


def section(title: str) -> None:
    print()
    print(color(f"  ┌─ {title}", C.YELLOW + C.BOLD))


def subsection(title: str) -> None:
    print(color(f"  ├─ {title}", C.CYAN))


def alert(msg: str, level: str = "HIGH") -> None:
    palette = {"HIGH": C.RED, "MED": C.ORANGE, "LOW": C.YELLOW, "INFO": C.CYAN}
    clr = palette.get(level, C.YELLOW)
    icons = {"HIGH": "✘", "MED": "!", "LOW": "△", "INFO": "ℹ"}
    icon = icons.get(level, "!")
    print(f"  {color(f'[{icon}] {level}:', clr + C.BOLD)} {color(msg, C.WHITE)}")


def success(msg: str) -> None:
    print(f"  {color('[✔]', C.GREEN + C.BOLD)} {color(msg, C.WHITE)}")


def info(msg: str) -> None:
    print(f"  {color('[·]', C.CYAN)} {color(msg, C.DIM)}")


def pause(msg: str = "\n[↩] Press Enter to return to main menu...") -> None:
    input(color(msg, C.YELLOW))


def confirm(prompt: str = "Proceed?") -> bool:
    r = input(color(f"  [»] {prompt} [y/N]: ", C.YELLOW)).strip().lower()
    return r == "y"
