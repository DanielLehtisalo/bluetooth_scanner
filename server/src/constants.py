from pathlib import Path

BATCH_LENGTH_MS = 1000
"""How long a batch (update chunk) should be in milliseconds."""

SNAPSHOT_EVERY_N_CHUNKS = 30
"""Write a snapshot to disk after this many chunks (30 x 1 s = every 30 s)."""

SESSIONS_DIR = Path(__file__).parent / "sessions"
"""Root folder for saved sessions. One subfolder per session id."""

RSSI_UNAVAILABLE = 127
"""As defined in ble_gap.h: rssi == 127 means the value is unavailable."""
