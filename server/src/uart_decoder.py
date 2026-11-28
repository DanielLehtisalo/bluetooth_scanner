from ble_interception import BLE_Interception

from datetime import datetime, timezone

from session import get_session as gs

"""
As defined in ble_gap.h
rssi == 127: unavailable
"""
FIELDS = [
    "seq", "event_type", "addr_type", "mac",
    "direct_addr_type", "direct_mac", "rssi", "data_len", "adv_hex",
]



def decode(parts) -> bool:
    """Decodes a uart message and sends it over to the session."""
    server_time = datetime.now(timezone.utc).isoformat(timespec="milliseconds")

    if len(parts) != len(FIELDS):
        print("Incorrect field count.")
        return False
    rec = dict(zip(FIELDS, parts))

    try:
        seq = int(rec["seq"])
        ok = len(rec["adv_hex"]) == 2 * int(rec["data_len"])
    except:
        ok = False
    if not ok:
        print("Data length doesn't match expected length.")
        return False

    # Checking sequence numbers
    last_seq = gs().last_seq
    if last_seq is not None:
        if last_seq > seq:
            print(f"Sequence error. Received {seq} not {last_seq + 1}. The board might have restarted.")
        elif seq > last_seq + 1:
            gs().misses += seq - last_seq - 1
            print(f"Sequence error. Received {seq} not {last_seq + 1}. A line was probably missed.")
    gs().last_seq = seq

    gs().add_interception(BLE_Interception( 
        server_time,
        int(rec["event_type"]),
        int(rec["addr_type"]),
        rec["mac"],
        int(rec["direct_addr_type"]),
        rec["direct_mac"],
        rec["rssi"],
        rec["adv_hex"]
    ))
    return True