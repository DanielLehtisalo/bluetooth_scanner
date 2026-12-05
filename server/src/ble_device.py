from constants import RSSI_UNAVAILABLE
from ble_interception import BLE_Interception


class BLE_Device:
    """Summary of a device found by the ESP32."""

    def __init__(self, key: str):
        self.key = key
        """Currently address"""
        self.macs: set[str] = set()
        self.count = 0
        self.first_seen_ms: int | None = None
        self.last_seen_ms: int | None = None
        self.last_rssi: int | None = None
        self.min_rssi: int | None = None
        self.max_rssi: int | None = None
        self.vendors: set[str] = set()
        self.names: set[str] = set()
        self.event_types: set[str] = set()
        self.static_address = False

    def add_interception(self, inter: BLE_Interception):
        self.count += 1
        self.macs.add(inter.address)

        if self.first_seen_ms is None:
            self.first_seen_ms = inter.time_ms
        self.last_seen_ms = inter.time_ms

        if inter.rssi != RSSI_UNAVAILABLE:
            self.last_rssi = inter.rssi
            self.min_rssi = inter.rssi if self.min_rssi is None else min(self.min_rssi, inter.rssi)
            self.max_rssi = inter.rssi if self.max_rssi is None else max(self.max_rssi, inter.rssi)

        self.vendors.update(inter.data.get("vendor", []))
        self.names.update(inter.data.get("local_name", []))
        self.event_types.add(inter.event_type_name)
        self.static_address = inter.static_address

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "macs": sorted(self.macs),
            "count": self.count,
            "first_seen_ms": self.first_seen_ms,
            "last_seen_ms": self.last_seen_ms,
            "last_rssi": self.last_rssi,
            "min_rssi": self.min_rssi,
            "max_rssi": self.max_rssi,
            "vendors": sorted(self.vendors),
            "names": sorted(self.names),
            "event_types": sorted(self.event_types),
            "static_address": self.static_address,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BLE_Device":
        dev = cls(d["key"])
        dev.macs = set(d["macs"])
        dev.count = d["count"]
        dev.first_seen_ms = d["first_seen_ms"]
        dev.last_seen_ms = d["last_seen_ms"]
        dev.last_rssi = d["last_rssi"]
        dev.min_rssi = d["min_rssi"]
        dev.max_rssi = d["max_rssi"]
        dev.vendors = set(d["vendors"])
        dev.names = set(d["names"])
        dev.event_types = set(d["event_types"])
        dev.static_address = d["static_address"]
        return dev
