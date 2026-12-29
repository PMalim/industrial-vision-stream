# Industrial Vision Stream

Watch industrial cameras in a browser and get an event when something happens in front of them. The program reads RTSP cameras, USB cameras or video files, analyses the picture with OpenCV and serves everything from one Python process.

![Conveyor with tracked boxes, a counting line and an occupied zone](docs/preview.jpg)

*Picture from the built-in demo source.*

## What it does

- **Live view** of every camera in the browser (MJPEG, no plugins needed)
- **Object counting** on a line, separately for each direction
- **Restricted zones** that report when something moves into them
- **Picture checks** for a dark, blurred, frozen or lost camera
- **Event history** in SQLite with a snapshot for every detection
- **Automatic reconnect** when a camera or the network goes down
- **JSON API** for connecting other systems

## Quick start

You need Python 3.11 or newer. No camera is needed, because the example config uses a drawn conveyor belt.

```bash
git clone https://github.com/PMalim/industrial-vision-stream.git
cd industrial-vision-stream
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on Linux, then:

```bash
pip install -e .
ivstream config.example.yaml
```

Open http://127.0.0.1:8080.

## Connecting a camera

Copy `config.example.yaml` to `config.yaml`, change it and run `ivstream`.

```yaml
cameras:
  - id: gate
    name: Loading gate
    source: rtsp://viewer:${GATE_CAMERA_PASSWORD}@192.168.1.20:554/stream1
    line: [[0.5, 0.2], [0.5, 0.9]]
    zones:
      - name: Press area
        points: [[0.7, 0.3], [0.95, 0.3], [0.95, 0.8], [0.7, 0.8]]
```

`${GATE_CAMERA_PASSWORD}` is taken from an environment variable, so the password does not have to be in the file.

| Setting | Default | Meaning |
| --- | --- | --- |
| `id` | required | Short name used in URLs |
| `source` | required | RTSP or HTTP address, path to a video file, USB camera number, or `demo://conveyor` |
| `name` | same as `id` | Name shown in the dashboard |
| `fps` | `12` | Highest number of frames analysed per second |
| `width` | `960` | Wider pictures are scaled down to this width |
| `min_area` | `900` | Smallest moving object, in pixels after scaling |
| `line` | none | Two points of the counting line |
| `zones` | none | Restricted areas, each with a `name` and at least three `points` |

Points are fractions of the picture: `[0, 0]` is the top left corner and `[1, 1]` the bottom right one. They stay correct when the camera resolution changes.

## API

| Address | Returns |
| --- | --- |
| `GET /api/cameras` | State, counters and zones of all cameras |
| `GET /api/cameras/{id}/stream.mjpg` | Live picture |
| `GET /api/cameras/{id}/snapshot.jpg` | Newest picture |
| `GET /api/events?camera={id}&limit=50` | Newest events, optionally for one camera |
| `GET /api/events/{id}/picture.jpg` | Snapshot saved with an event |

Interactive documentation is available at `/docs`.

## How it works

```text
camera -> FrameReader -> MotionDetector -> Tracker -> LineCounter / ZoneWatcher -> events
                     \-> HealthCheck                                           \-> live picture
```

Every camera has one thread for reading and one for analysis. The reader keeps only the newest frame, so a slow computer skips frames instead of showing a delayed picture.

## Limits

- Objects are found by movement. The program does not know whether it sees a person or a box, and something that stops moving disappears from the results after a while.
- The camera must not move, and objects that touch each other can be counted as one.
- Counters start from zero after a restart. Events and snapshots are never deleted automatically.
- There is no login. The server listens only on the local computer by default. Put it behind a reverse proxy with authentication before opening it to a network.
- **This is not a safety system.** Do not use it in place of light curtains, interlocks or other certified protection.

## Development

```bash
pip install -e ".[dev]"
pytest
```
