"""Reads frames from RTSP cameras, USB cameras and video files."""

from __future__ import annotations

import logging
import re
import threading

import cv2
import numpy as np

from .demo import DemoCapture

log = logging.getLogger(__name__)

MAX_RETRY_DELAY = 30.0


def open_capture(source: str):
    if source == "demo://conveyor":
        return DemoCapture()
    if source.isdigit():
        return cv2.VideoCapture(int(source))
    return cv2.VideoCapture(source)


def without_password(source: str) -> str:
    return re.sub(r"//[^/]*@", "//***@", source)


class FrameReader:
    """Reads a source in the background and keeps only the newest frame.

    Analysis can be slower than the camera. Dropping old frames keeps the
    picture live instead of letting a delay build up.
    """

    def __init__(self, source: str, opener=open_capture) -> None:
        self.source = source
        self.connected = False
        self._opener = opener
        self._changed = threading.Condition()
        self._stop = threading.Event()
        self._frame: np.ndarray | None = None
        self._sequence = 0
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5)

    def wait_for_frame(self, after: int, timeout: float = 1.0):
        """Return (sequence, frame) newer than `after`, or None on timeout."""
        with self._changed:
            if not self._changed.wait_for(lambda: self._sequence > after, timeout):
                return None
            return self._sequence, self._frame

    def _publish(self, frame: np.ndarray) -> None:
        with self._changed:
            self._frame = frame
            self._sequence += 1
            self._changed.notify_all()

    def _run(self) -> None:
        delay = 1.0
        while not self._stop.is_set():
            if self._read_until_lost():
                delay = 1.0
            if self._stop.is_set():
                break
            log.warning("No picture from %s, trying again in %.0f s", without_password(self.source), delay)
            self._stop.wait(delay)
            delay = min(delay * 2, MAX_RETRY_DELAY)

    def _read_until_lost(self) -> bool:
        """Read until the stream ends. Return True if it gave any frame."""
        capture = self._opener(self.source)
        got_frame = False
        try:
            while not self._stop.is_set():
                ok, frame = capture.read()
                if not ok:
                    break
                got_frame = self.connected = True
                self._publish(frame)
        finally:
            self.connected = False
            capture.release()
        return got_frame
