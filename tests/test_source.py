import time

import cv2
import numpy as np

from ivstream.source import FrameReader, open_capture, without_password


class ShortCapture:
    """Gives a few frames and then fails, like a camera that lost power."""

    def __init__(self, frames: int) -> None:
        self._left = frames

    def read(self):
        self._left -= 1
        return self._left >= 0, np.zeros((4, 4, 3), np.uint8)

    def release(self) -> None:
        pass


def test_reader_reconnects_after_the_stream_is_lost():
    opened = []

    def opener(source):
        opened.append(source)
        return ShortCapture(3)

    reader = FrameReader("rtsp://camera", opener)
    reader.start()
    try:
        assert reader.wait_for_frame(after=3, timeout=5) is not None
    finally:
        reader.stop()
    assert len(opened) >= 2


def test_password_is_hidden():
    assert without_password("rtsp://admin:p@ss@10.0.0.5:554/a") == "rtsp://***@10.0.0.5:554/a"
    assert without_password("clips/belt.mp4") == "clips/belt.mp4"


def test_video_file_plays_at_its_own_speed(tmp_path):
    path = str(tmp_path / "clip.avi")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 20, (64, 48))
    for _ in range(10):
        writer.write(np.zeros((48, 64, 3), np.uint8))
    writer.release()

    capture = open_capture(path)
    started = time.monotonic()
    frames = 0
    while capture.read()[0]:
        frames += 1
    capture.release()
    assert frames == 10
    assert time.monotonic() - started >= 0.45
