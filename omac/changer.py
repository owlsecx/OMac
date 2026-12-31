from __future__ import annotations

import os
import re
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from .analyzer import MACAnalyzer
from .colours import C, color
from .config import Config
from .logging_setup import _build_logger
from .network_engine import NetworkEngine
from .oui import lookup_oui
from .sysrun import _cmd_exists, _run, validate_iface, validate_mac
from .ui_primitives import alert, confirm, hr, info, print_header, section, success

class MACChanger:
    def __init__(self, verbose: bool = False, force: bool = False,
                 no_confirm: bool = False, dry_run: bool = False) -> None:
        self.verbose      = verbose
        self.force        = force
        self.no_confirm   = no_confirm
        self.dry_run      = dry_run
        self.log          = _build_logger(verbose)
        self.net          = NetworkEngine(self.log)
        self.cfg          = Config()
        self._stop_rotate = threading.Event()
        self._analyzer    = MACAnalyzer()

    # ── root guard ─────────────────────────────────────────────────────────────
    @staticmethod
    def require_root() -> None:
        if os.geteuid() != 0:
            print(color("\n  [✘] Root privileges required.", C.RED))
            print(color("      Run:  sudo omac\n", C.DIM))
            sys.exit(1)

    # ── high-level change ─────────────────────────────────────────────────────
    def _lan_collision(self, iface: str, mac: str) -> Optional[str]:
        """Return IP if MAC already present on LAN ARP/neighbours (v1.1)."""
        mac = mac.lower()
        try:
            for ln in Path("/proc/net/arp").read_text().splitlines()[1:]:
                parts = ln.split()
                if len(parts) >= 4 and parts[3].lower() == mac:
                    return parts[0]
        except OSError:
            pass
        # ip neigh
        r = _run(["ip", "neigh", "show", "dev", iface])
        for ln in (r.stdout or "").splitlines():
            if mac in ln.lower():
                m = re.search(r"(\d+\.\d+\.\d+\.\d+)", ln)
                if m:
                    return m.group(1)
        return None

    def hardware_permanent(self, iface: str) -> Optional[str]:
        """Read permanent (burned-in) MAC via ethtool -P (v1.1)."""
        if not validate_iface(iface):
            return None
        if _cmd_exists("ethtool"):
            r = _run(["ethtool", "-P", iface])
            m = re.search(r"([0-9a-fA-F:]{17})", r.stdout or "")
            if m:
                return m.group(1).lower()
        # without ethtool: the kernel names the built-in address if another is
        # set, and says of the current one where it comes from (0 = built in)
        m = re.search(r"permaddr\s+([0-9a-fA-F:]{17})", _run(["ip", "-d", "link", "show", "dev", iface]).stdout or "")
        if m:
            return m.group(1).lower()
        try:
            base = Path(f"/sys/class/net/{iface}")
            if (base / "addr_assign_type").read_text().strip() != "0":
                return None
            addr = (base / "address").read_text().strip().lower()
            return addr if validate_mac(addr) else None
        except OSError:
            return None

    def _do_change(self, iface: str, new_mac: str, action: str = "change",
                   silent: bool = False) -> Tuple[bool, str]:
        if not validate_iface(iface) or not validate_mac(new_mac):
            return False, ""
        old_mac = self.net.get_mac(iface) or ""
        collision = self._lan_collision(iface, new_mac)
        if collision and not silent:
            alert(f"MAC {new_mac} already seen on LAN at {collision} — collision risk", "MED")
        if self.dry_run:
            success(f"[dry-run] Would change {iface}: {old_mac} → {new_mac}")
            return True, new_mac.lower()
        ok, final = self.net.change_mac(iface, new_mac, silent=silent, force=self.force)
        if ok:
            self.cfg.log(iface, old_mac, final, action=action)
        return ok, final

    # ── SPOOF ─────────────────────────────────────────────────────────────────
    def spoof(self, iface: str, mac: str, vendor: str = None) -> bool:
        """Change MAC to the given address (or generate one)."""
        if mac.lower() == "random":
            mac = NetworkEngine.generate_mac(vendor=vendor,
                                             real_oui=(vendor is not None))
        if not re.match(r"^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$", mac, re.I):
            alert(f"Invalid MAC: {mac}", "HIGH"); return False

        current = self.net.get_mac(iface)
        info_o  = self.net._build_info(iface)

        section("Spoof Preview")
        print(f"    {color('Interface :', C.CYAN)} {color(iface, C.WHITE + C.BOLD)}")
        print(f"    {color('Type      :', C.CYAN)} {color('Wireless' if info_o.wireless else 'Wired', C.WHITE)}")
        print(f"    {color('Driver    :', C.CYAN)} {color(info_o.driver, C.WHITE)}")
        print(f"    {color('Current   :', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
        print(f"    {color('New MAC   :', C.CYAN)} {color(mac, C.GREEN + C.BOLD)}"
              f"  {color(f'({lookup_oui(mac)})', C.DIM)}")
        if not info_o.supports_spoof and not self.force:
            print()
            alert(f"Driver '{info_o.driver}' is on the problematic list.", "MED")
            alert("Use --force to attempt anyway.", "LOW")
        print()

        if not self.no_confirm and not confirm("Proceed with MAC change?"):
            print(color("  [✘] Aborted.", C.RED)); return False

        self.cfg.save_original(iface, current or "")
        print()
        hr("─")
        section("Executing")
        print()
        ok, final = self._do_change(iface, mac)
        print()
        hr("─")
        section("Result")
        if ok:
            success(f"MAC changed successfully!")
            print(f"    {color('From :', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
            print(f"    {color('To   :', C.CYAN)} {color(final, C.GREEN + C.BOLD)}"
                  f"  {color(f'({lookup_oui(final)})', C.DIM)}")
        else:
            alert("MAC change failed. Try --force or a different method.", "HIGH")
        print()
        return ok

    # ── RESTORE ───────────────────────────────────────────────────────────────
    def restore(self, iface: str) -> bool:
        if not validate_iface(iface):
            alert(f"Invalid interface: {iface}", "HIGH"); return False
        original = self.cfg.get_original(iface)
        # Prefer permanent hardware MAC via ethtool -P (v1.1)
        if not original:
            original = self.hardware_permanent(iface)
        if not original:
            info_o = self.net._build_info(iface)
            if info_o.perm_mac:
                original = info_o.perm_mac
                info(f"No saved MAC found — using hardware permanent MAC: {original}")
        if not original:
            alert(f"No original MAC found for '{iface}'.", "HIGH")
            print(color("      Make a change first so the original is recorded.", C.DIM))
            return False

        current = self.net.get_mac(iface)
        section("Restore Details")
        print(f"    {color('Interface   :', C.CYAN)} {color(iface, C.WHITE)}")
        print(f"    {color('Current MAC :', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
        print(f"    {color('Restore To  :', C.CYAN)} {color(original, C.GREEN)}")
        print(f"    {color('Vendor      :', C.CYAN)} {color(lookup_oui(original), C.WHITE)}")
        print()

        ok, final = self.net.change_mac(iface, original, silent=True, force=self.force)
        print()
        hr("─")
        section("Result")
        if ok:
            success("Original MAC restored!")
            print(f"    {color('MAC    :', C.CYAN)} {color(final, C.GREEN)}")
            self.cfg.log(iface, current or "", final, action="restore")
            self.cfg.clear_original(iface)
        else:
            alert("Failed to restore original MAC.", "HIGH")
        print()
        return ok

    # ── GHOST ─────────────────────────────────────────────────────────────────
    def ghost(self, iface: str, vendor: str = None) -> bool:
        """MAC spoof + ARP flush + DNS flush + optional DHCP renewal."""
        print_header(f"Ghost Mode  —  {iface}",
                     "Full anonymisation sequence")
        new_mac = NetworkEngine.generate_mac(vendor=vendor, real_oui=True)
        current = self.net.get_mac(iface)
        info_o  = self.net._build_info(iface)

        section("Sequence Preview")
        print(f"    {color('Interface  :', C.CYAN)} {color(iface, C.WHITE + C.BOLD)}")
        print(f"    {color('Type       :', C.CYAN)} {color('Wireless' if info_o.wireless else 'Wired', C.WHITE)}")
        print(f"    {color('Current MAC:', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
        print(f"    {color('New MAC    :', C.CYAN)} {color(new_mac, C.GREEN + C.BOLD)}")
        print(f"    {color('New Vendor :', C.CYAN)} {color(lookup_oui(new_mac), C.WHITE)}")
        print(f"    {color('Steps      :', C.CYAN)} {color('① Spoof MAC  ② Flush ARP  ③ Flush DNS  ④ Renew DHCP', C.WHITE)}")
        print()

        if not self.no_confirm and not confirm("Launch ghost sequence?"):
            print(color("\n  [✘] Aborted.", C.RED)); return False

        self.cfg.save_original(iface, current or "")
        print()

        # Step 1
        print(color("  ① Spoofing MAC ...", C.CYAN + C.BOLD))
        ok, final_mac = self.net.change_mac(iface, new_mac, force=self.force)
        if not ok:
            alert("MAC change failed — ghost sequence aborted.", "HIGH"); return False
        success(f"MAC changed → {final_mac}")

        # Step 2
        print(color("  ② Flushing ARP cache ...", C.CYAN + C.BOLD))
        if self.net.flush_arp():
            success("ARP cache cleared")
        else:
            alert("ARP flush failed (non-critical)", "LOW")

        # Step 3
        print(color("  ③ Flushing DNS cache ...", C.CYAN + C.BOLD))
        dns_ok, dns_tool = self.net.flush_dns()
        if dns_ok:
            success(f"DNS cache flushed  ({dns_tool})")
        else:
            alert("DNS flush failed (non-critical)", "LOW")

        # Step 4
        print(color("  ④ Renewing DHCP lease ...", C.CYAN + C.BOLD))
        if self.net.renew_dhcp(iface):
            success("DHCP lease renewed")
        else:
            alert("DHCP renewal skipped (non-critical)", "LOW")

        print()
        hr("─")
        section("Ghost Result")
        success("Ghost mode complete!")
        print(f"    {color('From   :', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
        print(f"    {color('To     :', C.CYAN)} {color(final_mac, C.GREEN + C.BOLD)}")
        print(f"    {color('Vendor :', C.CYAN)} {color(lookup_oui(final_mac), C.WHITE)}")
        print()
        self.cfg.log(iface, current or "", final_mac, action="ghost")
        return True

    # ── ROTATE ────────────────────────────────────────────────────────────────
    def rotate(self, iface: str, interval: int = 60, vendor: str = None) -> None:
        print_header(f"Auto-Rotate  —  {iface}", f"Changing MAC every {interval}s")
        current = self.net.get_mac(iface)

        section("Settings")
        print(f"    {color('Interface :', C.CYAN)} {color(iface, C.WHITE + C.BOLD)}")
        print(f"    {color('Interval  :', C.CYAN)} {color(f'Every {interval} seconds', C.WHITE)}")
        print(f"    {color('Vendor    :', C.CYAN)} {color(vendor.capitalize() if vendor else 'Random OUI', C.WHITE)}")
        print(f"    {color('Stop      :', C.CYAN)} {color('Ctrl+C', C.YELLOW + C.BOLD)}")
        print()

        self.cfg.save_original(iface, current or "")
        self._stop_rotate.clear()
        count = 0

        def _sigint(_sig, _frame):
            self._stop_rotate.set()

        old_handler = signal.signal(signal.SIGINT, _sigint)

        try:
            while not self._stop_rotate.is_set():
                new_mac = NetworkEngine.generate_mac(vendor=vendor, real_oui=True)
                old     = self.net.get_mac(iface)
                ok, final = self.net.change_mac(iface, new_mac, silent=True, force=self.force)
                if ok:
                    count += 1
                    self.cfg.log(iface, old or "", final, action="rotate")
                vendor_tag = lookup_oui(final) if ok else "failed"
                ts = datetime.now().strftime("%H:%M:%S")
                sys.stdout.write(
                    f"\r  {color('[⟳]', C.MAGENTA + C.BOLD)} "
                    f"#{color(str(count), C.WHITE + C.BOLD)}  "
                    f"{color(ts, C.DIM)}  "
                    f"{color(final if ok else 'FAILED', C.GREEN if ok else C.RED)}  "
                    f"{color(f'({vendor_tag})', C.DIM)}           "
                )
                sys.stdout.flush()
                self._stop_rotate.wait(interval)
        finally:
            signal.signal(signal.SIGINT, old_handler)

        print()
        print()
        hr("─")
        section("Rotation Summary")
        print(f"    {color('[✔] Rotation stopped.', C.YELLOW)}")
        print(f"    {color('Rotations   :', C.CYAN)} {color(str(count), C.WHITE)}")
        final_now = self.net.get_mac(iface)
        print(f"    {color('Current MAC :', C.CYAN)} {color(final_now or 'N/A', C.WHITE)}")
        print()
        if not self.no_confirm and confirm("Restore original MAC?"):
            self.restore(iface)

    # ── BURN ──────────────────────────────────────────────────────────────────
    def burn(self, iface: str, timer: int = 300, vendor: str = None) -> bool:
        print_header(f"Burn Mode  —  {iface}", "Spoof then auto-restore after timer")
        current = self.net.get_mac(iface)
        new_mac = NetworkEngine.generate_mac(vendor=vendor, real_oui=True)
        mins, secs = divmod(timer, 60)
        timer_str  = f"{mins}m {secs}s" if mins else f"{secs}s"

        section("Burn Settings")
        print(f"    {color('Interface  :', C.CYAN)} {color(iface, C.WHITE + C.BOLD)}")
        print(f"    {color('Current MAC:', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
        print(f"    {color('Burn MAC   :', C.CYAN)} {color(new_mac, C.GREEN + C.BOLD)}")
        print(f"    {color('Vendor     :', C.CYAN)} {color(lookup_oui(new_mac), C.WHITE)}")
        print(f"    {color('Restore in :', C.CYAN)} {color(timer_str, C.ORANGE + C.BOLD)}")
        print()

        if not self.no_confirm and not confirm("Start burn timer?"):
            print(color("\n  [✘] Aborted.", C.RED)); return False

        self.cfg.save_original(iface, current or "")
        print()
        print(color("  [*] Applying burn MAC ...", C.CYAN))
        ok, final = self.net.change_mac(iface, new_mac, force=self.force)
        if not ok:
            alert("MAC change failed — burn aborted.", "HIGH"); return False

        self.cfg.log(iface, current or "", final, action="burn")
        print()
        success(f"Burn MAC active: {final}")
        print(f"  {color('[⏱]', C.ORANGE + C.BOLD)} {color(f'Restoring in {timer_str}  —  Ctrl+C to restore now', C.WHITE)}")
        print()

        interrupted = False
        try:
            for remaining in range(timer, 0, -1):
                m2, s2 = divmod(remaining, 60)
                sys.stdout.write(
                    f"\r  {color('[⏱]', C.ORANGE)} Restoring in "
                    f"{color(f'{m2:02d}:{s2:02d}', C.ORANGE + C.BOLD)}   "
                )
                sys.stdout.flush()
                time.sleep(1)
        except KeyboardInterrupt:
            interrupted = True

        print()
        print()
        hr("─")
        if interrupted:
            print(color("  [*] Interrupted — restoring original MAC now ...", C.CYAN))
        else:
            print(color("  [*] Timer expired — restoring original MAC ...", C.CYAN))
        return self.restore(iface)

    # ── MONITOR ───────────────────────────────────────────────────────────────

    def monitor(self, iface: str, interval: int = 3) -> None:
        print_header(f"Live MAC Monitor  —  {iface}", "Alert on unexpected MAC changes")
        last_mac = self.net.get_mac(iface)
        print(f"    {color('Watching  :', C.CYAN)} {color(iface, C.WHITE + C.BOLD)}")
        print(f"    {color('Current   :', C.CYAN)} {color(last_mac or 'N/A', C.GREEN)}")
        print(f"    {color('Interval  :', C.CYAN)} {color(f'{interval}s', C.WHITE)}")
        print(f"    {color('Stop      :', C.CYAN)} {color('Ctrl+C', C.YELLOW + C.BOLD)}")
        print()

        try:
            while True:
                time.sleep(interval)
                cur = self.net.get_mac(iface)
                ts  = datetime.now().strftime("%H:%M:%S")
                if cur != last_mac:
                    print()
                    alert(f"MAC CHANGED at {ts}!", "HIGH")
                    print(f"    {color('Old :', C.CYAN)} {color(last_mac or 'N/A', C.YELLOW)}")
                    print(f"    {color('New :', C.CYAN)} {color(cur or 'N/A', C.RED + C.BOLD)}")
                    self.cfg.log(iface, last_mac or "", cur or "", action="monitor_alert")
                    last_mac = cur
                else:
                    sys.stdout.write(
                        f"\r  {color('[●]', C.GREEN)} {ts}  "
                        f"{color(cur or 'N/A', C.CYAN)}  "
                        f"{color(f'({lookup_oui(cur)})', C.DIM)}   "
                    )
                    sys.stdout.flush()
        except KeyboardInterrupt:
            print()
            print()
            success("Monitor stopped.")

    # ── HISTORY DISPLAY ───────────────────────────────────────────────────────
    def show_history(self, iface: str = None, limit: int = 50) -> None:
        print_header("MAC Change History",
                     f"Interface: {iface}" if iface else "All interfaces")
        data = self.cfg.get_history(iface)
        if not data:
            print(color("  [✘] No history found.", C.RED))
            return

        ACTION_CLR = {
            "change":        C.CYAN,
            "restore":       C.GREEN,
            "rotate":        C.MAGENTA,
            "ghost":         C.ORANGE,
            "burn":          C.YELLOW,
            "monitor_alert": C.RED,
        }

        section(f"Records — {len(data)} total  (showing last {min(limit, len(data))})")
        print(color(
            f"    {'ID':<10} {'Timestamp':<22} {'Iface':<10} {'Action':<16} "
            f"{'Old MAC':<19} {'New MAC':<19} {'Vendor'}",
            C.DIM
        ))
        print(color("  " + "─" * 100, C.DIM))

        for entry in data[-limit:]:
            act   = entry.get("action", "change")
            a_clr = ACTION_CLR.get(act, C.CYAN)
            print(
                f"    {color(entry.get('id','')[:8]+'  ', C.DIM)}"
                f"{color(entry.get('timestamp','')[:19]+'  ', C.WHITE)}"
                f"{color(entry.get('interface','')[:9]+'  ', C.CYAN)}"
                f"{color(f'{act:<16}', a_clr)}"
                f"{color(entry.get('old_mac','')[:18]+'  ', C.DIM)}"
                f"{color(entry.get('new_mac','')[:18]+'  ', C.WHITE)}"
                f"{color(entry.get('vendor',''), C.YELLOW)}"
            )
        print()

    # ── PROFILE OPERATIONS ────────────────────────────────────────────────────
    def profile_save(self, name: str, iface: str, vendor: str = None,
                     notes: str = "") -> bool:
        mac = self.net.get_mac(iface)
        if not mac:
            alert(f"Cannot read MAC from '{iface}'.", "HIGH"); return False
        self.cfg.save_profile(name, iface, mac, vendor=vendor, notes=notes)
        success(f"Profile '{name}' saved  ({iface} → {mac})")
        return True


    def profile_load(self, name: str) -> bool:
        p = self.cfg.get_profile(name)
        if not p:
            alert(f"Profile '{name}' not found.", "HIGH"); return False
        iface  = p["interface"]
        mac    = p["mac"]
        vendor = p.get("vendor_hint")
        print_header(f"Loading Profile: {name}")
        print(f"    {color('Interface :', C.CYAN)} {color(iface, C.WHITE)}")
        print(f"    {color('MAC       :', C.CYAN)} {color(mac, C.GREEN)}")
        if vendor:
            print(f"    {color('Vendor    :', C.CYAN)} {color(vendor, C.WHITE)}")
        if p.get("notes"):
            print(f"    {color('Notes     :', C.CYAN)} {color(p['notes'], C.DIM)}")
        print()
        return self.spoof(iface, mac, vendor=vendor)

    def profile_list(self) -> None:
        print_header("Saved Profiles")
        profiles = self.cfg.list_profiles()
        if not profiles:
            print(color("  [✘] No profiles saved.", C.YELLOW)); return
        section(f"{len(profiles)} profile(s)")
        print(color(f"    {'Name':<18} {'Interface':<12} {'MAC':<19} {'Vendor':<16} {'Created'}", C.DIM))
        print(color("  " + "─" * 80, C.DIM))
        for name, p in profiles.items():
            vendor_col = f"{lookup_oui(p.get('mac', '')):<16}"
            print(
                f"    {color(f'{name:<18}', C.CYAN + C.BOLD)}"
                f"{color(p.get('interface','')[:11]+'  ', C.WHITE)}"
                f"{color(p.get('mac','')[:18]+'  ', C.GREEN)}"
                f"{color(vendor_col, C.YELLOW)}"
                f"{color(p.get('created','')[:19], C.DIM)}"
            )
        print()

    # ── LAN SCAN ──────────────────────────────────────────────────────────────
    def scan(self, iface: str) -> bool:
        print_header(f"LAN Scan  —  {iface}", "Discovering hosts and MACs")
        print(color("  [*] Scanning local network ...", C.CYAN))
        results = self.net.scan_lan(iface)
        if not results:
            alert("No hosts discovered. Try installing arp-scan or nmap.", "MED")
            return False
        section(f"{len(results)} host(s) found")
        print(color(f"    {'IP Address':<20} {'MAC Address':<19} {'Vendor'}", C.DIM))
        print(color("  " + "─" * 60, C.DIM))
        for h in results:
            is_local = int(h['mac'].split(':')[0], 16) & 0x02
            flag = color(" [spoofed?]", C.ORANGE) if is_local else ""
            ip_col  = f"{h['ip']:<20}"
            mac_col = f"{h['mac']:<19}"
            print(
                f"    {color(ip_col, C.WHITE)}"
                f"{color(mac_col, C.CYAN)}"
                f"{color(h['vendor'], C.YELLOW)}{flag}"
            )
        print()
        return True

    # ── INTERFACE LIST ────────────────────────────────────────────────────────

    def list_interfaces(self) -> None:
        print_header("Network Interfaces", "All detected adapters")
        interfaces = self.net.get_interfaces()
        if not interfaces:
            alert("No network interfaces found.", "HIGH"); return

        section(f"{len(interfaces)} interface(s)")
        print(color(
            f"    {'#':<3} {'Name':<13} {'MAC':<19} {'Type':<10} "
            f"{'Driver':<15} {'IP':<18} {'Vendor':<16} {'State':<8} {'Spoof'}",
            C.DIM
        ))
        print(color("  " + "─" * 112, C.DIM))

        for idx, ifc in enumerate(interfaces, 1):
            spoof = color("✔", C.GREEN) if ifc.supports_spoof else color("✘", C.RED)
            itype = color("WiFi", C.CYAN) if ifc.wireless else color("Ethernet", C.BLUE)
            state = color("●", C.GREEN) if ifc.state == "up" else color("○", C.DIM)
            mac_col    = f'{ifc.mac or "N/A":<19}'
            ip_col     = f'{ifc.ip or "N/A":<18}'
            print(
                f"    {color(str(idx)+'  ', C.DIM)}"
                f"{color(f'{ifc.name:<13}', C.WHITE + C.BOLD)}"
                f"{color(mac_col, C.CYAN)}"
                f"{itype:<19}"
                f"{color(f'{ifc.driver[:14]:<15}', C.WHITE)}"
                f"{color(ip_col, C.DIM)}"
                f"{color(f'{ifc.vendor[:15]:<16}', C.YELLOW)}"
                f"{state}  {spoof}"
            )
        print(color("  " + "─" * 112, C.DIM))
        print(color("  ● = up   ○ = down   ✔ = spoof supported   ✘ = may fail", C.DIM))
        print()

    # ── INTERFACE CHECK ───────────────────────────────────────────────────────
    def check_interface(self, iface: str) -> None:
        print_header(f"Interface Capabilities  —  {iface}")
        i = self.net._build_info(iface)

        section("Hardware Details")
        print(f"    {color('Interface   :', C.CYAN)} {color(i.name, C.WHITE + C.BOLD)}")
        print(f"    {color('Type        :', C.CYAN)} {color('Wireless' if i.wireless else 'Wired (Ethernet)', C.WHITE)}")
        print(f"    {color('Current MAC :', C.CYAN)} {color(i.mac or 'N/A', C.WHITE)}")
        print(f"    {color('Vendor      :', C.CYAN)} {color(i.vendor, C.YELLOW)}")
        if i.perm_mac:
            print(f"    {color('Hardware MAC:', C.CYAN)} {color(i.perm_mac, C.DIM)}")
        print(f"    {color('Driver      :', C.CYAN)} {color(i.driver, C.WHITE)}")
        print(f"    {color('State       :', C.CYAN)} "
              f"{color('UP ●', C.GREEN) if i.state == 'up' else color(f'{i.state} ○', C.DIM)}")
        print(f"    {color('IP Address  :', C.CYAN)} {color(i.ip or 'None', C.WHITE)}")
        if i.mtu:
            print(f"    {color('MTU         :', C.CYAN)} {color(str(i.mtu), C.WHITE)}")
        if i.speed:
            print(f"    {color('Link Speed  :', C.CYAN)} {color(i.speed, C.WHITE)}")

        section("Spoof Support")
        if i.supports_spoof:
            success("MAC spoofing fully supported on this driver")
        else:
            alert(f"Driver '{i.driver}' is on the known-problematic list", "MED")
            alert("Changes may fail or reset on reconnect", "LOW")
            print(color("  │  Use --force to attempt anyway", C.DIM))

        section("Available Tools")
        for tool in ["ip", "ifconfig", "macchanger", "ethtool", "iw",
                     "arp-scan", "nmap", "dhclient", "dhcpcd"]:
            found = _cmd_exists(tool)
            print(f"    {color('✔', C.GREEN) if found else color('✘', C.DIM)}  "
                  f"{color(tool, C.WHITE if found else C.DIM)}")
        print()


# ───────────────────────────────────────────────────────────────────────────────
# INTERACTIVE TUI HELPERS
# ───────────────────────────────────────────────────────────────────────────────
