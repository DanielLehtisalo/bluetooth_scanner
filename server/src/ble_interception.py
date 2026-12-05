from dataclasses import dataclass, field

from assigned_numbers import EVENT_TYPES, ADDR_TYPES
from parsing import parse_raw_data


@dataclass
class BLE_Interception:
    """One advertisement received by the ESP32."""
    time_ms: int
    esp_seq: int
    event_type: int
    address_type: int
    address: str
    direct_address_type: int
    direct_address: str
    rssi: int # 127 = unavailable
    raw_data: str

    # Purposefully not saved.
    data: dict[str, list] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        self.data = parse_raw_data(self.raw_data)

    @property
    def event_type_name(self) -> str:
        return EVENT_TYPES.get(self.event_type, f"UNKNOWN({self.event_type})")

    @property
    def address_type_name(self) -> str:
        return ADDR_TYPES.get(self.address_type, f"UNKNOWN({self.address_type})")

    @property
    def direct_address_type_name(self) -> str:
        return ADDR_TYPES.get(self.direct_address_type, f"UNKNOWN({self.direct_address_type})")

    @property
    def static_address(self) -> bool:
        """True if the address doesn't change over time."""
        ## 11 random static.
        if self.address_type == 0x00: # Non resolvable private
            return True
        if self.address_type == 0x01: # Resolvable private
            msb = int(self.address[:2], 16)
            return (msb >> 6) == 0b11
        return False

    def to_dict(self) -> dict:
        return {
            "time_ms": self.time_ms,
            "esp_seq": self.esp_seq,
            "event_type": self.event_type,
            "address_type": self.address_type,
            "address": self.address,
            "direct_address_type": self.direct_address_type,
            "direct_address": self.direct_address,
            "rssi": self.rssi,
            "raw_data": self.raw_data,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BLE_Interception":
        return cls(**d)
