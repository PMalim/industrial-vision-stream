"""Checks whether the camera still gives a usable picture."""

from __future__ import annotations

import cv2
import numpy as np

DARK_LEVEL = 25
BLUR_LEVEL = 15
FROZEN_DIFFERENCE = 0.05
FROZEN_SECONDS = 5.0


class HealthCheck:
    def __init__(self) -> None:
        self._previous: np.ndarray | None = None
        self._still_since: float | None = None

    def check(self, frame: np.ndarray, now: float) -> str:
        """Return "ok", "dark", "blurred" or "frozen"."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self._is_frozen(gray, now):
            return "frozen"
        if gray.mean() < DARK_LEVEL:
            return "dark"
        if cv2.Laplacian(gray, cv2.CV_64F).var() < BLUR_LEVEL:
            return "blurred"
        return "ok"

    def _is_frozen(self, gray: np.ndarray, now: float) -> bool:
        # A real sensor always has some noise, so two identical frames in a
        # row for a few seconds mean that the camera or encoder hung up.
        previous, self._previous = self._previous, gray
        if previous is None or cv2.absdiff(previous, gray).mean() > FROZEN_DIFFERENCE:
            self._still_since = now
        return now - self._still_since >= FROZEN_SECONDS
