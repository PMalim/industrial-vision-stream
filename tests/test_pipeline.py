import time

from ivstream.config import parse_config
from ivstream.demo import DemoCapture
from ivstream.events import EventStore
from ivstream.pipeline import CameraPipeline

CAMERA = {
    "id": "belt",
    "source": "demo://conveyor",
    "line": [[0.5, 0.55], [0.5, 0.85]],
    "zones": [{"name": "press", "points": [[0.72, 0.3], [0.99, 0.3], [0.99, 0.54], [0.72, 0.54]]}],
}


def make_pipeline(tmp_path):
    events = EventStore(tmp_path)
    return CameraPipeline(parse_config({"cameras": [CAMERA]}).cameras[0], events), events


def test_demo_video_gives_the_expected_events(tmp_path):
    pipeline, events = make_pipeline(tmp_path)
    capture = DemoCapture(realtime=False)
    frames = 400
    for index in range(frames):
        _, frame = capture.read()
        if index % 2 == 0:
            pipeline.process(frame, now=index / 25)

    # Boxes start at x = -100, are 95 px wide and move 6 px per frame.
    travelled = (frames - 1) * 6 - 100 + 95 / 2 - 480 - 12
    assert pipeline.status()["forward"] == travelled // 340 + 1
    assert pipeline.status()["backward"] == 0
    assert [e["kind"] for e in events.recent(200)].count("zone") == 1
    assert pipeline.health == "ok"


def test_live_pipeline_produces_pictures(tmp_path):
    pipeline, events = make_pipeline(tmp_path)
    pipeline.start()
    try:
        deadline = time.monotonic() + 5
        while pipeline.picture[0] < 3 and time.monotonic() < deadline:
            time.sleep(0.05)
        number, jpeg = pipeline.picture
    finally:
        pipeline.stop()
    assert number >= 3
    assert jpeg.startswith(b"\xff\xd8")
    assert events.recent()


def test_single_dark_frame_does_not_raise_an_event(tmp_path):
    pipeline, events = make_pipeline(tmp_path)
    capture = DemoCapture(realtime=False)
    for index in range(20):
        _, frame = capture.read()
        pipeline.process(frame * 0 if index == 12 else frame, now=index / 25)
    assert [e["message"] for e in events.recent()] == ["Picture is ok"]
