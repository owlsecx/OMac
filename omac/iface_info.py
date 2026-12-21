from __future__ import annotations

class InterfaceInfo:
    __slots__ = ("name", "mac", "driver", "wireless", "supports_spoof",
                 "state", "ip", "vendor", "mtu", "speed", "perm_mac")

    def __init__(self, name: str) -> None:
        self.name          = name
        self.mac           = ""
        self.driver        = "unknown"
        self.wireless      = False
        self.supports_spoof = True
        self.state         = "unknown"
        self.ip            = ""
        self.vendor        = "Unknown"
        self.mtu           = 0
        self.speed         = ""
        self.perm_mac      = ""

    def as_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}
