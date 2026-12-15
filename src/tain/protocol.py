"""The mir:ror's frames. No device access here. See docs/protocol.md."""

from dataclasses import dataclass

from .errors import CommandRefused

FRAME_SIZE = 64
MAX_DATA = FRAME_SIZE - 5

GET_ID = 0x0101
GET_ORIENTATION = 0x0103
UPRIGHT = 0x0104
UPSIDE_DOWN = 0x0105
TAG_PLACED = 0x0201
TAG_REMOVED = 0x0202
SEND_CHOREOGRAPHY = 0x0301
SEND_MORE = 0x0302
BACK_TO_NORMAL = 0x0303
PLAY_CHOREOGRAPHY = 0x0304
GET_STATE = 0x0307
STATE = 0x0308
GET_APPLICATION_VERSION = 0x0404
GET_BOOTLOADER_VERSION = 0x0406
OK = 0xFF01

NAMES = {
    0x0102: "identifier",
    UPRIGHT: "upright",
    UPSIDE_DOWN: "upside down",
    0x01FF: "echo",
    TAG_PLACED: "tag placed",
    TAG_REMOVED: "tag removed",
    STATE: "choreography state",
    0x0405: "application version",
    0x0407: "bootloader version",
    OK: "OK",
    0xFF02: "unknown command",
    0xFF03: "unknown interface",
    0xFF32: "no space left for the choreography",
    0xFF33: "undefined choreography",
}

# Interface 04 updates the firmware, and scanning it has bricked a mir:ror.
# Only the two version requests are allowed.
ALLOWED_FIRMWARE = {GET_APPLICATION_VERSION, GET_BOOTLOADER_VERSION}


def check_allowed(command: int) -> None:
    if command >> 8 == 0x04 and command not in ALLOWED_FIRMWARE:
        raise CommandRefused(f"{command:04x} touches the firmware: tain never sends it")


@dataclass(frozen=True)
class Frame:
    """`[command 2][message 2][length 1][data]`, padded with zeros."""

    command: int
    message: int = 0
    data: bytes = b""

    def encode(self) -> bytes:
        if len(self.data) > MAX_DATA:
            raise ValueError(f"{len(self.data)} bytes of data, {MAX_DATA} at most")
        head = self.command.to_bytes(2, "big") + self.message.to_bytes(2, "big")
        return (head + bytes([len(self.data)]) + self.data).ljust(FRAME_SIZE, b"\0")

    @classmethod
    def decode(cls, raw: bytes) -> "Frame | None":
        """Return None for an empty or truncated report."""
        if len(raw) < 5 or not any(raw):
            return None
        return cls(
            int.from_bytes(raw[:2], "big"),
            int.from_bytes(raw[2:4], "big"),
            bytes(raw[5 : 5 + raw[4]]),
        )

    def __str__(self) -> str:
        name = NAMES.get(self.command, "?")
        return f"{self.command:04x} {name} {self.data.hex(' ')}".rstrip()
