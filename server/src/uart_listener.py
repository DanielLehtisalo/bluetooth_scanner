import serial.tools.list_ports
import serial

from uart_decoder import decode
from session import get_session as gs

BAUD_RATE = 115200

def start_listen():
    ports = serial.tools.list_ports.comports()
    n = 0
    for port in ports:
        print(f"[{n}]: {port}")
        n += 1

    port = None
    if n == 1:
        port = ports[0]
        print("Only one port found, using it.")
    elif n==0:
        print("No serial ports found.")
    else:
        port = ports[int(input("Select port you wish to use: "))]

    ser = serial.Serial()
    ser.port = port.name
    ser.baudrate = BAUD_RATE
    ser.timeout = 1
    ser.dtr = False
    ser.rts = False
    ser.open()

    try:
        while True:
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode("utf-8", errors="replace").strip()
            if not line.startswith("ADV"):
                print(f"[ESP]: {line}")
                continue
            parts = line.split(",")[1:] # Drop the "ADV"

            decode(parts)
    except KeyboardInterrupt:
        ser.close()
    finally:
        ser.close()

    print(f"\nDone, got {gs().count} lines, missed {gs().misses} lines.")