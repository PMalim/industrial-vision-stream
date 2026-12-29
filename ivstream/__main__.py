"""Command line entry point."""

from __future__ import annotations

import argparse
import logging
import sys

import uvicorn

from .config import ConfigError, load_config
from .server import create_app


def main() -> int:
    parser = argparse.ArgumentParser(prog="ivstream", description=__doc__)
    parser.add_argument("config", nargs="?", default="config.yaml", help="path to the YAML file")
    parser.add_argument("--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        config = load_config(args.config)
    except (OSError, ConfigError) as error:
        print(f"Cannot load {args.config}: {error}", file=sys.stderr)
        return 1
    print(f"Dashboard: http://{config.host}:{config.port}  (press Ctrl+C to stop)")
    uvicorn.run(
        create_app(config),
        host=config.host,
        port=config.port,
        log_level="warning",
        # Live streams never end, so without a limit one open tab blocks Ctrl+C.
        timeout_graceful_shutdown=2,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
