from ivstream.tracking import Track
from ivstream.zones import ZoneWatcher

SQUARE = [(100, 100), (200, 100), (200, 200), (100, 200)]
INSIDE = Track(1, (130, 110, 40, 60))
# The head is over the zone, but the feet are in front of it.
IN_FRONT = Track(2, (130, 150, 40, 100))


def test_object_is_reported_once():
    zone = ZoneWatcher("press", SQUARE, min_frames=3)
    reports = [len(zone.update([INSIDE])) for _ in range(6)]
    assert reports == [0, 0, 1, 0, 0, 0]
    assert zone.occupied


def test_object_in_front_of_the_zone_is_ignored():
    zone = ZoneWatcher("press", SQUARE, min_frames=1)
    assert zone.update([IN_FRONT]) == []
    assert not zone.occupied
