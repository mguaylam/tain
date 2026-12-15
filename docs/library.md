# The tain library

```python
from tain import Mirror

with Mirror() as mirror:
    mirror.color("mauve")
```

`Mirror()` finds the device by itself. To pick one: `Mirror("/dev/hidraw13")`.

> ⚠️ The mir:ror [freezes when no program is listening to it](protocol.md#why-it-freezes).
> In a program that stays running, keep the `Mirror` open and keep reading
> `events()`.

## Reading

| Method | Returns |
|---|---|
| `events(duration=None)` | events as they happen, endlessly by default |
| `is_upright()` | `True` if it is the right way up |
| `serial_number()` | such as `"384FFFFF"` |
| `application_version()`, `bootloader_version()` | such as `"0.15.79.818"` |
| `state()` | `State(mode, value, memory)`. `state().normal` tells whether its reactions are active. |

There are three events:

```python
from tain import Flipped, TagPlaced, TagRemoved

for event in mirror.events():
    match event:
        case TagPlaced(tag):
            print("placed", tag)
        case TagRemoved(tag):
            print("removed", tag)
        case Flipped(upright):
            print("upright" if upright else "upside down")
```

An event that arrives during another command is not lost: the next call to
`events()` returns it.

> ⚠️ Do not call `state()` in a loop: it disturbs tag reading.

## Lighting the ring

```python
mirror.color("green")                         # the whole ring, 2 s
mirror.color("#ff8000", led=1, duration=5)    # one third, 5 s
mirror.color((0, 0, 255), led=(2, 3))         # two thirds
```

A color is a name (see `tain.COLORS`), a hexadecimal code or an RGB triplet. The
LEDs are described in [the README](../README.md#the-ring).

## Composing a choreography

```python
from tain import Choreography

dance = Choreography(step_ms=50)
for _ in range(3):
    dance.color("red").wait(0.2).color("blue").wait(0.2)
dance.off()

mirror.play(dance)
```

- `step_ms` is the time step, in milliseconds. Waits are rounded to it, and one
  wait lasts 255 steps at most.
- Colors are added at the current time; `wait()` moves time forward.
- To play a `.chor` file, pass its bytes and a duration:
  `mirror.play(open("dance.chor", "rb").read(), duration=10)`.

### What happens during playback

```mermaid
sequenceDiagram
    participant H as tain
    participant M as mir:ror
    H->>M: 03 01, start of the choreography
    M-->>H: ff 01, OK
    H->>M: 03 02, next part (if it is long)
    M-->>H: ff 01, OK
    H->>M: 03 04, play slot 12
    M-->>H: ff 01, OK
    Note over M: its reactions are suspended
    H->>M: 03 03, back to normal
    M-->>H: ff 01, OK
    Note over M: the ring lights up white
```

It goes back to normal automatically, even after an error or Ctrl-C. With
`play(..., keep=True)`, the function returns at once and calling
`back_to_normal()` is up to you.

## Errors

They all inherit from `MirrorError`.

| Error | Cause |
|---|---|
| `MirrorNotFound` | not plugged in, or missing udev rule |
| `MirrorDisconnected` | disappeared during the exchange |
| `NoReply` | no reply within 2 s: it may be frozen, replug it |
| `CommandRefused` | refused by the device, or by tain because it touches the firmware |

## Raw commands

`request(command, data)` sends any command from the [protocol](protocol.md) and
returns the `Frame` it receives:

```python
print(mirror.request(0x01FF, b"hello"))   # echo
```

On the command line: `tain raw 0307`.
