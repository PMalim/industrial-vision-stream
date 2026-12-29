"""Connects one camera with its analysis, events and output picture."""

from __future__ import annotations

import logging
import threading
import time

import cv2
import numpy as np

from .config import CameraConfig, Point
from .events import EventStore
from .health import HealthCheck
from .motion import MotionDetector
from .source import FrameReader
from .tracking import LineCounter, Track, Tracker
from .zones import ZoneWatcher

log = logging.getLogger(__name__)

GREEN = (80, 200, 90)
AMBER = (0, 190, 255)
RED = (60, 60, 235)

HEALTH_FRAMES = 5


class CameraPipeline:
    def __init__(self, config: CameraConfig, events: EventStore) -> None:
        self.config = config
        self.health = "offline"
        self._events = events
        self._pending_health = ("offline", 0)
        self._reader = FrameReader(config.source)
        self._detector = MotionDetector(config.min_area)
        self._tracker = Tracker()
        self._health_check = HealthCheck()
        self._counter: LineCounter | None = None
        self._zones: list[ZoneWatcher] = []
        self._size: tuple[int, int] | None = None
        self._objects = 0
        self._jpeg: bytes | None = None
        self._jpeg_number = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name=config.id, daemon=True)

    def start(self) -> None:
        self._reader.start()
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._reader.stop()
        self._thread.join(timeout=5)

    @property
    def picture(self) -> tuple[int, bytes | None]:
        """The newest JPEG and its number."""
        return self._jpeg_number, self._jpeg

    def status(self) -> dict:
        return {
            "id": self.config.id,
            "name": self.config.name,
            "health": self.health,
            "objects": self._objects,
            "forward": self._counter.forward if self._counter else None,
            "backward": self._counter.backward if self._counter else None,
            "zones": [{"name": zone.name, "occupied": zone.occupied} for zone in self._zones],
        }

    def _run(self) -> None:
        sequence = 0
        while not self._stop.is_set():
            started = time.monotonic()
            result = self._reader.wait_for_frame(sequence)
            if result is None:
                if not self._reader.connected:
                    self._set_health("offline", None)
                continue
            sequence, frame = result
            try:
                self.process(frame, started)
            except Exception:
                # One bad frame must not end the whole camera.
                log.exception("%s: could not process a frame", self.config.id)
            self._stop.wait(max(0.0, 1 / self.config.fps - (time.monotonic() - started)))

    def process(self, frame: np.ndarray, now: float) -> None:
        frame = self._resize(frame)
        if self._size != frame.shape[:2]:
            self._set_up_geometry(frame)

        self._confirm_health(self._health_check.check(frame, now), frame)
        tracks = self._tracker.update(self._detector.detect(frame))
        crossings = self._counter.update(tracks) if self._counter else []
        intruders = [(zone, track) for zone in self._zones for track in zone.update(tracks)]
        self._objects = len(tracks)

        picture = self._draw(frame.copy(), tracks)
        for track, direction in crossings:
            self._add_event("crossing", f"Object {track.id} crossed the line {direction}", picture)
        for zone, track in intruders:
            self._add_event("zone", f"Object {track.id} entered {zone.name}", picture)

        ok, jpeg = cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            self._jpeg = jpeg.tobytes()
            self._jpeg_number += 1

    def _resize(self, frame: np.ndarray) -> np.ndarray:
        height, width = frame.shape[:2]
        if width <= self.config.width:
            return frame
        size = (self.config.width, round(height * self.config.width / width))
        return cv2.resize(frame, size, interpolation=cv2.INTER_AREA)

    def _set_up_geometry(self, frame: np.ndarray) -> None:
        self._size = frame.shape[:2]
        if self.config.line:
            self._counter = LineCounter(*self._to_pixels(self.config.line[:2]))
        self._zones = [
            ZoneWatcher(zone.name, self._to_pixels(zone.points)) for zone in self.config.zones
        ]

    def _to_pixels(self, points: list[Point]) -> list[tuple[int, int]]:
        height, width = self._size
        return [(round(x * width), round(y * height)) for x, y in points]

    def _confirm_health(self, health: str, frame: np.ndarray) -> None:
        """Accept a new state only when a few frames in a row agree on it."""
        previous, count = self._pending_health
        count = count + 1 if health == previous else 1
        self._pending_health = (health, count)
        if count >= HEALTH_FRAMES:
            self._set_health(health, frame)

    def _set_health(self, health: str, frame: np.ndarray | None) -> None:
        if health == self.health:
            return
        self.health = health
        self._add_event("health", f"Picture is {health}", frame)

    def _add_event(self, kind: str, message: str, frame: np.ndarray | None) -> None:
        log.info("%s: %s", self.config.id, message)
        self._events.add(self.config.id, kind, message, frame)

    def _draw(self, picture: np.ndarray, tracks: list[Track]) -> np.ndarray:
        for zone, watcher in zip(self.config.zones, self._zones):
            color = RED if watcher.occupied else AMBER
            points = np.array(self._to_pixels(zone.points), np.int32)
            cv2.polylines(picture, [points], True, color, 2, cv2.LINE_AA)
            x, y = points.min(axis=0)
            _label(picture, zone.name, (int(x) + 6, int(y) + 20), color)
        if self.config.line:
            start, end = self._to_pixels(self.config.line[:2])
            cv2.line(picture, start, end, AMBER, 2, cv2.LINE_AA)
        for track in tracks:
            x, y, width, height = track.box
            cv2.rectangle(picture, (x, y), (x + width, y + height), GREEN, 2)
            _label(picture, str(track.id), (x + 4, y - 6), GREEN)
        return picture


def _label(picture: np.ndarray, text: str, position: tuple[int, int], color) -> None:
    font, scale = cv2.FONT_HERSHEY_SIMPLEX, 0.5
    (width, height), _ = cv2.getTextSize(text, font, scale, 1)
    x, y = position
    cv2.rectangle(picture, (x - 4, y - height - 4), (x + width + 4, y + 5), (25, 25, 25), -1)
    cv2.putText(picture, text, position, font, scale, color, 1, cv2.LINE_AA)
