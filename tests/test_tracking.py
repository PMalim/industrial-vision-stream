from ivstream.tracking import LineCounter, Track, Tracker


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


def count(positions, start=(200, 0), end=(200, 200)):
    counter = LineCounter(start, end)
    for x, y in positions:
        counter.update([Track(1, (x - 20, y - 20, 40, 40))])
    return counter.forward, counter.backward


def test_line_counts_each_direction():
    assert count([(x, 100) for x in range(100, 300, 10)]) == (1, 0)
    assert count([(x, 100) for x in range(300, 100, -10)]) == (0, 1)


def test_object_shaking_on_the_line_is_not_counted():
    assert count([(150, 100)] + [(198, 100), (202, 100)] * 10) == (0, 0)


def test_object_passing_beside_the_line_is_not_counted():
    assert count([(x, 400) for x in range(100, 300, 10)]) == (0, 0)
