import time
from dataclasses import dataclass

from ble_device import BLE_Device
from ble_interception import BLE_Interception


def now_ms() -> int:
    return int(time.time() * 1000)


@dataclass
class Snapshot:
    """Device state after applying every chunk with seq <= chunk_seq.

    chunk_seq == -1 means the empty state before any chunk.
    A client that has this snapshot needs the chunks with seq > chunk_seq.
    """
    session_id: str
    chunk_seq: int
    created_ms: int
    devices: dict[str, BLE_Device]

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "chunk_seq": self.chunk_seq,
            "created_ms": self.created_ms,
            "devices": {key: dev.to_dict() for key, dev in self.devices.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Snapshot":
        return cls(
            session_id=d["session_id"],
            chunk_seq=d["chunk_seq"],
            created_ms=d["created_ms"],
            devices={key: BLE_Device.from_dict(dev) for key, dev in d["devices"].items()},
        )


@dataclass
class UpdateChunk:
    seq: int
    t_start_ms: int
    t_end_ms: int
    interceptions: list[BLE_Interception]

    def to_dict(self) -> dict:
        return {
            "seq": self.seq,
            "t_start_ms": self.t_start_ms,
            "t_end_ms": self.t_end_ms,
            "interceptions": [i.to_dict() for i in self.interceptions],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "UpdateChunk":
        return cls(
            seq=d["seq"],
            t_start_ms=d["t_start_ms"],
            t_end_ms=d["t_end_ms"],
            interceptions=[BLE_Interception.from_dict(i) for i in d["interceptions"]],
        )


class Snapshotter:
    """Holds the live state: the current snapshot plus the chunk being filled."""

    def __init__(self, session_id: str, snapshot: Snapshot | None = None):
        self.snapshot = snapshot or Snapshot(session_id, -1, now_ms(), {})
        self._pending: list[BLE_Interception] = []
        self._chunk_start_ms = now_ms()

    def add_interception(self, inter: BLE_Interception):
        self._pending.append(inter)

    def apply_chunk(self, chunk: UpdateChunk) -> set[str]:
        """Apply a chunk to the snapshot."""
        changed: set[str] = set()
        for inter in chunk.interceptions:
            key = inter.address
            device = self.snapshot.devices.get(key)
            if device is None:
                device = BLE_Device(key)
                self.snapshot.devices[key] = device
            device.add_interception(inter)
            changed.add(key)
        self.snapshot.chunk_seq = chunk.seq
        return changed

    def finalize_update(self) -> tuple[UpdateChunk, set[str]]:
        """Close the current chunk, apply it, and start a new one."""
        end = now_ms()
        chunk = UpdateChunk(
            seq=self.snapshot.chunk_seq + 1,
            t_start_ms=self._chunk_start_ms,
            t_end_ms=end,
            interceptions=self._pending,
        )
        # Starts a new list instead of clearing the old one. Since the finished chunk
        # still references the old list.
        self._pending = []
        self._chunk_start_ms = end

        changed = self.apply_chunk(chunk)
        return chunk, changed
