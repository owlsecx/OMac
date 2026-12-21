from __future__ import annotations

from typing import Dict, List

VENDOR_OUIS: Dict[str, List[str]] = {
    "apple":    ["F0:DB:E2", "3C:15:C2", "A8:66:7F", "00:25:00", "00:17:F2",
                 "8C:7B:9D", "BC:9F:EF", "E0:AC:CB", "AC:DE:48"],
    "intel":    ["3C:7D:B1", "60:57:18", "B4:B6:76", "8C:8D:28", "E4:B2:FB",
                 "64:5A:04", "A4:C3:F0", "7C:7A:91"],
    "tp-link":  ["14:DD:A9", "1C:FA:68", "50:3E:AA", "EC:08:6B", "8C:85:90",
                 "C4:E9:84", "54:AF:97", "B0:48:7A"],
    "samsung":  ["8C:77:12", "50:01:BB", "CC:07:AB", "00:26:37", "00:23:76",
                 "78:25:AD", "94:35:0A", "E4:12:1D"],
    "asus":     ["F0:27:65", "00:17:31", "10:BF:48", "90:E6:BA"],
    "huawei":   ["68:96:7B", "00:18:82", "34:6B:D3", "AC:E2:15"],
    "xiaomi":   ["FC:48:EF", "F8:A4:5F", "64:09:80", "58:44:98"],
    "google":   ["10:02:B5", "54:60:09", "94:EB:2C", "D8:49:2F"],
    "cisco":    ["00:00:0C", "00:01:42", "58:97:1E", "68:EF:BD"],
    "dell":     ["00:1A:A0", "14:18:77", "18:03:73", "B0:83:FE"],
    "hp":       ["3C:D9:2B", "B4:99:BA", "00:0D:9D", "FC:15:B4"],
    "realtek":  ["A4:5E:60", "9C:B6:D0", "00:E0:4C"],
}

ALL_REAL_OUIS: List[str] = list({
    oui for ouis in VENDOR_OUIS.values() for oui in ouis
} | {
    "00:1C:42", "00:50:56", "00:0C:29", "08:00:27", "52:54:00",
    "00:16:3E", "B8:27:EB", "A4:5E:60", "9C:B6:D0", "00:50:F2",
})

PROBLEMATIC_DRIVERS = frozenset([
    "rtl88x2bu", "rtl8812au", "rtl8192eu", "rtl8821ce",
    "ath9k_htc",  "iwlwifi",   "brcmfmac",  "mt7601u",
    "r8188eu",    "8821cu",    "rtl8xxxu",
])
