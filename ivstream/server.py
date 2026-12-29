"""HTTP server: dashboard, live MJPEG streams and a small JSON API."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse, StreamingResponse

from .config import AppConfig
from .events import EventStore
from .pipeline import CameraPipeline


def create_app(config: AppConfig) -> FastAPI:
    events = EventStore(config.data_dir)
    cameras = {camera.id: CameraPipeline(camera, events) for camera in config.cameras}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        for camera in cameras.values():
            camera.start()
        yield
        for camera in cameras.values():
            camera.stop()
        events.close()

    app = FastAPI(title="Industrial Vision Stream", lifespan=lifespan)

    def find(camera_id: str) -> CameraPipeline:
        if camera_id not in cameras:
            raise HTTPException(404, "No such camera")
        return cameras[camera_id]

    @app.get("/", include_in_schema=False)
    def dashboard() -> FileResponse:
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/api/cameras")
    def list_cameras() -> list[dict]:
        return [camera.status() for camera in cameras.values()]

    @app.get("/api/cameras/{camera_id}/snapshot.jpg")
    def snapshot(camera_id: str) -> Response:
        _, jpeg = find(camera_id).picture
        if jpeg is None:
            raise HTTPException(503, "No picture yet")
        return Response(jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.get("/api/cameras/{camera_id}/stream.mjpg")
    def stream(camera_id: str) -> StreamingResponse:
        return StreamingResponse(
            _mjpeg(find(camera_id)), media_type="multipart/x-mixed-replace; boundary=frame"
        )

    @app.get("/api/events")
    def list_events(
        camera: str | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 50
    ) -> list[dict]:
        return events.recent(limit, camera)

    @app.get("/api/events/{event_id}/picture.jpg")
    def event_picture(event_id: int) -> FileResponse:
        path = events.picture(event_id)
        if path is None:
            raise HTTPException(404, "No picture for this event")
        return FileResponse(path, media_type="image/jpeg")

    return app


def _mjpeg(camera: CameraPipeline) -> Iterator[bytes]:
    sent = 0
    while True:
        number, jpeg = camera.picture
        if number == sent or jpeg is None:
            time.sleep(0.02)
            continue
        sent = number
        yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
