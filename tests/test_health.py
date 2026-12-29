import cv2
import numpy as np

from ivstream.demo import DemoCapture
from ivstream.health import HealthCheck


def demo_frame():
    return DemoCapture(realtime=False).read()[1]


def test_normal_picture_is_ok():
    assert HealthCheck().check(demo_frame(), now=0) == "ok"


def test_covered_lens_is_dark():
    assert HealthCheck().check(np.zeros((540, 960, 3), np.uint8), now=0) == "dark"


def test_lens_out_of_focus_is_blurred():
    assert HealthCheck().check(cv2.GaussianBlur(demo_frame(), (0, 0), 12), now=0) == "blurred"


def test_same_frame_for_a_few_seconds_is_frozen():
    check = HealthCheck()
    frame = demo_frame()
    assert [check.check(frame, now) for now in (0, 3, 6)] == ["ok", "ok", "frozen"]
