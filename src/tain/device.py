"""Access to the mir:ror through hidraw."""

import os
import select
import time
from collections import deque
from collections.abc import Iterable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from . import protocol as p
from .choreography import RING, Choreography, Color
from .errors import CommandRefused, MirrorDisconnected, MirrorError, MirrorNotFound, NoReply
from .events import Event, interpret
from .protocol import Frame

HID_ID = "HID_ID=0003:00001DA8:00001301"
HOST_SLOT = 12  # the one mirware kept for the computer


def find(root: str = "/sys/class/hidraw") -> str:
    """Return the path of the first mir:ror plugged in."""
    for node in sorted(Path(root).glob("hidraw*")):
        with suppress(OSError):
            if HID_ID in (node / "device" / "uevent").read_text():
                return f"/dev/{node.name}"
    raise MirrorNotFound("no mir:ror plugged in")


@dataclass(frozen=True)
class State:
    """Reply to 03 07. The meaning of `value` is unknown, that of `memory` a guess."""

    mode: int
    value: int
    memory: int

    @property
    def normal(self) -> bool:
        return self.mode == 4


class Mirror:
    """A mir:ror that is plugged in. Use it with `with`.

    The device freezes when no program is listening to it: keep it open, and
    keep reading `events()`. Do not poll `state()`, it disturbs tag reading.
    """

    def __init__(self, path: str | None = None, timeout: float = 2.0):
        self.path = path or find()
        self.timeout = timeout
        self._message = int(time.time()) & 0x7FFF
        self._waiting: deque[Event] = deque()
        try:
            self._fd = os.open(self.path, os.O_RDWR | os.O_CLOEXEC)
        except PermissionError:
            raise MirrorNotFound(
                f"access to {self.path} denied: install the udev rule, 70-mirror.rules"
            ) from None
        except OSError as e:
            raise MirrorNotFound(f"{self.path}: {e.strerror}") from None

    def close(self) -> None:
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1

    def __enter__(self) -> "Mirror":
        return self

    def __exit__(self, *_) -> None:
        self.close()

    # --- raw exchanges

    def _send(self, command: int, data: bytes) -> int:
        p.check_allowed(command)
        self._message = self._message % 0xFFFF + 1  # 0 is for spontaneous events
        report = b"\0" + Frame(command, self._message, data).encode()
        try:
            os.write(self._fd, report)
        except OSError as e:
            raise MirrorDisconnected(f"mir:ror unplugged? ({e.strerror})") from None
        return self._message

    def _read(self, deadline: float | None) -> Frame | None:
        """Wait for a frame until `deadline` (None: forever)."""
        while True:
            left = None if deadline is None else deadline - time.monotonic()
            if left is not None and left <= 0:
                return None
            if not select.select([self._fd], [], [], left)[0]:
                return None
            try:
                raw = os.read(self._fd, p.FRAME_SIZE)
            except OSError as e:
                raise MirrorDisconnected(f"mir:ror unplugged? ({e.strerror})") from None
            if not raw:
                raise MirrorDisconnected("mir:ror unplugged?")
            if frame := Frame.decode(raw):
                return frame

    def request(self, command: int, data: bytes = b"") -> Frame:
        """Send a command and return its reply, whatever it is.

        Events received in the meantime are kept for `events()`.
        """
        message = self._send(command, data)
        deadline = time.monotonic() + self.timeout
        while frame := self._read(deadline):
            if frame.message == message:
                return frame
            if frame.message == 0 and (event := interpret(frame)):
                self._waiting.append(event)
        raise NoReply(f"no reply to {command:04x}: the mir:ror may be frozen")

    def _ask(self, command: int, data: bytes = b"") -> Frame:
        """Like `request`, but raise an error if the device refuses."""
        frame = self.request(command, data)
        if frame.command >> 8 == 0xFF and frame.command != p.OK:
            raise CommandRefused(f"{command:04x} refused: {frame}")
        return frame

    # --- reading

    def events(self, duration: float | None = None) -> Iterator[Event]:
        """Yield tags and flips as they happen, endlessly by default."""
        deadline = None if duration is None else time.monotonic() + duration
        while True:
            while self._waiting:
                yield self._waiting.popleft()
            frame = self._read(deadline)
            if frame is None:
                return
            if frame.message == 0 and (event := interpret(frame)):
                yield event

    def serial_number(self) -> str:
        return self._ask(p.GET_ID).data.hex()[::-1].upper()

    def is_upright(self) -> bool:
        return self._ask(p.GET_ORIENTATION).command == p.UPRIGHT

    def application_version(self) -> str:
        return self._version(p.GET_APPLICATION_VERSION)

    def bootloader_version(self) -> str:
        return self._version(p.GET_BOOTLOADER_VERSION)

    def _version(self, command: int) -> str:
        # Three 16-bit integers. Violet's factory tool shows a leading "0.".
        d = self._ask(command).data
        numbers = [int.from_bytes(d[i : i + 2], "big") for i in range(0, len(d), 2)]
        return ".".join(map(str, [0, *numbers]))

    def state(self) -> State:
        d = self._ask(p.GET_STATE).data
        if len(d) != 4:
            raise MirrorError(f"unexpected state: {d.hex(' ')}")
        return State(d[0], d[1], int.from_bytes(d[2:], "big"))

    # --- lights

    def play(
        self, choreography: Choreography | bytes, duration: float | None = None, keep: bool = False
    ) -> None:
        """Send and play a choreography, then give the mir:ror its reactions back.

        Raw bytes need a `duration`. With `keep`, return at once: calling
        `back_to_normal()` is then up to you.
        """
        if isinstance(choreography, Choreography) and duration is None:
            duration = choreography.duration + 0.5
        if duration is None and not keep:
            raise ValueError("a choreography in bytes needs a duration")
        try:
            self._upload(bytes(choreography))
            self._ask(p.PLAY_CHOREOGRAPHY, HOST_SLOT.to_bytes(2, "big") + bytes(4))
            if keep:
                return
            time.sleep(duration)
        except BaseException:  # Ctrl-C included: do not leave it without its reactions
            with suppress(MirrorError):
                self.back_to_normal()
            raise
        self.back_to_normal()

    def _upload(self, raw: bytes) -> None:
        head = HOST_SLOT.to_bytes(2, "big") + bytes(2) + len(raw).to_bytes(2, "big")
        first = p.MAX_DATA - len(head)
        self._ask(p.SEND_CHOREOGRAPHY, head + raw[:first])
        for i in range(first, len(raw), p.MAX_DATA):
            self._ask(p.SEND_MORE, raw[i : i + p.MAX_DATA])

    def color(self, color: Color, led: int | Iterable[int] = RING, duration: float = 2.0) -> None:
        """Light the ring, or some of its thirds, then go back to normal."""
        leds = led if isinstance(led, int) else list(led)
        step_ms = 100 if duration <= 25 else 1000
        self.play(Choreography(step_ms).color(color, leds).wait(duration).off(leds))

    def back_to_normal(self) -> None:
        """Give the mir:ror its original reactions back (03 03)."""
        self._ask(p.BACK_TO_NORMAL)
