from ble_interception import BLE_Interception
from ble_device import BLE_Device

from pathlib import Path
from heapq import nlargest

BASE_DIR = Path(__file__).resolve().parent.parent

class Session:
    def __init__(self):
        self.misses = 0
        self.count = 0
        self.last_seq = None
        self._devices: dict[str, BLE_Device] = dict[str, BLE_Device]()
        pass

    def add_interception(self, inter: BLE_Interception):
        self.count += 1

        if inter.address not in self._devices:
            new_device = BLE_Device()
            new_device.add_interception(inter)
            self._devices[inter.address] = new_device

            print(f"New mac seen: {inter.address}")
        else:
            self._devices[inter.address].add_interception(inter)
        
        if(self.count % 100 == 0):
            print("5 most active devices:")
            for device in nlargest(5, self._devices.values(), key=lambda device: len(device._interceptions)):
                print(f"{device.macs} has {len(device._interceptions)} interceptions. ({device._interceptions[0].data.get("vendor", "Unknown")}) ({"static" if (device._interceptions[0].static_address) else "random"})")
            




_global_session = None
def get_session():
    """Gets the global session"""
    global _global_session
    if _global_session is None:
        _global_session = Session()
    return _global_session