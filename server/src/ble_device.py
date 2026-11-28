from ble_interception import BLE_Interception
class BLE_Device():
    """Corresponds to a device found by the ESP32"""
    def __init__(self):
        self.macs = set()
        self._interceptions: list[BLE_Interception] = []
        pass
    
    def add_interception(self, interception: BLE_Interception):
        self._interceptions.append(interception)
        self.macs.add(interception.address)