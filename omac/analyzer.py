from __future__ import annotations

import hashlib
import re

from .colours import C, color
from .oui import lookup_oui
from .ui_primitives import alert, print_header, section

class MACAnalyzer:
    @staticmethod
    def analyze(mac: str) -> bool:
        print_header(f"MAC Analysis  —  {mac.upper()}", "Deep decode & stealth score")

        if not re.match(r"^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$", mac, re.I):
            alert(f"Invalid MAC address format: {mac}", "HIGH")
            return False

        mac    = mac.lower()
        parts  = mac.split(":")
        first  = int(parts[0], 16)
        oui    = ":".join(parts[:3]).upper()
        nic    = ":".join(parts[3:]).upper()
        vendor = lookup_oui(mac)

        # Flags
        is_local = bool(first & 0x02)
        is_mcast = bool(first & 0x01)
        is_ucast = not is_mcast

        # Stealth score (0–10)
        score = 0
        reasons_good = []
        reasons_bad  = []

        if is_local:
            score += 3
            reasons_good.append("Locally administered (bit 1 set)")
        else:
            reasons_bad.append("Universally administered — hardware-bound, traceable")

        if vendor == "Unknown":
            score += 3
            reasons_good.append("OUI not in vendor database — anonymous")
        else:
            reasons_bad.append(f"OUI maps to known vendor: {vendor}")

        if is_ucast:
            score += 2
            reasons_good.append("Unicast — valid for network use")
        else:
            reasons_bad.append("Multicast bit set — may cause routing issues")

        if parts[0] in ["02", "06", "0a", "0e"]:
            score += 2
            reasons_good.append("First byte is a canonical locally-admin value")

        score = min(score, 10)
        filled = int(score / 10 * 30)
        bar_full = "█" * filled + "░" * (30 - filled)
        bar_clr  = C.GREEN if score >= 7 else (C.YELLOW if score >= 4 else C.RED)
        rating   = "EXCELLENT" if score >= 8 else "GOOD" if score >= 6 else \
                   "FAIR"      if score >= 4 else "POOR"

        # Fingerprint (hash of MAC for reference)
        fp = hashlib.sha256(mac.encode()).hexdigest()[:12].upper()

        section("Structural Breakdown")
        print(f"    {color('Full MAC     :', C.CYAN)} {color(mac.upper(), C.WHITE + C.BOLD)}")
        print(f"    {color('OUI (3-byte)  :', C.CYAN)} {color(oui, C.WHITE)}")
        print(f"    {color('NIC  (3-byte) :', C.CYAN)} {color(nic, C.WHITE)}")
        print(f"    {color('Vendor Match  :', C.CYAN)} {color(vendor, C.YELLOW if vendor != 'Unknown' else C.GREEN)}")
        print(f"    {color('Fingerprint   :', C.CYAN)} {color(fp, C.DIM)}")

        section("Bit Flags")
        print(f"    {color('Bit 0  I/G :', C.CYAN)} "
              f"{color('Individual / Unicast  ✔', C.GREEN) if is_ucast else color('Group / Multicast  ✘', C.RED)}")
        print(f"    {color('Bit 1  U/L :', C.CYAN)} "
              f"{color('Locally Administered (spoofed)  ✔', C.GREEN) if is_local else color('Universally Administered (hardware)  △', C.YELLOW)}")
        print(f"    {color('First Byte :', C.CYAN)} 0x{first:02X}  "
              f"{color(f'binary: {first:08b}', C.DIM)}")

        section(f"Stealth Score  —  {score}/10  [{rating}]")
        print(f"    {color(bar_full, bar_clr)}  {color(f'{score}/10', bar_clr + C.BOLD)}")
        print()
        for r in reasons_good:
            print(color(f"    ✔  {r}", C.GREEN))
        for r in reasons_bad:
            print(color(f"    ✘  {r}", C.RED))

        if score < 7:
            section("Improvement Suggestions")
            if not is_local:
                print(color("  │  • Set first byte to 02/06/0A/0E for local-admin flag", C.WHITE))
            if vendor != "Unknown":
                print(color(f"  │  • OUI '{oui}' maps to {vendor} — use a random prefix", C.WHITE))
            if is_mcast:
                print(color("  │  • Multicast bit (LSB) is set — clear it for normal traffic", C.WHITE))
            print(color("  │  • Run:  sudo omac -i <iface> -m random", C.DIM))
        print()
        return True


# ───────────────────────────────────────────────────────────────────────────────
# MAC CHANGER (orchestrator)
# ───────────────────────────────────────────────────────────────────────────────
