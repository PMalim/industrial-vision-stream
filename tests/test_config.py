import pytest

from ivstream.config import ConfigError, parse_config


def camera(**extra):
    return {"cameras": [{"id": "belt", "source": "demo://conveyor", **extra}]}


def test_defaults_are_filled_in():
    config = parse_config(camera())
    assert config.host == "127.0.0.1"
    assert config.cameras[0].name == "belt"
    assert config.cameras[0].line is None


@pytest.mark.parametrize(
    "raw",
    [
        {},
        {"cameras": [{"id": "belt"}]},
        camera(fps=0),
        camera(line=[[0.5, 0.5]]),
        camera(line=[[0.5, 0.5], [0.5, 0.5]]),
        camera(line=[[0, 0], [960, 540]]),
        camera(zones=[{"name": "press", "points": [[0, 0], [1, 1]]}]),
    ],
)
def test_wrong_settings_are_rejected(raw):
    with pytest.raises(ConfigError):
        parse_config(raw)
