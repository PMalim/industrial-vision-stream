"""Loads the YAML configuration file."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# Points are stored as fractions of the frame size, so a line or a zone
# stays in place when the camera resolution changes.
Point = tuple[float, float]


class ConfigError(ValueError):
    """The configuration file is missing something or has a wrong value."""


@dataclass
class ZoneConfig:
    name: str
    points: list[Point]


@dataclass
class CameraConfig:
    id: str
    source: str
    name: str = ""
    fps: float = 12.0
    width: int = 960
    min_area: int = 900
    line: list[Point] | None = None
    zones: list[ZoneConfig] = field(default_factory=list)


@dataclass
class AppConfig:
    cameras: list[CameraConfig]
    host: str = "127.0.0.1"
    port: int = 8080
    data_dir: Path = Path("data")


def _fill_variables(source: str) -> str:
    """Replace ${NAME} with an environment variable, so passwords can stay out of the file."""

    def value(match: re.Match) -> str:
        name = match.group(1)
        if name not in os.environ:
            raise ConfigError(f"environment variable {name} is not set")
        return os.environ[name]

    return re.sub(r"\$\{(\w+)\}", value, source)


def _points(raw: object, where: str, minimum: int) -> list[Point]:
    try:
        points = [(float(x), float(y)) for x, y in raw]
    except (TypeError, ValueError):
        raise ConfigError(f"{where}: expected a list of [x, y] points") from None
    if len(points) < minimum:
        raise ConfigError(f"{where}: needs at least {minimum} points")
    if len(set(points)) != len(points):
        raise ConfigError(f"{where}: the same point is used twice")
    if any(not 0 <= value <= 1 for point in points for value in point):
        raise ConfigError(f"{where}: points must be between 0 and 1")
    return points


def _camera(raw: dict) -> CameraConfig:
    if not isinstance(raw, dict) or not raw.get("id") or raw.get("source") is None:
        raise ConfigError("every camera needs an id and a source")
    camera_id = str(raw["id"])
    line = raw.get("line")
    camera = CameraConfig(
        id=camera_id,
        source=_fill_variables(str(raw["source"])),
        name=str(raw.get("name") or camera_id),
        fps=float(raw.get("fps", CameraConfig.fps)),
        width=int(raw.get("width", CameraConfig.width)),
        min_area=int(raw.get("min_area", CameraConfig.min_area)),
        line=_points(line, f"{camera_id}.line", 2) if line else None,
        zones=[
            ZoneConfig(str(zone["name"]), _points(zone["points"], f"{camera_id}.zones", 3))
            for zone in raw.get("zones") or []
        ],
    )
    if camera.fps <= 0 or camera.width <= 0:
        raise ConfigError(f"{camera_id}: fps and width must be positive")
    return camera


def parse_config(raw: dict) -> AppConfig:
    cameras = [_camera(item) for item in (raw or {}).get("cameras") or []]
    if not cameras:
        raise ConfigError("no cameras configured")
    server = raw.get("server") or {}
    return AppConfig(
        cameras=cameras,
        host=str(server.get("host", AppConfig.host)),
        port=int(server.get("port", AppConfig.port)),
        data_dir=Path(raw.get("data_dir", AppConfig.data_dir)),
    )


def load_config(path: str | Path) -> AppConfig:
    with open(path, encoding="utf-8") as handle:
        return parse_config(yaml.safe_load(handle))
