import json
import os
from pathlib import Path
from typing import Iterator

from constants import SESSIONS_DIR
from snapshot import Snapshot, UpdateChunk

SNAPSHOT_PREFIX = "snapshot_"


def _write_json_atomic(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class SessionStorage:
    def __init__(self, session_id: str, root: Path = SESSIONS_DIR):
        self.dir = Path(root) / session_id
        self.snapshot_dir = self.dir / "snapshots"
        self.chunks_path = self.dir / "chunks.jsonl"
        self.meta_path = self.dir / "meta.json"

        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self._repair_chunk_log()
        self._chunks_file = open(self.chunks_path, "a", encoding="utf-8")

    def _repair_chunk_log(self) -> None:
        if not self.chunks_path.exists():
            return
        with open(self.chunks_path, "rb+") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            if size == 0:
                return
            f.seek(size - 1)
            if f.read(1) == b"\n":
                return  # log is complete

            pos = size
            block = 4096
            while pos > 0:
                start = max(0, pos - block)
                f.seek(start)
                buf = f.read(pos - start)
                nl = buf.rfind(b"\n")
                if nl != -1:
                    cut = start + nl + 1
                    break
                pos = start
            else:
                cut = 0  # no complete line at all

            print(f"[storage] chunk log ended with a partial line, truncating {size - cut} bytes")
            f.truncate(cut)

    def append_chunk(self, chunk: UpdateChunk) -> None:
        self._chunks_file.write(json.dumps(chunk.to_dict(), separators=(",", ":")) + "\n")
        self._chunks_file.flush()
        os.fsync(self._chunks_file.fileno())

    def iter_chunks(self, after_seq: int = -1) -> Iterator[UpdateChunk]:
        """Yield chunks with seq > after_seq, in order. Skips unreadable lines."""
        if not self.chunks_path.exists():
            return
        with open(self.chunks_path, encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    print(f"[storage] skipping corrupt chunk log line {line_no}")
                    continue
                if d["seq"] > after_seq:
                    yield UpdateChunk.from_dict(d)

    def write_snapshot(self, snapshot: Snapshot) -> Path:
        path = self.snapshot_dir / f"{SNAPSHOT_PREFIX}{snapshot.chunk_seq:08d}.json"
        _write_json_atomic(path, snapshot.to_dict())
        return path

    def list_snapshots(self) -> list[Path]:
        """Snapshot files, oldest first. Zero-padded names sort correctly."""
        return sorted(self.snapshot_dir.glob(f"{SNAPSHOT_PREFIX}*.json"))

    def load_latest_snapshot(self) -> Snapshot | None:
        for path in reversed(self.list_snapshots()):
            try:
                with open(path, encoding="utf-8") as f:
                    return Snapshot.from_dict(json.load(f))
            except (json.JSONDecodeError, KeyError) as e:
                print(f"[storage] skipping unreadable snapshot {path.name}: {e}")
        return None

    def read_meta(self) -> dict | None:
        if not self.meta_path.exists():
            return None
        with open(self.meta_path, encoding="utf-8") as f:
            return json.load(f)

    def write_meta(self, meta: dict) -> None:
        _write_json_atomic(self.meta_path, meta)

    def close(self) -> None:
        self._chunks_file.close()
