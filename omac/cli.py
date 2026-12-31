from __future__ import annotations

from .sysrun import validate_iface
import argparse
import sys
from typing import Optional

from .analyzer import MACAnalyzer
from .banner import banner, show_help
from .changer import MACChanger
from .colours import C, color, set_no_color
from .constants import __codename__, __version__, __website__
from .interactive import ask_interface, main_menu
from .network_engine import NetworkEngine
from .ui_primitives import alert, section, success

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="omac",
        description=f"OMac v{__version__} — Professional MAC Address Management Suite",
        formatter_class=argparse.RawTextHelpFormatter,
        add_help=False,
    )

    # Core
    p.add_argument("-i", "--interface",   metavar="IFACE", help="Target interface")
    p.add_argument("-m", "--mac",         metavar="MAC",   help="New MAC or 'random'")
    p.add_argument("-r", "--real-oui",    action="store_true", help="Use a real OUI")
    p.add_argument("-v", "--vendor",      metavar="NAME",  help="Vendor preset")
    p.add_argument("-n", "--interval",    type=int, default=60,  metavar="SECS")
    p.add_argument("-t", "--timer",       type=int, default=300, metavar="SECS")

    # Modes
    p.add_argument("-l", "--list",        action="store_true")
    p.add_argument("-c", "--check",       metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--ghost",             metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--rotate",            metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--burn",              metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--restore",           metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--analyze",           metavar="MAC")
    p.add_argument("--scan",              metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--monitor",           metavar="IFACE", nargs="?", const="AUTO")
    p.add_argument("--history",           metavar="IFACE", nargs="?", const="ALL")
    p.add_argument("--export",            metavar="FORMAT", choices=["json", "csv", "html"])
    p.add_argument("--profile",           metavar="ACTION", nargs="+")

    # Flags
    p.add_argument("--force",             action="store_true")
    p.add_argument("--no-confirm",        action="store_true")
    p.add_argument("--dry-run",           action="store_true",
                   help="Simulate MAC change without applying (v1.1)")
    p.add_argument("--permanent",         metavar="IFACE", nargs="?", const="AUTO",
                   help="Show burned-in permanent MAC via ethtool -P (v1.1)")
    p.add_argument("--verbose",           action="store_true")
    p.add_argument("--no-color",          action="store_true")
    p.add_argument("--version",           action="store_true")
    p.add_argument("-h", "--help",        action="store_true")

    return p


def _resolve_iface(arg: str, changer: MACChanger, given: Optional[str] = None) -> Optional[str]:
    """Return the interface name (the one of --interface, too), prompting if AUTO."""
    if arg and arg != "AUTO":
        return arg
    if given:
        return given
    ifaces = changer.net.get_interfaces()
    if not ifaces:
        alert("No interfaces found.", "HIGH"); return None
    if len(ifaces) == 1:
        return ifaces[0].name
    return ask_interface(changer)


def run_cli(args: argparse.Namespace) -> int:
    """Returns the exit status: 0 done, 1 failed."""
    if args.no_color:
        # Disable all ANSI colour output across the package
        set_no_color(True)

    if args.version:
        print(f"OMac v{__version__} [{__codename__}]  —  {__website__}")
        sys.exit(0)

    if args.help:
        banner(); show_help()
        sys.exit(0)

    args.interval, args.timer = max(1, args.interval), max(1, args.timer)
    # these only look; changing an address, restoring and profiles need root
    _readonly = bool(args.analyze or args.list or args.history is not None or args.check is not None
                     or args.monitor is not None or args.permanent is not None or args.scan is not None
                     or args.dry_run or (args.export and not args.interface))
    if not _readonly:
        MACChanger.require_root()
    changer = MACChanger(
        verbose=args.verbose,
        force=args.force,
        no_confirm=args.no_confirm,
        dry_run=args.dry_run,
    )

    if args.list:
        changer.list_interfaces(); return 0

    if args.analyze:
        return 0 if MACAnalyzer.analyze(args.analyze) else 1

    if args.history is not None:
        iface = None if args.history == "ALL" else args.history
        if args.history == "clear":
            changer.cfg.clear_history(); success("History cleared."); return 0
        changer.show_history(iface=iface)
        if args.export:
            path = changer.cfg.export(args.export, iface)
            success(f"Exported to: {path}")
        return 0

    if args.export and args.history is None:
        path = changer.cfg.export(args.export)
        success(f"Exported to: {path}"); return 0

    if args.profile:
        action = args.profile[0].lower()
        if action == "list":
            changer.profile_list(); return 0
        if action == "save":
            name  = args.profile[1] if len(args.profile) > 1 else None
            iface = args.interface or _resolve_iface("AUTO", changer, args.interface)
            if not name or not iface:
                alert("Usage: --profile save <name> -i <iface>", "HIGH"); return 1
            return 0 if changer.profile_save(name, iface, vendor=args.vendor) else 1
        if action == "load":
            name = args.profile[1] if len(args.profile) > 1 else None
            if not name:
                alert("Usage: --profile load <name>", "HIGH"); return 1
            return 0 if changer.profile_load(name) else 1
        if action == "delete":
            name = args.profile[1] if len(args.profile) > 1 else None
            if not name:
                alert("Usage: --profile delete <name>", "HIGH"); return 1
            if changer.cfg.delete_profile(name):
                success(f"Profile '{name}' deleted.")
                return 0
            alert(f"Profile '{name}' not found.", "MED")
            return 1
        alert(f"Unknown profile action: {action}", "HIGH"); return 1

    if args.check is not None:
        iface = _resolve_iface(args.check, changer, args.interface)
        if not iface or not validate_iface(iface):
            alert(f"No such interface: {iface}", "HIGH"); return 1
        changer.check_interface(iface); return 0

    if args.scan is not None:
        iface = _resolve_iface(args.scan, changer, args.interface)
        return 0 if iface and changer.scan(iface) else 1

    if args.monitor is not None:
        iface = _resolve_iface(args.monitor, changer, args.interface)
        if not iface or not validate_iface(iface):
            alert(f"No such interface: {iface}", "HIGH"); return 1
        changer.monitor(iface, interval=args.interval); return 0

    if getattr(args, "permanent", None) is not None:
        iface = _resolve_iface(args.permanent, changer, args.interface)
        if iface:
            perm = changer.hardware_permanent(iface)
            current = changer.net.get_mac(iface)
            section(f"Permanent MAC — {iface}")
            print(f"    {color('Current   :', C.CYAN)} {color(current or 'N/A', C.YELLOW)}")
            print(f"    {color('Permanent :', C.CYAN)} {color(perm or 'unavailable', C.GREEN + C.BOLD)}")
            if perm and current and perm != current:
                alert("Interface MAC differs from burned-in address (spoofed or overridden).", "MED")
            print()
        return 0 if iface else 1

    if args.restore is not None:
        iface = _resolve_iface(args.restore, changer, args.interface)
        return 0 if iface and changer.restore(iface) else 1

    if args.ghost is not None:
        iface = _resolve_iface(args.ghost, changer, args.interface)
        return 0 if iface and changer.ghost(iface, vendor=args.vendor) else 1

    if args.rotate is not None:
        iface = _resolve_iface(args.rotate, changer, args.interface)
        if not iface or not validate_iface(iface):
            alert(f"No such interface: {iface}", "HIGH"); return 1
        changer.rotate(iface, interval=args.interval, vendor=args.vendor); return 0

    if args.burn is not None:
        iface = _resolve_iface(args.burn, changer, args.interface)
        return 0 if iface and changer.burn(iface, timer=args.timer, vendor=args.vendor) else 1

    if args.interface and args.mac:
        mac = args.mac if args.mac.lower() != "random" else \
              NetworkEngine.generate_mac(vendor=args.vendor,
                                         real_oui=args.real_oui or args.vendor is not None)
        return 0 if changer.spoof(args.interface, mac, vendor=args.vendor) else 1

    if args.interface or args.mac:
        alert("Give both: -i IFACE and -m MAC (or random).", "HIGH"); return 1
    # No arguments → interactive menu
    main_menu()
    return 0


# ───────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ───────────────────────────────────────────────────────────────────────────────
