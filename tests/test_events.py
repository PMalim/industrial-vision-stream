from concurrent.futures import ThreadPoolExecutor

import numpy as np

from ivstream.events import EventStore


def test_newest_events_come_first_and_can_be_filtered(tmp_path):
    store = EventStore(tmp_path)
    store.add("belt", "crossing", "first")
    store.add("gate", "zone", "second", np.zeros((8, 8, 3), np.uint8))

    assert [event["message"] for event in store.recent()] == ["second", "first"]
    assert [event["message"] for event in store.recent(camera_id="belt")] == ["first"]
    assert [event["has_picture"] for event in store.recent()] == [True, False]
    store.close()


def test_cameras_can_write_from_their_own_threads(tmp_path):
    store = EventStore(tmp_path)

    def write(name):
        for number in range(20):
            store.add(name, "crossing", str(number))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(write, ["a", "b", "c", "d"]))
    assert len(store.recent(limit=200)) == 80
    store.close()
