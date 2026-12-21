from __future__ import annotations

from typing import Dict

OUI_DB: Dict[str, str] = {
    # Cisco / Networking
    "00:00:0C": "Cisco",            "00:01:42": "Cisco",
    "00:02:17": "Cisco",            "00:0A:B8": "Cisco",
    "58:97:1E": "Cisco",            "68:EF:BD": "Cisco",
    # Dell
    "00:1A:A0": "Dell",             "14:18:77": "Dell",
    "18:03:73": "Dell",             "B0:83:FE": "Dell",
    # HP
    "3C:D9:2B": "HP",               "B4:99:BA": "HP",
    "00:0D:9D": "HP",               "FC:15:B4": "HP",
    # VMware / Hypervisors
    "00:50:56": "VMware",           "00:0C:29": "VMware",
    "00:1C:42": "Parallels",        "52:54:00": "QEMU/KVM",
    "08:00:27": "VirtualBox",       "00:16:3E": "Xen",
    "00:15:5D": "Microsoft Hyper-V","00:0F:4B": "Oracle VirtualBox",
    # Raspberry Pi / IoT
    "B8:27:EB": "Raspberry Pi",     "DC:A6:32": "Raspberry Pi",
    "E4:5F:01": "Raspberry Pi",     "28:CD:C1": "Raspberry Pi",
    "2C:CF:67": "Raspberry Pi",
    # Intel
    "00:1B:21": "Intel",            "3C:7D:B1": "Intel",
    "60:57:18": "Intel",            "B4:B6:76": "Intel",
    "8C:8D:28": "Intel",            "E4:B2:FB": "Intel",
    "64:5A:04": "Intel",            "A4:C3:F0": "Intel",
    "00:22:FB": "Intel",            "7C:7A:91": "Intel",
    # Apple
    "F0:DB:E2": "Apple",            "3C:15:C2": "Apple",
    "A8:66:7F": "Apple",            "00:17:F2": "Apple",
    "88:63:DF": "Apple",            "00:25:00": "Apple",
    "8C:7B:9D": "Apple",            "BC:9F:EF": "Apple",
    "E0:AC:CB": "Apple",            "AC:DE:48": "Apple",
    # TP-Link
    "14:DD:A9": "TP-Link",          "1C:FA:68": "TP-Link",
    "50:3E:AA": "TP-Link",          "EC:08:6B": "TP-Link",
    "8C:85:90": "TP-Link",          "C4:E9:84": "TP-Link",
    "54:AF:97": "TP-Link",          "B0:48:7A": "TP-Link",
    # Samsung
    "8C:77:12": "Samsung",          "50:01:BB": "Samsung",
    "CC:07:AB": "Samsung",          "00:26:37": "Samsung",
    "00:23:76": "Samsung",          "78:25:AD": "Samsung",
    "94:35:0A": "Samsung",          "E4:12:1D": "Samsung",
    # ASUS
    "F0:27:65": "ASUS",             "00:17:31": "ASUS",
    "10:BF:48": "ASUS",             "90:E6:BA": "ASUS",
    # Realtek
    "A4:5E:60": "Realtek",          "9C:B6:D0": "Realtek",
    "00:E0:4C": "Realtek",
    # Huawei
    "68:96:7B": "Huawei",           "00:18:82": "Huawei",
    "34:6B:D3": "Huawei",           "AC:E2:15": "Huawei",
    # Xiaomi
    "FC:48:EF": "Xiaomi",           "F8:A4:5F": "Xiaomi",
    "64:09:80": "Xiaomi",           "58:44:98": "Xiaomi",
    # Google / Nest
    "10:02:B5": "Google",           "54:60:09": "Google",
    "94:EB:2C": "Google",           "D8:49:2F": "Google",
    "18:B4:30": "Nest",             "64:16:66": "Amazon Echo",
    "44:65:0D": "Amazon Echo",      "FC:65:DE": "Amazon Echo",
    "8C:45:00": "Amazon Fire",      "40:B4:CD": "Amazon Fire",
    # Lenovo
    "00:1D:60": "Lenovo",           "28:D2:44": "Lenovo",
    "54:EE:75": "Lenovo",
    # Netgear
    "20:E5:2A": "Netgear",          "9C:3D:CF": "Netgear",
    "A0:21:B7": "Netgear",
    # Linksys
    "20:AA:4B": "Linksys",          "00:23:69": "Linksys",
    # D-Link
    "1C:7E:E5": "D-Link",           "78:54:2E": "D-Link",
    "00:26:5A": "D-Link",
    # Microsoft Surface / Xbox
    "00:50:F2": "Microsoft",        "28:18:78": "Microsoft",
    "7C:1E:52": "Microsoft Xbox",
    # Sony PlayStation
    "00:D9:D1": "Sony PlayStation", "70:9E:29": "Sony",
    # Nintendo
    "00:22:AA": "Nintendo",         "98:B6:E9": "Nintendo Switch",
    # Murata / IoT chips
    "C0:25:E9": "Murata",           "44:91:60": "Murata",
    # Espressif (ESP8266/ESP32)
    "24:62:AB": "Espressif",        "30:AE:A4": "Espressif",
    "84:CC:A8": "Espressif",        "EC:94:CB": "Espressif",
}


def lookup_oui(mac: str) -> str:
    if not mac:
        return "Unknown"
    return OUI_DB.get(mac.upper()[:8], "Unknown")


# ───────────────────────────────────────────────────────────────────────────────
# LOGGER SETUP
