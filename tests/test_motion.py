from ivstream.demo import DemoCapture
from ivstream.motion import MotionDetector


def test_boxes_are_still_detected_after_a_long_run():
    capture = DemoCapture(realtime=False)
    detector = MotionDetector()
    for index in range(900):
        _, frame = capture.read()
        if index % 2 == 0:
            boxes = detector.detect(frame)

    whole = [box for box in boxes if 300 < box[1] < 340 and 95 <= box[2] <= 125]
    assert len(whole) >= 2
