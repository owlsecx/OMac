from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import List

def _run(cmd: List[str], **kwargs) -> subprocess.CompletedProcess:
    """Wrapper around subprocess.run with sensible defaults."""
    kwargs.setdefault("capture_output", True)
    kwargs.setdefault("text", True)
    kwargs.setdefault("check", False)
    return subprocess.run(cmd, **kwargs)



_IFACE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,14}$")
_MAC_RE   = re.compile(r"^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$")


def validate_iface(iface: str) -> bool:
    """Reject shell-metachar / oversized interface names (security)."""
    if not iface or not _IFACE_RE.match(iface):
        return False
    # Must exist under /sys/class/net to be real
    return Path(f"/sys/class/net/{iface}").exists() or iface == "lo"


def validate_mac(mac: str) -> bool:
    return bool(mac and _MAC_RE.match(mac))


def _cmd_exists(cmd: str) -> bool:
    return shutil.which(cmd) is not None


# ───────────────────────────────────────────────────────────────────────────────
# BANNER
