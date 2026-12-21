from __future__ import annotations

import csv
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from .oui import lookup_oui
from .ui_primitives import alert, iso_stamp

class Config:
    """Manages all persistent state: history, originals, profiles, schedules."""

    def __init__(self) -> None:
        self.base       = Path("/var/lib/omac")
        self.user_base  = Path.home() / ".omac"
        # Use /var/lib/omac if writable (root), else fallback to ~/.omac
        self.root_dir   = self.base if os.geteuid() == 0 else self.user_base
        self.root_dir.mkdir(parents=True, exist_ok=True)
        (self.root_dir / "exports").mkdir(exist_ok=True)

        self.history_file  = self.root_dir / "history.json"
        self.original_file = self.root_dir / "originals.json"
        self.profiles_file = self.root_dir / "profiles.json"
        self.schedule_file = self.root_dir / "schedules.json"
        self.lock_file     = self.root_dir / "omac.lock"

    # ── generic I/O ────────────────────────────────────────────────────────────
    def _read(self, path: Path, default=None):
        try:
            if path.exists():
                with open(path) as f:
                    return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
        return default if default is not None else {}

    def _write(self, path: Path, data) -> None:
        try:
            tmp = path.with_suffix(".tmp")
            with open(tmp, "w") as f:
                json.dump(data, f, indent=2)
            tmp.replace(path)
        except OSError as e:
            alert(f"Config write failed: {e}", "MED")

    # ── history ────────────────────────────────────────────────────────────────
    def log(self, iface: str, old: str, new: str, action: str = "change") -> None:
        data: list = self._read(self.history_file, [])
        data.append({
            "id":        str(uuid.uuid4())[:8],
            "timestamp": iso_stamp(),
            "interface": iface,
            "action":    action,
            "old_mac":   old,
            "new_mac":   new,
            "vendor":    lookup_oui(new),
        })
        # Keep last 500 entries
        self._write(self.history_file, data[-500:])

    def get_history(self, iface: str = None) -> list:
        data: list = self._read(self.history_file, [])
        if iface:
            data = [e for e in data if e.get("interface") == iface]
        return data

    def clear_history(self) -> None:
        self._write(self.history_file, [])

    # ── originals ──────────────────────────────────────────────────────────────
    def save_original(self, iface: str, mac: str) -> None:
        data = self._read(self.original_file, {})
        if iface not in data and mac:
            data[iface] = {"mac": mac, "saved_at": iso_stamp(), "vendor": lookup_oui(mac)}
            self._write(self.original_file, data)

    def get_original(self, iface: str) -> Optional[str]:
        return self._read(self.original_file, {}).get(iface, {}).get("mac")

    def clear_original(self, iface: str) -> None:
        data = self._read(self.original_file, {})
        data.pop(iface, None)
        self._write(self.original_file, data)

    # ── profiles ───────────────────────────────────────────────────────────────
    def save_profile(self, name: str, iface: str, mac: str,
                     vendor: Optional[str] = None, notes: str = "") -> None:
        data = self._read(self.profiles_file, {})
        data[name] = {
            "interface": iface, "mac": mac, "vendor_hint": vendor,
            "notes": notes, "created": iso_stamp(),
        }
        self._write(self.profiles_file, data)

    def get_profile(self, name: str) -> Optional[dict]:
        return self._read(self.profiles_file, {}).get(name)

    def list_profiles(self) -> Dict[str, dict]:
        return self._read(self.profiles_file, {})

    def delete_profile(self, name: str) -> bool:
        data = self._read(self.profiles_file, {})
        if name in data:
            del data[name]
            self._write(self.profiles_file, data)
            return True
        return False

    # ── export ─────────────────────────────────────────────────────────────────
    def export_json(self, iface: str = None) -> Path:
        data = self.get_history(iface)
        fname = self.root_dir / "exports" / f"omac_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(fname, "w") as f:
            json.dump(data, f, indent=2)
        return fname

    def export_csv(self, iface: str = None) -> Path:
        data = self.get_history(iface)
        fname = self.root_dir / "exports" / f"omac_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        if data:
            with open(fname, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=data[0].keys())
                w.writeheader()
                w.writerows(data)
        return fname


# ───────────────────────────────────────────────────────────────────────────────
# NETWORK INTERFACE ENGINE
# ───────────────────────────────────────────────────────────────────────────────
