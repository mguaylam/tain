"""The tain command."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .choreography import COLORS, parse_color
from .device import Mirror
from .errors import MirrorError
from .events import Flipped, TagPlaced, TagRemoved

TYPES = {TagPlaced: "tag_placed", TagRemoved: "tag_removed", Flipped: "flipped"}


def _leds(text: str) -> list[int]:
    try:
        leds = [int(x) for x in text.split(",")]
    except ValueError:
        leds = []
    if not leds or not all(0 <= x <= 3 for x in leds):
        raise argparse.ArgumentTypeError("0 for the ring, or thirds: 1, 2, 3 or 1,3")
    return leds


def _color(text: str) -> tuple[int, int, int]:
    try:
        return parse_color(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def _duration(text: str) -> float:
    try:
        duration = float(text)
    except ValueError:
        duration = 0
    if not 0 < duration <= 255:
        raise argparse.ArgumentTypeError("a duration in seconds, between 0 and 255")
    return duration


def _command(text: str) -> int:
    if len(text) != 4:
        raise argparse.ArgumentTypeError("four hexadecimal digits, such as 0307")
    return int(text, 16)


def listen(mirror: Mirror, args: argparse.Namespace) -> None:
    for event in mirror.events(args.duration):
        now = datetime.now().astimezone()
        if args.json:
            item = {"time": now.isoformat(timespec="seconds"), "type": TYPES[type(event)]}
            print(json.dumps(item | vars(event)), flush=True)
        else:
            print(f"{now:%H:%M:%S}  {event}", flush=True)


def info(mirror: Mirror, args: argparse.Namespace) -> None:
    print("device       ", mirror.path)
    print("serial       ", mirror.serial_number())
    print("application  ", mirror.application_version())
    print("bootloader   ", mirror.bootloader_version())
    print("orientation  ", "upright" if mirror.is_upright() else "upside down")
    state = mirror.state()
    print("mode         ", "normal" if state.normal else f"{state.mode} (try `tain normal`)")


def color(mirror: Mirror, args: argparse.Namespace) -> None:
    mirror.color(args.color, args.led, args.duration)


def play(mirror: Mirror, args: argparse.Namespace) -> None:
    mirror.play(args.file.read_bytes(), duration=args.duration)


def normal(mirror: Mirror, args: argparse.Namespace) -> None:
    mirror.back_to_normal()


def raw(mirror: Mirror, args: argparse.Namespace) -> None:
    print(mirror.request(args.command, args.data))


def build_parser() -> argparse.ArgumentParser:
    a = argparse.ArgumentParser(prog="tain", description="Control a Violet mir:ror on Linux.")
    a.add_argument("--device", metavar="PATH", help="hidraw node (found automatically)")
    sub = a.add_subparsers(required=True, metavar="ACTION")

    s = sub.add_parser("listen", help="show tags and flips")
    s.add_argument("--json", action="store_true", help="one JSON object per line, for scripts")
    s.add_argument("--duration", type=_duration, metavar="S", help="stop after S seconds")
    s.set_defaults(action=listen)

    s = sub.add_parser("info", help="serial number, versions, orientation, mode")
    s.set_defaults(action=info)

    s = sub.add_parser("color", help="light the ring, then go back to normal")
    s.add_argument("color", type=_color, help=f"RRGGBB, or {', '.join(COLORS)}")
    s.add_argument("--led", type=_leds, default=[0], help="0: ring; 1, 2, 3: its thirds")
    s.add_argument("--duration", type=_duration, default=2.0, metavar="S", help="2 s by default")
    s.set_defaults(action=color)

    s = sub.add_parser("play", help="play a Nabaztag .chor file")
    s.add_argument("file", type=Path)
    s.add_argument("--duration", type=_duration, default=5.0, metavar="S", help="5 s by default")
    s.set_defaults(action=play)

    s = sub.add_parser("normal", help="give it its original reactions back")
    s.set_defaults(action=normal)

    s = sub.add_parser("raw", help="send a raw command and show the reply")
    s.add_argument("command", type=_command, help="such as 0307")
    s.add_argument("data", type=bytes.fromhex, nargs="?", default=b"", help="in hexadecimal")
    s.set_defaults(action=raw)
    return a


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        with Mirror(args.device) as mirror:
            args.action(mirror, args)
    except KeyboardInterrupt:
        return 130
    except (MirrorError, OSError, ValueError) as e:
        print(f"tain: {e}", file=sys.stderr)
        return 1
    return 0
