"""Finds moving objects by comparing frames with a learned background."""

from __future__ import annotations

import cv2
import numpy as np

Box = tuple[int, int, int, int]  # x, y, width, height


class MotionDetector:
    def __init__(self, min_area: int = 900) -> None:
        self._min_area = min_area
        self._subtractor = cv2.createBackgroundSubtractorMOG2(history=400, varThreshold=32)
        # With the default ratio of 0.9 a busy conveyor teaches the model that
        # the boxes themselves are background, and they stop being detected.
        self._subtractor.setBackgroundRatio(0.6)
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def detect(self, frame: np.ndarray) -> list[Box]:
        mask = self._subtractor.apply(frame)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self._kernel)
        mask = cv2.dilate(mask, self._kernel, iterations=3)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= self._min_area]
