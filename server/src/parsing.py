from assigned_numbers import ad_type_name, company_name

LOCAL_NAME_TYPES = (0x08, 0x09)  # Shortened / Complete Local Name


def parse_ad(hex_str: str) -> list[tuple[int, bytes]]:
    """
    Parses the raw data from an ad into (ad_type, data) pairs.
    Stops at padding (length 0) or a structure that runs past the end.
    """
    data = bytes.fromhex(hex_str)
    out = []
    i = 0
    while i < len(data):
        length = data[i]
        if length == 0 or i + 1 + length > len(data):
            break
        out.append((data[i + 1], data[i + 2 : i + 1 + length]))
        i += 1 + length
    return out


def parse_raw_data(raw: str) -> dict[str, list]:
    """
    Decodes an advertisement into field name: [values].
    Values are lists because the same AD type could appear more than once in
    one advertisement.
    """
    result: dict[str, list] = {}

    for ad_type, data in parse_ad(raw):
        if ad_type == 0xFF and len(data) >= 2:  # Manufacturer Specific Data
            company_id = int.from_bytes(data[:2], "little")
            result.setdefault("vendor", []).append(company_name(company_id))
            value = data[2:].hex()
        else:
            value = data.hex()

        if ad_type in LOCAL_NAME_TYPES:
            result.setdefault("local_name", []).append(data.decode("utf-8", errors="replace"))

        result.setdefault(ad_type_name(ad_type), []).append(value)

    return result
