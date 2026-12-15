"""tain's errors. They all inherit from MirrorError."""


class MirrorError(Exception):
    """Something went wrong while talking to the mir:ror."""


class MirrorNotFound(MirrorError):
    """No mir:ror plugged in, or access denied."""


class MirrorDisconnected(MirrorError):
    """The mir:ror disappeared during the exchange."""


class NoReply(MirrorError):
    """The mir:ror did not answer in time: it may be frozen."""


class CommandRefused(MirrorError):
    """Refused by tain (firmware) or by the device (ff xx status)."""
