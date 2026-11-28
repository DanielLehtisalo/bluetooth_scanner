from assigned_numbers import ad_type_name, company_name

def parse_ad(hex):
    """
    Parses the raw data from an ad into key value pairs:
    key: ad_type
    value: data
    """
    data = bytes.fromhex(hex)
    out = []
    i = 0
    while i < len(data):
        length = data[i]
        if length == 0 or i + 1 + length > len(data):
            break
        out.append((data[i+1], data[i+2 : i + 1 + length]))
        i += 1 + length
    return out

def parse_raw_data(raw) -> dict[str, list]:
    result: dict[str, list] = dict[str, list]()

    for ad_type, data in parse_ad(raw):
        name = ad_type_name(ad_type)
        if ad_type == 0xFF: # Manufacturer Specific Data
            vendor_name = company_name(int.from_bytes(data[:2], "little"))
            result["vendor"] = vendor_name
            parsed_data = [data[2:].hex()]
        else:
            parsed_data = [data.hex()]
        result[name] = parsed_data

    return result