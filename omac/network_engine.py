from __future__ import annotations

import ipaddress
import logging
import os
import random
import re
import time
from pathlib import Path
from typing import List, Optional, Tuple

from .colours import C, color
from .iface_info import InterfaceInfo
from .oui import lookup_oui
from .sysrun import _cmd_exists, _run, validate_iface, validate_mac
from .ui_primitives import alert
from .vendors import ALL_REAL_OUIS, PROBLEMATIC_DRIVERS, VENDOR_OUIS

class NetworkEngine:
    """Low-level network operations: discovery, MAC read/write, flush."""

    def __init__(self, logger: logging.Logger) -> None:
        self.log = logger

    # ── interface discovery ────────────────────────────────────────────────────
    def get_interfaces(self) -> List[InterfaceInfo]:
        result: List[InterfaceInfo] = []
        try:
            r = _run(["ip", "-o", "link", "show"])
            for line in r.stdout.splitlines():
                parts = line.split(": ", 2)
                if len(parts) < 2:
                    continue
                name = parts[1].split("@")[0].split(":")[0].strip()
                if name and name != "lo":
                    iface = self._build_info(name)
                    result.append(iface)
        except Exception as e:
            self.log.debug(f"Interface list error: {e}")
        return result

    def _build_info(self, name: str) -> InterfaceInfo:
        iface = InterfaceInfo(name)
        sysnet = f"/sys/class/net/{name}"

        # Wireless flag
        iface.wireless = os.path.exists(f"{sysnet}/wireless") or \
                         os.path.exists(f"{sysnet}/phy80211")

        # State
        try:
            iface.state = Path(f"{sysnet}/operstate").read_text().strip()
        except OSError:
            pass

        # MTU
        try:
            iface.mtu = int(Path(f"{sysnet}/mtu").read_text().strip())
        except (OSError, ValueError):
            pass

        # Driver
        try:
            link = f"{sysnet}/device/driver"
            if os.path.exists(link):
                iface.driver = os.path.basename(os.readlink(link))
        except OSError:
            pass
        if iface.driver == "unknown" and _cmd_exists("ethtool"):
            r = _run(["ethtool", "-i", name])
            for ln in r.stdout.splitlines():
                if ln.lower().startswith("driver:"):
                    iface.driver = ln.split(":", 1)[1].strip()
                    break

        iface.supports_spoof = iface.driver not in PROBLEMATIC_DRIVERS

        # Permanent (hardware) MAC via ethtool
        if _cmd_exists("ethtool"):
            r = _run(["ethtool", "-P", name])
            m = re.search(r"([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", r.stdout)
            if m:
                iface.perm_mac = m.group(1).lower()

        # Current MAC
        iface.mac = self.get_mac(name) or ""

        # IP address
        r = _run(["ip", "addr", "show", name])
        for ln in r.stdout.splitlines():
            stripped = ln.strip()
            if stripped.startswith("inet "):
                iface.ip = stripped.split()[1]
                break

        # Speed (wired)
        if not iface.wireless:
            try:
                iface.speed = Path(f"{sysnet}/speed").read_text().strip() + " Mbps"
            except OSError:
                pass

        iface.vendor = lookup_oui(iface.mac)
        return iface

    # ── MAC read ───────────────────────────────────────────────────────────────
    def get_mac(self, iface: str) -> Optional[str]:
        candidates: List[str] = []

        # Source 1: ip link
        r = _run(["ip", "link", "show", iface])
        m = re.search(r"link/ether\s+([0-9a-fA-F:]{17})", r.stdout)
        if m:
            candidates.append(m.group(1).lower())

        # Source 2: sysfs
        p = Path(f"/sys/class/net/{iface}/address")
        if p.exists():
            val = p.read_text().strip().lower()
            if self._valid_mac(val):
                candidates.append(val)

        # Source 3: ifconfig fallback
        if _cmd_exists("ifconfig"):
            r = _run(["ifconfig", iface])
            m = re.search(r"ether\s+([0-9a-fA-F:]{17})", r.stdout)
            if m:
                candidates.append(m.group(1).lower())

        return max(set(candidates), key=candidates.count) if candidates else None

    # ── MAC validation & generation ────────────────────────────────────────────
    @staticmethod
    def _valid_mac(mac: str) -> bool:
        return validate_mac(mac)

    @staticmethod
    def generate_mac(vendor: str = None, real_oui: bool = False) -> str:
        if vendor and vendor.lower() in VENDOR_OUIS:
            prefix = random.choice(VENDOR_OUIS[vendor.lower()])
        elif real_oui:
            prefix = random.choice(ALL_REAL_OUIS)
        else:
            # Locally administered unicast (bit 1 set, bit 0 clear)
            fb = 0x02 | (random.randint(0, 6) * 4 & 0xFC)
            prefix = f"{fb:02x}:{random.randint(0,255):02x}:{random.randint(0,255):02x}"
        suffix = ":".join(f"{random.randint(0,255):02x}" for _ in range(3))
        return f"{prefix}:{suffix}".lower()

    # ── service management ────────────────────────────────────────────────────
    def _nm_active(self) -> bool:
        r = _run(["systemctl", "is-active", "NetworkManager"])
        return r.returncode == 0

    def _suppress_services(self, iface: str) -> dict:
        state = {"nm": False, "wpa": False}
        if not validate_iface(iface):
            return state
        if self._nm_active():
            _run(["dhclient", "-r", iface])
            _run(["nmcli", "device", "set", iface, "managed", "no"])
            _run(["nmcli", "device", "disconnect", iface])
            state["nm"] = True
            time.sleep(1.2)
        r = _run(["pgrep", "-f", f"wpa_supplicant.*{iface}"])
        if r.stdout.strip():
            _run(["pkill", "-f", f"wpa_supplicant.*{iface}"])
            state["wpa"] = True
            time.sleep(0.8)
        return state

    def _restore_services(self, iface: str, state: dict) -> None:
        time.sleep(1.5)
        if state.get("nm"):
            _run(["nmcli", "device", "set", iface, "managed", "yes"])
            time.sleep(0.5)
            _run(["nmcli", "device", "connect", iface])
            time.sleep(1.5)
        if state.get("wpa"):
            _run(["systemctl", "restart", "wpa_supplicant"])

    # ── change methods ────────────────────────────────────────────────────────
    def _m_ip(self, iface: str, mac: str, _info: InterfaceInfo) -> Tuple[bool, str]:
        svc: dict = {}
        try:
            svc = self._suppress_services(iface)
            for cmd in [
                ["ip", "link", "set", iface, "down"],
                ["ip", "link", "set", iface, "address", mac],
                ["ip", "link", "set", iface, "up"],
            ]:
                r = _run(cmd)
                if r.returncode != 0 and cmd[3] != "up":
                    raise RuntimeError(r.stderr.strip())
                time.sleep(0.4)
            time.sleep(0.8)
            self._restore_services(iface, svc)
            cur = self.get_mac(iface)
            return cur == mac.lower(), cur or ""
        except Exception as e:
            self.log.debug(f"ip method: {e}")
            # never leave the card down and without its services
            _run(["ip", "link", "set", iface, "up"])
            self._restore_services(iface, svc)
            return False, self.get_mac(iface) or ""

    def _m_ifconfig(self, iface: str, mac: str, _info: InterfaceInfo) -> Tuple[bool, str]:
        if not _cmd_exists("ifconfig"):
            return False, self.get_mac(iface) or ""
        try:
            _run(["ifconfig", iface, "down"])
            time.sleep(0.4)
            r = _run(["ifconfig", iface, "hw", "ether", mac])
            if r.returncode != 0:
                _run(["ifconfig", iface, "up"])
                return False, self.get_mac(iface) or ""
            time.sleep(0.4)
            _run(["ifconfig", iface, "up"])
            time.sleep(0.8)
            cur = self.get_mac(iface)
            return cur == mac.lower(), cur or ""
        except Exception as e:
            self.log.debug(f"ifconfig method: {e}")
            return False, self.get_mac(iface) or ""

    def _m_macchanger(self, iface: str, mac: str, _info: InterfaceInfo) -> Tuple[bool, str]:
        if not _cmd_exists("macchanger"):
            return False, self.get_mac(iface) or ""
        try:
            svc = self._suppress_services(iface)
            _run(["ip", "link", "set", iface, "down"])
            time.sleep(0.3)
            r = _run(["macchanger", "-m", mac, iface])
            _run(["ip", "link", "set", iface, "up"])
            time.sleep(0.8)
            self._restore_services(iface, svc)
            # Parse output
            for ln in r.stdout.splitlines():
                if "New MAC:" in ln:
                    m = re.search(r"([0-9a-fA-F:]{17})", ln)
                    if m:
                        cur = m.group(1).lower()
                        return cur == mac.lower(), cur
            cur = self.get_mac(iface)
            return cur == mac.lower(), cur or ""
        except Exception as e:
            self.log.debug(f"macchanger method: {e}")
            return False, self.get_mac(iface) or ""

    def _m_wireless(self, iface: str, mac: str, _info: InterfaceInfo) -> Tuple[bool, str]:
        try:
            _run(["pkill", "-f", f"wpa_supplicant.*{iface}"])
            _run(["pkill", "-f", f"dhclient.*{iface}"])
            time.sleep(0.8)
            _run(["iw", iface, "set", "monitor", "none"])
            time.sleep(0.4)
            r = _run(["ip", "link", "set", iface, "down"])
            if r.returncode != 0:
                return False, self.get_mac(iface) or ""
            time.sleep(0.3)
            _run(["ip", "link", "set", iface, "address", mac])
            time.sleep(0.3)
            _run(["iw", iface, "set", "type", "managed"])
            time.sleep(0.3)
            _run(["ip", "link", "set", iface, "up"])
            time.sleep(1.5)
            wpa_conf = "/etc/wpa_supplicant/wpa_supplicant.conf"
            if os.path.exists(wpa_conf):
                _run(["wpa_supplicant", "-B", "-i", iface, "-c", wpa_conf])
            cur = self.get_mac(iface)
            return cur == mac.lower(), cur or ""
        except Exception as e:
            self.log.debug(f"wireless method: {e}")
            return False, self.get_mac(iface) or ""

    def change_mac(self, iface: str, mac: str,
                   silent: bool = False, force: bool = False) -> Tuple[bool, str]:
        """Try all available methods in order; return (success, final_mac)."""
        if not validate_iface(iface):
            alert(f"Invalid or unknown interface name: {iface!r}", "HIGH")
            return False, ""
        if not validate_mac(mac):
            alert(f"Invalid MAC address: {mac!r}", "HIGH")
            return False, ""
        if int(mac[:2], 16) & 1:
            alert(f"{mac} is a group address; no card can have it (the first byte must be even).", "HIGH")
            return False, self.get_mac(iface) or ""
        info = self._build_info(iface)
        if not info.supports_spoof and not force:
            alert(f"Driver '{info.driver}' may not support MAC changes. Use --force to try anyway.", "MED")

        methods = [self._m_ip, self._m_ifconfig, self._m_macchanger]
        if info.wireless:
            methods.append(self._m_wireless)

        for i, method in enumerate(methods, 1):
            if not silent:
                info_ln = method.__name__.replace("_m_", "")
                print(color(f"  │  [{i}/{len(methods)}] Trying method: {info_ln} ...", C.DIM))
            ok, final = method(iface, mac, info)
            if ok:
                return True, final

        return False, self.get_mac(iface) or ""

    # ── flush operations ───────────────────────────────────────────────────────
    def flush_arp(self) -> bool:
        r = _run(["ip", "neigh", "flush", "all"])
        return r.returncode == 0

    def flush_dns(self) -> Tuple[bool, str]:
        for cmd in [
            ["systemd-resolve", "--flush-caches"],
            ["resolvectl", "flush-caches"],
            ["service", "nscd", "restart"],
            ["killall", "-HUP", "dnsmasq"],
        ]:
            if _cmd_exists(cmd[0]):
                r = _run(cmd)
                if r.returncode == 0:
                    return True, cmd[0]
        return False, ""

    def renew_dhcp(self, iface: str) -> bool:
        if _cmd_exists("dhclient"):
            r = _run(["dhclient", "-v", iface])
            return r.returncode == 0
        elif _cmd_exists("dhcpcd"):
            r = _run(["dhcpcd", iface])
            return r.returncode == 0
        return False

    # ── LAN scan ──────────────────────────────────────────────────────────────
    def scan_lan(self, iface: str) -> List[dict]:
        """Quick ARP scan of local network using arp-scan or arping."""
        results: List[dict] = []
        if _cmd_exists("arp-scan"):
            r = _run(["arp-scan", "--interface", iface, "--localnet"])
            for ln in r.stdout.splitlines():
                m = re.match(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F:]{17})\s+(.*)", ln)
                if m:
                    results.append({
                        "ip": m.group(1),
                        "mac": m.group(2).lower(),
                        "vendor": m.group(3).strip() or lookup_oui(m.group(2)),
                    })
        elif _cmd_exists("nmap"):
            m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+/\d+)", _run(["ip", "-4", "addr", "show", "dev", iface]).stdout)
            if not m:
                return results
            r = _run(["nmap", "-sn", "--send-eth", "-e", iface, str(ipaddress.ip_network(m.group(1), strict=False))])
            ip = mac = ""
            for ln in r.stdout.splitlines():
                im = re.search(r"(\d+\.\d+\.\d+\.\d+)", ln)
                mm = re.search(r"MAC Address: ([0-9A-F:]{17})", ln)
                if im:
                    ip = im.group(1)
                if mm:
                    mac = mm.group(1).lower()
                if ip and mac:
                    results.append({"ip": ip, "mac": mac, "vendor": lookup_oui(mac)})
                    ip = mac = ""
        else:
            # Fallback: read system ARP cache
            try:
                for ln in Path("/proc/net/arp").read_text().splitlines()[1:]:
                    parts = ln.split()
                    if len(parts) >= 4 and parts[2] == "0x2":
                        mac = parts[3].lower()
                        results.append({
                            "ip": parts[0],
                            "mac": mac,
                            "vendor": lookup_oui(mac),
                        })
            except OSError:
                pass
        return results


# ───────────────────────────────────────────────────────────────────────────────
# MAC ANALYSIS ENGINE
# ───────────────────────────────────────────────────────────────────────────────
