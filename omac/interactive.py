from __future__ import annotations

import sys
import time
from typing import Optional

from .analyzer import MACAnalyzer
from .banner import banner, show_help
from .changer import MACChanger
from .colours import C, color
from .constants import __website__
from .network_engine import NetworkEngine
from .ui_primitives import alert, clear, confirm, hr, pause, print_header, section, success
from .vendors import VENDOR_OUIS

def ask_interface(changer: MACChanger) -> Optional[str]:
    interfaces = changer.net.get_interfaces()
    if not interfaces:
        alert("No network interfaces found.", "HIGH")
        return None

    section("Available Interfaces")
    for i, ifc in enumerate(interfaces, 1):
        state = color("●", C.GREEN) if ifc.state == "up" else color("○", C.DIM)
        itype = color("WiFi", C.CYAN) if ifc.wireless else color("Eth", C.BLUE)
        spoof = color("✔", C.GREEN) if ifc.supports_spoof else color("✘", C.RED)
        print(
            f"    {color(str(i)+'.', C.DIM)}  {state}  "
            f"{color(f'{ifc.name:<13}', C.WHITE + C.BOLD)}"
            f"{color(ifc.mac or 'N/A', C.CYAN):<28}"
            f"{itype}  {color(ifc.vendor[:16], C.YELLOW):<26}{spoof}"
        )
    print()
    raw = input(color("  [»] Select interface (name or number): ", C.CYAN)).strip()

    if raw.isdigit():
        idx = int(raw) - 1
        if 0 <= idx < len(interfaces):
            return interfaces[idx].name
    elif any(raw == ifc.name for ifc in interfaces):
        return raw

    alert("Invalid selection.", "HIGH")
    return None


def ask_vendor() -> Optional[str]:
    vendors = list(VENDOR_OUIS.keys())
    print()
    print(color("  [0]", C.GREEN) + color("  Random OUI     ", C.WHITE) + color("─ locally administered", C.DIM))
    for i, v in enumerate(vendors, 1):
        sample = VENDOR_OUIS[v][0]
        print(color(f"  [{i}]", C.GREEN) +
              color(f"  {v.capitalize():<15}", C.WHITE) +
              color(f"─ e.g. {sample}", C.DIM))
    print()
    raw = input(color(f"  [»] Vendor [0-{len(vendors)}, default=0]: ", C.CYAN)).strip()
    if raw.isdigit() and 1 <= int(raw) <= len(vendors):
        return vendors[int(raw) - 1]
    return None


# ───────────────────────────────────────────────────────────────────────────────
# MODULE FUNCTIONS  (each maps to a menu item)
# ───────────────────────────────────────────────────────────────────────────────

def mod_list(changer: MACChanger) -> None:
    changer.list_interfaces()


def mod_spoof_random(changer: MACChanger) -> None:
    print_header("Spoof MAC  —  Random")
    iface = ask_interface(changer)
    if not iface: return
    vendor = ask_vendor()
    mac = NetworkEngine.generate_mac(vendor=vendor, real_oui=(vendor is not None))
    changer.spoof(iface, mac, vendor=vendor)


def mod_spoof_custom(changer: MACChanger) -> None:
    print_header("Spoof MAC  —  Custom Address")
    iface = ask_interface(changer)
    if not iface: return
    print()
    mac = input(color("  [»] Enter MAC address (e.g. AA:BB:CC:DD:EE:FF): ", C.CYAN)).strip()
    changer.spoof(iface, mac)


def mod_ghost(changer: MACChanger) -> None:
    print_header("Ghost Mode")
    iface = ask_interface(changer)
    if not iface: return
    vendor = ask_vendor()
    changer.ghost(iface, vendor=vendor)


def mod_rotate(changer: MACChanger) -> None:
    print_header("Auto-Rotate Mode")
    iface = ask_interface(changer)
    if not iface: return
    vendor = ask_vendor()
    print()
    raw = input(color("  [»] Rotation interval in seconds [default: 60]: ", C.CYAN)).strip()
    interval = int(raw) if raw.isdigit() and int(raw) > 0 else 60
    changer.rotate(iface, interval=interval, vendor=vendor)


def mod_burn(changer: MACChanger) -> None:
    print_header("Burn Mode")
    iface = ask_interface(changer)
    if not iface: return
    vendor = ask_vendor()
    print()
    raw = input(color("  [»] Restore after N seconds [default: 300]: ", C.CYAN)).strip()
    timer = int(raw) if raw.isdigit() and int(raw) > 0 else 300
    changer.burn(iface, timer=timer, vendor=vendor)


def mod_restore(changer: MACChanger) -> None:
    print_header("Restore Original MAC")
    iface = ask_interface(changer)
    if not iface: return
    changer.restore(iface)


def mod_check(changer: MACChanger) -> None:
    print_header("Interface Check")
    iface = ask_interface(changer)
    if not iface: return
    changer.check_interface(iface)


def mod_analyze(changer: MACChanger) -> None:
    print_header("MAC Analyzer")
    print()
    mac = input(color("  [»] Enter MAC address to analyze: ", C.CYAN)).strip()
    MACAnalyzer.analyze(mac)


def mod_history(changer: MACChanger) -> None:
    print_header("History")
    print()
    print(color("  [1]", C.GREEN) + color("  All interfaces", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Specific interface", C.WHITE))
    print(color("  [3]", C.GREEN) + color("  Export to JSON", C.WHITE))
    print(color("  [4]", C.GREEN) + color("  Export to CSV", C.WHITE))
    print(color("  [5]", C.RED)   + color("  Clear all history", C.WHITE))
    print(color("  [6]", C.GREEN) + color("  Export as page (HTML)", C.WHITE))
    print()
    c = input(color("  [»] Choice [1-6]: ", C.CYAN)).strip()
    if c == "1":
        changer.show_history()
    elif c == "2":
        iface = ask_interface(changer)
        if iface:
            changer.show_history(iface=iface)
    elif c == "3":
        path = changer.cfg.export("json")
        success(f"Exported to: {path}")
    elif c == "4":
        path = changer.cfg.export("csv")
        success(f"Exported to: {path}")
    elif c == "6":
        path = changer.cfg.export("html")
        success(f"Exported to: {path}")
    elif c == "5":
        if confirm("Delete ALL history permanently?"):
            changer.cfg.clear_history()
            success("History cleared.")
    print()


def mod_profiles(changer: MACChanger) -> None:
    print_header("Profile Manager")
    print()
    print(color("  [1]", C.GREEN) + color("  List profiles", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Save current MAC as profile", C.WHITE))
    print(color("  [3]", C.GREEN) + color("  Load a profile", C.WHITE))
    print(color("  [4]", C.RED)   + color("  Delete a profile", C.WHITE))
    print()
    c = input(color("  [»] Choice [1-4]: ", C.CYAN)).strip()
    if c == "1":
        changer.profile_list()
    elif c == "2":
        iface = ask_interface(changer)
        if not iface: return
        print()
        name  = input(color("  [»] Profile name: ", C.CYAN)).strip()
        notes = input(color("  [»] Notes (optional): ", C.CYAN)).strip()
        changer.profile_save(name, iface, notes=notes)
    elif c == "3":
        changer.profile_list()
        print()
        name = input(color("  [»] Profile name to load: ", C.CYAN)).strip()
        changer.profile_load(name)
    elif c == "4":
        changer.profile_list()
        print()
        name = input(color("  [»] Profile name to delete: ", C.CYAN)).strip()
        if changer.cfg.delete_profile(name):
            success(f"Profile '{name}' deleted.")
        else:
            alert(f"Profile '{name}' not found.", "MED")
    print()


def mod_scan(changer: MACChanger) -> None:
    print_header("LAN Scan")
    iface = ask_interface(changer)
    if not iface: return
    changer.scan(iface)


def mod_monitor(changer: MACChanger) -> None:
    print_header("Live MAC Monitor")
    iface = ask_interface(changer)
    if not iface: return
    print()
    raw = input(color("  [»] Check interval in seconds [default: 3]: ", C.CYAN)).strip()
    interval = int(raw) if raw.isdigit() and int(raw) > 0 else 3
    changer.monitor(iface, interval=interval)


# ───────────────────────────────────────────────────────────────────────────────
# INTERACTIVE MAIN MENU
# ───────────────────────────────────────────────────────────────────────────────

MENU_ITEMS = [
    ("1",  "List Interfaces",    "Show all adapters with full details",      mod_list),
    ("2",  "Spoof — Random",     "Change MAC to a random address",           mod_spoof_random),
    ("3",  "Spoof — Custom",     "Change MAC to a specific address",         mod_spoof_custom),
    ("4",  "Ghost Mode",         "Spoof + ARP flush + DNS flush + DHCP",     mod_ghost),
    ("5",  "Auto-Rotate",        "Rotate MAC every N seconds",               mod_rotate),
    ("6",  "Burn Mode",          "Spoof then auto-restore after timer",      mod_burn),
    ("7",  "Restore Original",   "Restore saved / hardware original MAC",    mod_restore),
    ("8",  "Interface Check",    "Full capability & driver report",          mod_check),
    ("9",  "Analyze MAC",        "Deep decode & stealth scoring",            mod_analyze),
    ("10", "LAN Scan",           "Discover hosts and MACs on local network", mod_scan),
    ("11", "Live Monitor",       "Alert when MAC changes unexpectedly",      mod_monitor),
    ("12", "Profiles",           "Save, load and manage MAC profiles",       mod_profiles),
    ("0",  "History",            "View, export or clear change log",         mod_history),
]


def main_menu() -> None:
    MACChanger.require_root()
    changer = MACChanger()

    while True:
        clear()
        banner()

        # Determine column layout
        col_w = 36
        for key, label, desc, _ in MENU_ITEMS:
            k_str = color(f"  [{key}]", C.GREEN)
            l_str = color(f"  {label:<22}", C.WHITE)
            d_str = color(f"─ {desc}", C.DIM)
            print(f"{k_str}{l_str}{d_str}")

        print()
        print(color("  [H]", C.YELLOW) + color("  Help                 ", C.WHITE)
              + color("─ Full usage guide", C.DIM))
        print(color("  [X]", C.RED)    + color("  Exit", C.WHITE))
        print()
        hr("─")

        choice = input(color("[»] Select option: ", C.YELLOW)).strip().upper()

        if choice == "X":
            print(color(f"\n  [✔] Goodbye!  —  {__website__}\n", C.GREEN + C.BOLD))
            sys.exit(0)
        elif choice == "H":
            clear(); banner(); show_help(); pause()
        else:
            matched = False
            for key, label, _, fn in MENU_ITEMS:
                if choice == key.upper():
                    clear()
                    try:
                        fn(changer)
                    except KeyboardInterrupt:
                        print(color("\n\n  [!] Operation cancelled.", C.YELLOW))
                    pause()
                    matched = True
                    break
            if not matched:
                print(color("  [✘] Invalid option. Type H for help.", C.RED))
                time.sleep(1.2)


# ───────────────────────────────────────────────────────────────────────────────
# CLI ARGUMENT PARSER  (non-interactive mode)
# ───────────────────────────────────────────────────────────────────────────────
