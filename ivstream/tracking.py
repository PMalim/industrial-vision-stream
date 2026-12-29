"""Follows detected objects between frames and counts line crossings."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot

from .motion import Box


@dataclass
class Track:
    id: int
    box: Box
    missed: int = 0

    @property
    def center(self) -> tuple[float, float]:
        x, y, width, height = self.box
        return x + width / 2, y + height / 2

    @property
    def foot(self) -> tuple[float, float]:
        """The point where the object touches the ground."""
        x, y, width, height = self.box
        return x + width / 2, y + height


class Tracker:
    """Gives every object an id by matching it to the nearest known one."""

    def __init__(self, max_distance: float = 90, max_missed: int = 8) -> None:
        self._max_distance = max_distance
        self._max_missed = max_missed
        self._next_id = 1
        self._tracks: dict[int, Track] = {}

    def update(self, boxes: list[Box]) -> list[Track]:
        """Return the tracks that are visible in this frame."""
        detections = [Track(0, box) for box in boxes]
        pairs = sorted(
            (
                (hypot(t.center[0] - d.center[0], t.center[1] - d.center[1]), t.id, index)
                for t in self._tracks.values()
                for index, d in enumerate(detections)
            )
        )
        matched_tracks: set[int] = set()
        matched_boxes: set[int] = set()
        for distance, track_id, index in pairs:
            if distance > self._max_distance:
                break
            if track_id in matched_tracks or index in matched_boxes:
                continue
            matched_tracks.add(track_id)
            matched_boxes.add(index)
            self._tracks[track_id].box = boxes[index]
            self._tracks[track_id].missed = 0

        for track in list(self._tracks.values()):
            if track.id not in matched_tracks:
                track.missed += 1
                if track.missed > self._max_missed:
                    del self._tracks[track.id]

        for index, box in enumerate(boxes):
            if index not in matched_boxes:
                self._tracks[self._next_id] = Track(self._next_id, box)
                self._next_id += 1
        return [track for track in self._tracks.values() if track.missed == 0]


class LineCounter:
    """Counts objects that cross a line, separately for each direction.

    An object has to get `margin` pixels past the line before it counts.
    Without that, a box shaking on the line is counted again and again.
    """

    def __init__(
        self, start: tuple[float, float], end: tuple[float, float], margin: float = 12
    ) -> None:
        self._start = start
        self._end = end
        self._length = hypot(end[0] - start[0], end[1] - start[1])
        self._margin = margin
        self._last_side: dict[int, int] = {}
        self.forward = 0
        self.backward = 0

    def update(self, tracks: list[Track]) -> list[tuple[Track, str]]:
        crossings = []
        for track in tracks:
            distance, along = self._position(track.center)
            if not 0 <= along <= 1:
                self._last_side.pop(track.id, None)  # beside the line, not across it
                continue
            if abs(distance) < self._margin:
                continue
            side = 1 if distance > 0 else -1
            previous = self._last_side.get(track.id, side)
            self._last_side[track.id] = side
            if side == previous:
                continue
            direction = "forward" if side < 0 else "backward"
            if direction == "forward":
                self.forward += 1
            else:
                self.backward += 1
            crossings.append((track, direction))
        return crossings

    def _position(self, point: tuple[float, float]) -> tuple[float, float]:
        """Distance from the line (signed) and place along it (0 = start, 1 = end)."""
        (x1, y1), (x2, y2) = self._start, self._end
        dx, dy = x2 - x1, y2 - y1
        px, py = point[0] - x1, point[1] - y1
        return (
            (dx * py - dy * px) / self._length,
            (dx * px + dy * py) / self._length**2,
        )
