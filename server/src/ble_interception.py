from assigned_numbers import EVENT_TYPES, ADDR_TYPES
from parsing import parse_raw_data

class BLE_Interception:
    def __init__(self, time, event_type: int, addr_type: int, addr, dir_addr_type: int, dir_addr, rssi, raw_data):
        self.server_time = time
        self.event_type = EVENT_TYPES[event_type]
        self.address_type = ADDR_TYPES[addr_type]
        self.address = addr
        self.direct_address_type = ADDR_TYPES[dir_addr_type]
        self.direct_address = dir_addr
        self.rssi = rssi
        self.data = parse_raw_data(raw_data)
        self.static_address = addr_type == 0x00