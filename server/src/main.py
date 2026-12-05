import argparse
import re
from datetime import datetime

from session import start_session
from uart_listener import start_listen


def main():
    ap = argparse.ArgumentParser(description="BLE survey capture")
    ap.add_argument("--session", "-s",
                    help="session id; reusing an existing id resumes that session "
                         "(default: a new session named after the current time)")
    args = ap.parse_args()

    session_id = args.session or datetime.now().strftime("%Y%m%d_%H%M%S")
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", session_id):
        ap.error("session id may only contain letters, digits, _ and -")

    start_session(session_id)
    start_listen()


if __name__ == "__main__":
    main()
