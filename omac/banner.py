from __future__ import annotations

from .colours import C, color
from .constants import __author__, __codename__, __version__, __website__
from .ui_primitives import hr

def banner() -> None:
    grad = [
        C.rgb(0, 200, 255), C.rgb(0, 180, 240), C.rgb(0, 160, 220),
        C.rgb(0, 140, 200), C.rgb(0, 120, 180), C.rgb(0, 100, 160),
    ]
    art = [
        r"   ██████╗ ███╗   ███╗ █████╗  ██████╗",
        r"  ██╔═══██╗████╗ ████║██╔══██╗██╔════╝",
        r"  ██║   ██║██╔████╔██║███████║██║      ",
        r"  ██║   ██║██║╚██╔╝██║██╔══██║██║      ",
        r"  ╚██████╔╝██║ ╚═╝ ██║██║  ██║╚██████╗ ",
        r"   ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═╝ ╚═════╝",
    ]
    print()
    for i, line in enumerate(art):
        print(grad[i % len(grad)] + line + C.RESET)
    print()
    print(color(f"  MAC Address Management Suite  v{__version__}  [{__codename__}]", C.MAGENTA + C.BOLD))
    print(color("  Spoof · Restore · Rotate · Ghost · Analyze · Schedule · Export", C.WHITE))
    print()
    print(
        color("  Author  : ", C.DIM) + color(__author__, C.CYAN) +
        color("   │   ", C.DIM) +
        color("Website : ", C.DIM) + color(__website__, C.CYAN) +
        color("   │   ", C.DIM) +
        color(f"Platform : Debian Linux", C.DIM)
    )
    hr("─", 70)
    print()


# ───────────────────────────────────────────────────────────────────────────────
# HELP DISPLAY
# ───────────────────────────────────────────────────────────────────────────────
def show_help() -> None:
    W = 70
    print()
    print(color("╔" + "═" * W + "╗", C.CYAN))
    title = f"OMac v{__version__} — Complete Reference"
    pad = W - len(title) - 2
    print(color("║", C.CYAN) + color(f"  {title}" + " " * pad, C.BOLD + C.WHITE) + color("║", C.CYAN))
    print(color("╠" + "═" * W + "╣", C.CYAN))

    def _row(text: str, clr: str = C.WHITE) -> None:
        text = f"  {text}"
        p = W - len(text)
        print(color("║", C.CYAN) + color(text + " " * max(p, 0), clr) + color("║", C.CYAN))

    def _blank() -> None:
        print(color("║", C.CYAN) + " " * W + color("║", C.CYAN))

    def _head(title: str) -> None:
        _blank()
        text = f"  ┌─ {title}"
        p = W - len(text)
        print(color("║", C.CYAN) + color(text + " " * max(p, 0), C.YELLOW + C.BOLD) + color("║", C.CYAN))

    _head("SYNOPSIS")
    _row("omac [OPTIONS]  |  sudo omac -i <iface> -m random")

    _head("CORE SPOOFING")
    _row("sudo omac -i wlan0 -m random                   # random locally-admin MAC")
    _row("sudo omac -i wlan0 -m random --vendor intel    # Intel OUI prefix")
    _row("sudo omac -i eth0  -m 00:11:22:33:44:55        # custom MAC")
    _row("sudo omac -i wlan0 -m random -r                # real OUI from database")

    _head("POWER MODES")
    _row("--ghost   <iface>   MAC spoof + ARP flush + DNS flush + lease renewal")
    _row("--rotate  <iface>   Auto-rotate MAC every -n seconds (Ctrl+C to stop)")
    _row("--burn    <iface>   Change MAC, auto-restore after -t seconds")
    _row("--restore <iface>   Restore hardware/saved original MAC")
    _row("--monitor <iface>   Live MAC monitor — alert on external changes")

    _head("ANALYSIS & INTELLIGENCE")
    _row("--analyze  <mac>    Deep decode: OUI, flags, stealth score, fingerprint")
    _row("--scan              Scan LAN and show all MACs with vendor info")
    _row("--check    <iface>  Full interface capability report")
    _row("--list              List all interfaces with status table")

    _head("PROFILES")
    _row("--profile save   <name>   Save current iface+MAC as a named profile")
    _row("--profile load   <name>   Apply a saved profile")
    _row("--profile delete <name>   Remove a saved profile")
    _row("--profile list            List all saved profiles")

    _head("HISTORY & EXPORT")
    _row("--history              Full MAC change history (last 50)")
    _row("--history <iface>      History for one interface")
    _row("--history clear        Delete entire history")
    _row("--export json          Export history to JSON file")
    _row("--export csv           Export history to CSV file")
    _row("--export html          Export history as a page")

    _head("OPTIONS")
    _row("-i, --interface   <name>     Target network interface")
    _row("-m, --mac         <mac|random>  Target MAC or 'random'")
    _row("-r, --real-oui              Use a real OUI from the database")
    _row("-v, --vendor      <name>    Vendor preset: apple intel tp-link samsung")
    _row("                            asus huawei xiaomi google cisco dell hp")
    _row("-n, --interval    <secs>    Rotation interval (default 60)")
    _row("-t, --timer       <secs>    Burn restore timer (default 300)")
    _row("    --force                 Force change even on problematic drivers")
    _row("    --dry-run               Show the change without making it")
    _row("    --permanent   <name>    Show the built-in address of the card")
    _row("    --no-confirm            Skip all confirmation prompts")
    _row("    --verbose               Debug output to stderr")
    _row("    --version               Show version and exit")
    _row("    --no-color              Disable ANSI color output")

    _head("EXAMPLES")
    _row("sudo omac -i wlan0 --ghost")
    _row("sudo omac -i wlan0 --rotate -n 120 --vendor apple")
    _row("sudo omac -i eth0  --burn   -t 600")
    _row("sudo omac --analyze 00:1A:2B:3C:4D:5E")
    _row("sudo omac --history wlan0 --export csv")
    _row("sudo omac --profile save home -i wlan0")
    _row("sudo omac --monitor wlan0")

    _head("DISCLAIMER")
    _row("For authorized use only. MAC spoofing may violate network policies.")
    _row("The author assumes no liability for misuse.")
    _blank()

    print(color("╚" + "═" * W + "╝", C.CYAN))
    print()


# ───────────────────────────────────────────────────────────────────────────────
# PERSISTENT CONFIGURATION
# ───────────────────────────────────────────────────────────────────────────────
