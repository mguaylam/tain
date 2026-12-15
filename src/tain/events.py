"""What the mir:ror reports by itself."""

from dataclasses import dataclass

from . import protocol as p


@dataclass(frozen=True)
class TagPlaced:
    tag: str  # hexadecimal identifier

    def __str__(self) -> str:
        return f"tag placed   {self.tag}"


@dataclass(frozen=True)
class TagRemoved:
    tag: str

    def __str__(self) -> str:
        return f"tag removed  {self.tag}"


@dataclass(frozen=True)
class Flipped:
    upright: bool

    def __str__(self) -> str:
        return "upright" if self.upright else "upside down"


Event = TagPlaced | TagRemoved | Flipped


def interpret(frame: p.Frame) -> Event | None:
    """Turn a spontaneous frame into an event, or None if it is not a known one."""
    match frame.command:
        case p.TAG_PLACED:
            return TagPlaced(frame.data.hex())
        case p.TAG_REMOVED:
            return TagRemoved(frame.data.hex())
        case p.UPRIGHT:
            return Flipped(upright=True)
        case p.UPSIDE_DOWN:
            return Flipped(upright=False)
    return None
