import serial
import serial.tools.list_ports

from uart_decoder import decode
from session import get_session as gs

BAUD_RATE = 115200


def choose_port() -> str | None:
    ports = serial.tools.list_ports.comports()
    for n, port in enumerate(ports):
        print(f"[{n}]: {port}")

    if len(ports) == 0:
        print("No serial ports found.")
        return None
    if len(ports) == 1:
        print("Only one port found, using it.")
        return ports[0].device
    return ports[int(input("Select port you wish to use: "))].device


def start_listen():
    port = choose_port()
    if port is None:
        return

    ser = serial.Serial()
    ser.port = port
    ser.baudrate = BAUD_RATE
    # Short timeout so session.tick() runs often enough to flush batches on time.
    ser.timeout = 0.05
    ser.dtr = False
    ser.rts = False
    ser.open()

    session = gs()
    buffer = b""

    try:
        while True:
            # Read whatever has arrived and split it into lines ourselves.
            buffer += ser.read(ser.in_waiting or 1)

            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                if not line.startswith("ADV,"):
                    print(f"[ESP]: {line}")
                    continue
                decode(line.split(",")[1:])  # drop the "ADV"

            session.tick()
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
        session.close()  # flush the last chunk and write a final snapshot

    print(f"\nDone, got {session.count} lines, missed {session.misses} lines.")
