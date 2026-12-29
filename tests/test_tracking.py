from ivstream.tracking import Tracker


def test_moving_object_keeps_its_id():
    tracker = Tracker()
    ids = {tracker.update([(x, 100, 40, 40)])[0].id for x in range(0, 400, 20)}
    assert ids == {1}


def test_object_survives_a_short_gap():
    tracker = Tracker()
    tracker.update([(100, 100, 40, 40)])
    assert tracker.update([]) == []
    assert tracker.update([(120, 100, 40, 40)])[0].id == 1


def test_two_objects_get_different_ids():
    tracks = Tracker().update([(0, 0, 40, 40), (300, 0, 40, 40)])
    assert [track.id for track in tracks] == [1, 2]
