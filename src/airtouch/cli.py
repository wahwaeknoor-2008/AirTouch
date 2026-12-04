"""Command-line interface: ``python air_mouse.py [options]``."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import List, Optional

from . import __version__
from .app import AirTouchApp
from .config import AirTouchConfig, load_config, resolve_path
from .errors import AirTouchError, ConfigError
from .model_manager import ensure_model


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="airtouch",
        description="AirTouch - control your computer with the movement of your fingers.",
    )
    parser.add_argument("--version", action="version", version=f"AirTouch {__version__}")
    parser.add_argument("--config", metavar="FILE", help="path to a JSON config file")
    parser.add_argument("--camera", type=int, metavar="N", help="camera number (default 0)")
    parser.add_argument("--width", type=int, help="camera capture width in pixels")
    parser.add_argument("--height", type=int, help="camera capture height in pixels")
    parser.add_argument("--no-mirror", action="store_true", help="do not mirror the camera image")
    parser.add_argument("--sensitivity", type=float, help="cursor speed, 0.1 - 5.0 (default 1.0)")
    parser.add_argument("--smoothing", type=float, help="cursor smoothing, 0.0 - 0.95 (default 0.6)")
    parser.add_argument("--scroll-sensitivity", type=float, help="scroll speed (default 250)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the preview and log what would happen, without touching your real mouse",
    )
    parser.add_argument(
        "--skip-permission-check",
        action="store_true",
        help="do not check the macOS Accessibility permission at start-up",
    )
    parser.add_argument(
        "--download-model",
        action="store_true",
        help="download the hand model and exit",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="print debug messages")
    return parser


def apply_overrides(config: AirTouchConfig, args: argparse.Namespace) -> AirTouchConfig:
    """Copy command-line options over the loaded config, then re-validate."""
    if args.camera is not None:
        config.camera.index = args.camera
    if args.width is not None:
        config.camera.width = args.width
    if args.height is not None:
        config.camera.height = args.height
    if args.no_mirror:
        config.camera.mirror = False
    if args.sensitivity is not None:
        config.cursor.sensitivity = args.sensitivity
    if args.smoothing is not None:
        config.cursor.smoothing = args.smoothing
    if args.scroll_sensitivity is not None:
        config.scroll.sensitivity = args.scroll_sensitivity
    config.validate()
    return config


def main(argv: Optional[List[str]] = None) -> int:
    """Program entry point.  Returns the process exit code."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        config = apply_overrides(load_config(args.config), args)

        if args.download_model:
            path = ensure_model(
                resolve_path(config.tracking.model_path), config.tracking.model_url, force=True
            )
            print(f"Model ready: {path}")
            return 0

        app = AirTouchApp(
            config,
            dry_run=args.dry_run,
            skip_permission_check=args.skip_permission_check,
        )
        return app.run()
    except ConfigError as exc:
        print(f"\nConfiguration problem: {exc}", file=sys.stderr)
        return 2
    except AirTouchError as exc:
        print(f"\nAirTouch could not start:\n{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
