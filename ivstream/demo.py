"""A drawn conveyor belt, so the program can run without a camera."""

from __future__ import annotations

import time

import cv2
import numpy as np

WIDTH, HEIGHT, FPS = 960, 540, 25
BOX_SPACING = 340
BOX_SPEED = 6


class DemoCapture:
    """Behaves like cv2.VideoCapture, but draws the frames itself."""

    def __init__(self, realtime: bool = True) -> None:
        self._realtime = realtime
        self._index = 0
        self._next_frame_at = time.monotonic()
        self._random = np.random.default_rng(7)
        self._background = self._draw_background()

    def isOpened(self) -> bool:  # noqa: N802 - same name as in OpenCV
        return True

    def release(self) -> None:
        pass

    def read(self) -> tuple[bool, np.ndarray]:
        if self._realtime:
            self._next_frame_at += 1 / FPS
            time.sleep(max(0.0, self._next_frame_at - time.monotonic()))
        frame = self._background.copy()
        self._draw_boxes(frame)
        self._draw_worker(frame)
        noise = self._random.integers(0, 7, frame.shape, dtype=np.uint8)
        self._index += 1
        return True, cv2.add(frame, noise)

    @staticmethod
    def _draw_background() -> np.ndarray:
        frame = np.full((HEIGHT, WIDTH, 3), (92, 96, 98), np.uint8)
        cv2.rectangle(frame, (0, 0), (WIDTH, 40), (70, 74, 78), -1)
        for x in range(0, WIDTH, 120):
            cv2.line(frame, (x, 40), (x, 290), (84, 88, 90), 2)
        cv2.rectangle(frame, (0, 300), (WIDTH, 440), (48, 46, 44), -1)
        cv2.rectangle(frame, (0, 292), (WIDTH, 300), (40, 150, 190), -1)
        cv2.rectangle(frame, (0, 440), (WIDTH, 448), (40, 150, 190), -1)
        return frame

    def _draw_boxes(self, frame: np.ndarray) -> None:
        offset = self._index * BOX_SPEED
        for number in range(offset // BOX_SPACING + 1):
            x = offset - number * BOX_SPACING - 100
            if x > WIDTH:
                continue
            shade = (number * 37) % 40
            color = (80 + shade, 130 + shade, 175 + shade)
            cv2.rectangle(frame, (x, 325), (x + 95, 410), color, -1)
            cv2.rectangle(frame, (x + 40, 325), (x + 54, 410), (140, 190, 215), -1)

    def _draw_worker(self, frame: np.ndarray) -> None:
        # Every 24 seconds somebody walks in from the right and leaves again.
        step = self._index % (24 * FPS) - 10 * FPS
        if not 0 <= step < 6 * FPS:
            return
        half = 3 * FPS
        distance = step if step < half else 2 * half - step
        x = WIDTH + 30 - distance * 3
        cv2.circle(frame, (x, 95), 17, (150, 180, 215), -1)
        cv2.rectangle(frame, (x - 22, 112), (x + 22, 190), (30, 140, 240), -1)
        cv2.rectangle(frame, (x - 18, 190), (x + 18, 262), (110, 60, 30), -1)
