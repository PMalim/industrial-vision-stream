import numpy as np

from ivstream.source import FrameReader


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
