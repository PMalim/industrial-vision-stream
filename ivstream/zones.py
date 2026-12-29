"""Watches areas where nobody should be."""

from __future__ import annotations

import cv2
import numpy as np

from .tracking import Track


class ZoneWatcher:
    """Reports an object once, after it stayed in the zone for a few frames."""

    def __init__(self, name: str, points: list[tuple[float, float]], min_frames: int = 4) -> None:
        self.name = name
        self.occupied = False
        self._polygon = np.array(points, np.float32).reshape(-1, 1, 2)
        self._min_frames = min_frames
        self._frames_inside: dict[int, int] = {}

    def update(self, tracks: list[Track]) -> list[Track]:
        entered = []
        self.occupied = False
        for track in tracks:
            if cv2.pointPolygonTest(self._polygon, track.foot, False) < 0:
                self._frames_inside.pop(track.id, None)
                continue
            frames = self._frames_inside.get(track.id, 0) + 1
            self._frames_inside[track.id] = frames
            if frames >= self._min_frames:
                self.occupied = True
            if frames == self._min_frames:
                entered.append(track)
        return entered
