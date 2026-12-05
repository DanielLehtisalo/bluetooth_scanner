import threading
import time
from typing import Callable

from ble_interception import BLE_Interception
from constants import BATCH_LENGTH_MS, SNAPSHOT_EVERY_N_CHUNKS
from snapshot import Snapshotter, UpdateChunk, now_ms
from storage import SessionStorage

# Called after every chunk with (chunk, {device_key: device_dict}) for the
# devices that chunk changed. The server will use this to push updates.
ChunkListener = Callable[[UpdateChunk, dict[str, dict]], None]


class Session:
    def __init__(self, session_id: str):
        self.id = session_id
        self._lock = threading.Lock()
        self._listeners: list[ChunkListener] = []

        self._storage = SessionStorage(session_id)
        snapshot = self._storage.load_latest_snapshot()
        self._snapshotter = Snapshotter(session_id, snapshot)

        replayed = 0
        for chunk in self._storage.iter_chunks(after_seq=self._snapshotter.snapshot.chunk_seq):
            self._snapshotter.apply_chunk(chunk)
            replayed += 1
        if snapshot or replayed:
            print(f"[session] resumed '{session_id}': snapshot at chunk {snapshot.chunk_seq if snapshot else '-'}, "
                  f"replayed {replayed} chunks, {len(self._snapshotter.snapshot.devices)} devices")

        self.last_seq: int | None = None
        self.count = 0
        self.misses = 0
        self.resets = 0

        self._meta = self._storage.read_meta() or {"id": session_id, "created_ms": now_ms(), "runs": []}
        self._meta["runs"].append({"started_ms": now_ms(), "ended_ms": None,
                                   "count": 0, "misses": 0, "resets": 0})
        self._storage.write_meta(self._meta)

        self._chunks_since_snapshot = 0
        self._next_flush = time.monotonic() + BATCH_LENGTH_MS / 1000
        self._closed = False

    def check_seq(self, seq: int) -> None:
        """Track the ESP32 sequence number to detect lost lines and reboots."""
        if self.last_seq is not None:
            if seq <= self.last_seq:
                self.resets += 1
                print(f"Sequence error. Received {seq} after {self.last_seq}. The board might have restarted.")
            elif seq > self.last_seq + 1:
                self.misses += seq - self.last_seq - 1
                print(f"Sequence error. Received {seq} not {self.last_seq + 1}. "
                      f"{seq - self.last_seq - 1} line(s) missed.")
        self.last_seq = seq

    def add_interception(self, inter: BLE_Interception) -> None:
        with self._lock:
            self._snapshotter.add_interception(inter)
            self.count += 1

    def tick(self) -> None:
        now = time.monotonic()
        if now < self._next_flush:
            return
        self._next_flush += BATCH_LENGTH_MS / 1000
        if self._next_flush < now:
            # Fell behind (e.g. the PC was asleep): don't burst-flush to catch up.
            self._next_flush = now + BATCH_LENGTH_MS / 1000
        self.flush()

    def flush(self) -> UpdateChunk:
        """Finish the current chunk, save it, maybe snapshot, notify listeners."""
        with self._lock:
            chunk, changed = self._snapshotter.finalize_update()
            self._storage.append_chunk(chunk)

            self._chunks_since_snapshot += 1
            if self._chunks_since_snapshot >= SNAPSHOT_EVERY_N_CHUNKS:
                self._write_snapshot_locked()

            devices = self._snapshotter.snapshot.devices
            changed_devices = {key: devices[key].to_dict() for key in changed}
            listeners = list(self._listeners)

        # Call listeners outside the lock so a slow client can't block capture.
        for listener in listeners:
            try:
                listener(chunk, changed_devices)
            except Exception as e:
                print(f"[session] listener failed: {e}")
        return chunk

    def _write_snapshot_locked(self) -> None:
        self._storage.write_snapshot(self._snapshotter.snapshot)
        self._chunks_since_snapshot = 0
        run = self._meta["runs"][-1]
        run.update(count=self.count, misses=self.misses, resets=self.resets)
        self._storage.write_meta(self._meta)

    def subscribe(self, listener: ChunkListener) -> dict:
        """Register a listener and return the current snapshot.

        The client should apply chunks with seq > snapshot["chunk_seq"] and
        ignore older ones (a chunk finished just before subscribing can still
        arrive, because listeners run outside the lock).
        """
        with self._lock:
            self._listeners.append(listener)
            return self._snapshotter.snapshot.to_dict()

    def unsubscribe(self, listener: ChunkListener) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def get_snapshot(self) -> dict:
        with self._lock:
            return self._snapshotter.snapshot.to_dict()

    def close(self) -> None:
        """Flush pending interceptions, write a final snapshot, close files."""
        if self._closed:
            return
        self.flush()
        with self._lock:
            self._meta["runs"][-1]["ended_ms"] = now_ms()
            self._write_snapshot_locked()
            self._storage.close()
            self._closed = True

_global_session: Session | None = None

def start_session(session_id: str) -> Session:
    """Create (or resume) the global session. Call once at startup."""
    global _global_session
    if _global_session is not None:
        raise RuntimeError("Session already started")
    _global_session = Session(session_id)
    return _global_session


def get_session() -> Session:
    """Gets the global session."""
    if _global_session is None:
        raise RuntimeError("No session started, call start_session() first")
    return _global_session
