import time

import pytest
from fastapi.testclient import TestClient

from ivstream.config import parse_config
from ivstream.server import create_app


@pytest.fixture
def client(tmp_path):
    config = parse_config(
        {
            "data_dir": str(tmp_path),
            "cameras": [{"id": "belt", "source": "demo://conveyor"}],
        }
    )
    with TestClient(create_app(config)) as client:
        yield client


def wait_for_picture(client):
    for _ in range(100):
        response = client.get("/api/cameras/belt/snapshot.jpg")
        if response.status_code == 200:
            return response
        time.sleep(0.05)
    raise AssertionError("the camera gave no picture")


def test_snapshot_and_status(client):
    assert wait_for_picture(client).content.startswith(b"\xff\xd8")
    status = client.get("/api/cameras").json()
    assert status[0]["id"] == "belt"
    assert "source" not in status[0]  # it can contain the camera password


def test_unknown_things_return_404(client):
    assert client.get("/api/cameras/nope/snapshot.jpg").status_code == 404
    assert client.get("/api/cameras/nope/stream.mjpg").status_code == 404
    assert client.get("/api/events/999/picture.jpg").status_code == 404


def test_event_limit_is_checked(client):
    assert client.get("/api/events?limit=0").status_code == 422
