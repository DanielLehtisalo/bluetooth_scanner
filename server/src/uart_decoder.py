import time

from ble_interception import BLE_Interception
from session import get_session as gs

FIELDS = [
    "seq", "event_type", "addr_type", "mac",
    "direct_addr_type", "direct_mac", "rssi", "data_len", "adv_hex",
]


def decode(parts: list[str]) -> bool:
    """Decodes a uart message and sends it over to the session."""
    time_ms = int(time.time() * 1000)

    if len(parts) != len(FIELDS):
        print(f"Incorrect field count ({len(parts)}, expected {len(FIELDS)}).")
        return False
    rec = dict(zip(FIELDS, parts))

    try:
        seq = int(rec["seq"])
        inter = BLE_Interception(
            time_ms=time_ms,
            esp_seq=seq,
            event_type=int(rec["event_type"]),
            address_type=int(rec["addr_type"]),
            address=rec["mac"],
            direct_address_type=int(rec["direct_addr_type"]),
            direct_address=rec["direct_mac"],
            rssi=int(rec["rssi"]),
            raw_data=rec["adv_hex"],
        )
        data_len = int(rec["data_len"])
    except ValueError as e:  # bad number or bad hex in a garbled line
        print(f"Could not parse line: {e}")
        return False

    if len(rec["adv_hex"]) != 2 * data_len:
        print("Data length doesn't match expected length.")
        return False

    gs().check_seq(seq)
    gs().add_interception(inter)
    return True
