import pytest

from ivstream.config import ConfigError, load_config, parse_config


def camera(**extra):
    return {"cameras": [{"id": "belt", "source": "demo://conveyor", **extra}]}


def test_defaults_are_filled_in():
    config = parse_config(camera())
    assert config.host == "127.0.0.1"
    assert config.cameras[0].name == "belt"
    assert config.cameras[0].line is None


def test_password_can_come_from_the_environment(monkeypatch):
    raw = {"cameras": [{"id": "gate", "source": "rtsp://viewer:${GATE_PASSWORD}@10.0.0.5/a"}]}
    with pytest.raises(ConfigError, match="GATE_PASSWORD"):
        parse_config(raw)
    monkeypatch.setenv("GATE_PASSWORD", "secret")
    assert parse_config(raw).cameras[0].source == "rtsp://viewer:secret@10.0.0.5/a"


@pytest.mark.parametrize(
    "raw",
    [
        {},
        {"cameras": camera()["cameras"] * 2},
        camera(zones=[{"name": "press"}]),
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


@pytest.mark.parametrize("text", ["", "cameras: [", "just text"])
def test_broken_files_are_rejected(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text)
    with pytest.raises(ConfigError):
        load_config(path)


def test_example_config_is_valid():
    assert len(load_config("config.example.yaml").cameras) == 2
