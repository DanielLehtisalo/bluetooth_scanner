from pathlib import Path

import yaml

ASSIGNED_NUMBERS_DIR = Path(__file__).parent / "assigned_numbers"

EVENT_TYPES = {
    0: "ADV_IND",
    1: "ADV_DIRECT_IND",
    2: "ADV_SCAN_IND",
    3: "ADV_NONCONN_IND",
    4: "SCAN_RSP",
}

ADDR_TYPES = {
    0x00: "BLE_ADDR_TYPE_PUBLIC",
    0x01: "BLE_ADDR_TYPE_RANDOM",
    0x02: "BLE_ADDR_TYPE_RPA_PUBLIC",
    0x03: "BLE_ADDR_TYPE_RPA_RANDOM",
}


def load_assigned_numbers(path: Path, key_field: str = "value") -> dict[int, str]:
    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f)

    (entries,) = doc.values()

    table: dict[int, str] = {}
    for entry in entries:
        value = entry[key_field]
        if isinstance(value, str):
            value = int(value, 0)
        table[value] = entry["name"]
    return table


AD_TYPES = load_assigned_numbers(ASSIGNED_NUMBERS_DIR / "ad_types.yaml")
COMPANY_IDENTIFIERS = load_assigned_numbers(ASSIGNED_NUMBERS_DIR / "company_identifiers.yaml")


def ad_type_name(value: int) -> str:
    return AD_TYPES.get(value, f"0x{value:02X}")


def company_name(value: int) -> str:
    return COMPANY_IDENTIFIERS.get(value, f"0x{value:04X}")  # company IDs are 16-bit
