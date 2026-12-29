"""Finds moving objects by comparing frames with a learned background."""

from __future__ import annotations

import cv2
import numpy as np

WARM_UP_FRAMES = 15

Box = tuple[int, int, int, int]  # x, y, width, height


class MotionDetector:
    def __init__(self, min_area: int = 900) -> None:
        self._min_area = min_area
        self._frames_seen = 0
        self._subtractor = cv2.createBackgroundSubtractorMOG2(history=400, varThreshold=32)
        # With the default ratio of 0.9 a busy conveyor teaches the model that
        # the boxes themselves are background, and they stop being detected.
        self._subtractor.setBackgroundRatio(0.6)
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def detect(self, frame: np.ndarray) -> list[Box]:
        mask = self._subtractor.apply(frame)
        self._frames_seen += 1
        if self._frames_seen <= WARM_UP_FRAMES:
            return []  # the first frames are all "motion"
        # Shadows are marked with 127, real motion with 255.
        _, mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self._kernel)
        mask = cv2.dilate(mask, self._kernel, iterations=3)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= self._min_area]
