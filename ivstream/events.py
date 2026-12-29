"""Keeps the event history in SQLite, with a picture for every event."""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path

import cv2
import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    created_at REAL NOT NULL,
    camera_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL
)
"""


class EventStore:
    def __init__(self, data_dir: Path) -> None:
        # Cameras write from their own threads and the web server reads.
        self._lock = threading.Lock()
        self._pictures = data_dir / "snapshots"
        self._pictures.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(data_dir / "events.db", check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute(SCHEMA)

    def add(self, camera_id: str, kind: str, message: str, frame: np.ndarray | None = None) -> int:
        with self._lock, self._db:
            event_id = self._db.execute(
                "INSERT INTO events (created_at, camera_id, kind, message) VALUES (?, ?, ?, ?)",
                (time.time(), camera_id, kind, message),
            ).lastrowid
        if frame is not None:
            ok, jpeg = cv2.imencode(".jpg", frame)
            if ok:
                self._picture_path(event_id).write_bytes(jpeg.tobytes())
        return event_id

    def recent(self, limit: int = 50, camera_id: str | None = None) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM events WHERE :camera IS NULL OR camera_id = :camera"
                " ORDER BY id DESC LIMIT :limit",
                {"camera": camera_id, "limit": limit},
            ).fetchall()
        return [{**dict(row), "has_picture": self.picture(row["id"]) is not None} for row in rows]

    def picture(self, event_id: int) -> Path | None:
        path = self._picture_path(event_id)
        return path if path.is_file() else None

    def close(self) -> None:
        self._db.close()

    def _picture_path(self, event_id: int) -> Path:
        return self._pictures / f"{event_id}.jpg"
