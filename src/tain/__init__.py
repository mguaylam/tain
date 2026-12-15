"""tain: control the Violet mir:ror RFID reader on Linux.

from tain import Mirror

with Mirror() as mirror:
    mirror.color("green")
    for event in mirror.events():
        print(event)
"""

from .choreography import COLORS, Choreography, parse_color
from .device import HOST_SLOT, Mirror, State, find
from .errors import CommandRefused, MirrorDisconnected, MirrorError, MirrorNotFound, NoReply
from .events import Event, Flipped, TagPlaced, TagRemoved
from .protocol import Frame

__all__ = [
    "COLORS",
    "HOST_SLOT",
    "Choreography",
    "CommandRefused",
    "Event",
    "Flipped",
    "Frame",
    "Mirror",
    "MirrorDisconnected",
    "MirrorError",
    "MirrorNotFound",
    "NoReply",
    "State",
    "TagPlaced",
    "TagRemoved",
    "find",
    "parse_color",
]
