"""Compose a choreography in the Nabaztag's .chor format."""

from collections.abc import Iterable

RING = 0  # LEDs 1 to 3 are the thirds, clockwise from the cable

COLORS = {
    "red": (255, 0, 0),
    "orange": (255, 80, 0),
    "yellow": (255, 255, 0),
    "green": (0, 255, 0),
    "cyan": (0, 255, 255),
    "blue": (0, 0, 255),
    "mauve": (128, 0, 255),
    "pink": (255, 0, 128),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
}

Color = str | tuple[int, int, int]


def parse_color(color: Color) -> tuple[int, int, int]:
    """Accept a name ("green"), a hexadecimal code ("#00ff00") or a triplet."""
    if isinstance(color, str):
        if color.lower() in COLORS:
            return COLORS[color.lower()]
        try:
            rgb = tuple(bytes.fromhex(color.removeprefix("#")))
        except ValueError:
            rgb = ()
    else:
        rgb = tuple(color)
    if len(rgb) != 3 or not all(0 <= c <= 255 for c in rgb):
        raise ValueError(f"unknown color: {color!r} (a name, or RRGGBB in hexadecimal)")
    return rgb


class Choreography:
    """A series of colors and waits.

    Choreography().color("red").wait(1).color("blue", led=2).wait(1).off()

    `step_ms` is the length of a step. Waits are rounded to it, and one wait
    lasts 255 steps at most.
    """

    def __init__(self, step_ms: int = 100):
        tempo = step_ms // 10
        if not 1 <= tempo <= 255:
            raise ValueError("step_ms must be between 10 and 2550")
        self._step_s = tempo / 100
        self._bytes = bytearray([0, 0x01, tempo])
        self._delay = 0
        self._steps = 0

    @property
    def duration(self) -> float:
        """Total duration, in seconds."""
        return self._steps * self._step_s

    def wait(self, seconds: float) -> "Choreography":
        steps = max(1, round(seconds / self._step_s))
        if self._delay + steps > 255:
            raise ValueError(
                f"wait too long: {255 * self._step_s:g} s at most with this step, increase step_ms"
            )
        self._delay += steps
        self._steps += steps
        return self

    def color(self, color: Color, led: int | Iterable[int] = RING) -> "Choreography":
        rgb = parse_color(color)
        for one in [led] if isinstance(led, int) else led:
            if not 0 <= one <= 3:
                raise ValueError(f"LED {one}: the ring is 0, its thirds are 1 to 3")
            self._bytes += bytes([self._delay, 0x07, one, *rgb, 0, 0])
            self._delay = 0
        return self

    def off(self, led: int | Iterable[int] = RING) -> "Choreography":
        return self.color("black", led)

    def __bytes__(self) -> bytes:
        return bytes(self._bytes)
