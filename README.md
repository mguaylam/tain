<p align="center">
  <img src="images/io.github.mguaylam.Tain.svg" width="128" alt="tain logo: a mirror surrounded by three arcs of light">
</p>

<h1 align="center">tain</h1>

<p align="center">
  A Python library that brings the <strong>Violet mir:ror</strong> RFID reader back to life on Linux,<br>
  without the official software or its long-gone servers.
</p>

<p align="center">
  <a href="docs/library.md">Library</a> ·
  <a href="docs/protocol.md">Protocol</a> ·
  <a href="docs/experiments.md">Experiments</a> ·
  <a href="docs/leads.md">Leads</a> ·
  <a href="docs/mirware-analysis.md">mirware analysis</a>
</p>

> **Tain** (French, pronounced roughly “tan”) is the thin layer of metal behind a
> pane of glass: it is what makes it a mirror.

## What it can do

| | |
|---|---|
| ✅ | Read tags being placed and removed |
| ✅ | Detect when the device is flipped over |
| ✅ | Set the ring's colour, as a whole or by thirds |
| ✅ | Play light choreographies in the Nabaztag's `.chor` format |
| 🧪 | Replace its built-in reactions: [still to try](docs/leads.md) |
| ❌ | Play a sound or set the volume: command unknown |
| ❌ | Firmware: never published, as far as we know |

This is an early version, written in Python (3.11 or later) with no dependencies.

## Installation

**1. Grant access to the device** with [70-mirror.rules](70-mirror.rules), then replug
the mir:ror:

```sh
sudo cp 70-mirror.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

**2. Install tain**, the library in your project or the command on its own:

```sh
uv add git+https://github.com/mguaylam/tain            # the library
uv tool install git+https://github.com/mguaylam/tain   # the command
```

## The library

Names are in French: `couleur` is colour, `attendre` wait, `jouer` play.

```python
from tain import Choregraphie, Miroir, PucePosee

with Miroir() as miroir:
    miroir.jouer(
        Choregraphie()
        .couleur("rouge", led=1).attendre(0.5)   # red, then wait
        .couleur("vert", led=2).attendre(0.5)    # green
        .couleur("bleu", led=3).attendre(1)      # blue
        .eteindre()                              # off
    )
    for evenement in miroir.evenements():
        if isinstance(evenement, PucePosee):     # a tag was placed
            print("Hello", evenement.puce)
```

See [docs/library.md](docs/library.md) for the full guide.

## The command

The library comes with a small command, handy for trying things out.

```sh
tain info                                # serial number, versions, orientation
tain ecoute                              # listen for tags and flips, Ctrl-C to quit
tain couleur vert                        # the whole ring in green for 2 s
tain couleur ff8000 --led 1,3 --duree 5  # two thirds in orange for 5 s
tain chore dance.chor --duree 10         # play a Nabaztag choreography
tain normal                              # restore its built-in reactions
```

To react to tags from a script, `tain ecoute --json` prints one object per line:

```json
{"heure": "2026-12-14T17:09:00-05:00", "type": "puce_posee", "puce": "d0021a053b4546d1"}
```

## The ring

<p align="center">
  <img src="images/leds.svg" width="720" alt="Seen from above with the cable at the back: LED 1 is next to the cable, LED 2 on the right, LED 3 on the left. LED 0 drives the whole ring.">
</p>

The diagram shows the colours set by this test:

```python
Choregraphie().couleur("rouge", led=1).couleur("vert", led=2).couleur("bleu", led=3)
```

## Play with it in the browser

[**mguaylam.github.io/tain**](https://mguaylam.github.io/tain/) is a little page
to paint the ring and read tags without installing anything but the udev rule. It
needs Chrome, Chromium or Edge on a computer, and can pretend to have a mir:ror if
you don't.

## Good to know

- **It freezes when no program is listening to it.** Keep
  your program reading `evenements()`, or `tain ecoute` running. Replugging it has
  always fixed it. [More about this](docs/protocol.md#why-it-freezes).
- **tain never touches the firmware.** Of all the commands in interface `04`, it
  only sends the two that read versions: someone else's mir:ror was bricked by
  trying the others.

## Development

```sh
PYTHONPATH=src python3 -m unittest discover -s tests   # Python library
node --test tests/*.mjs                                # web page
```

The tests use a fake mir:ror, so no device is needed.

<sub>Independent project, not affiliated with Violet or its successors. “mir:ror”
and “Nabaztag” belong to their respective owners.</sub>
