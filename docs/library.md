# The tain library

```python
from tain import Miroir

with Miroir() as miroir:
    miroir.couleur("mauve")
```

`Miroir()` finds the device by itself. To pick one: `Miroir("/dev/hidraw13")`.

Names are in French. The main ones:

| Name | Meaning |
|---|---|
| `Miroir` | the device |
| `couleur`, `attendre`, `eteindre`, `jouer` | colour, wait, turn off, play |
| `evenements` | events |
| `PucePosee`, `PuceRetiree`, `Retournement` | tag placed, tag removed, flipped over |
| `duree` | duration, in seconds |

## Reading

| Method | Returns |
|---|---|
| `evenements(duree=None)` | events as they happen, endlessly by default |
| `a_l_endroit()` | `True` if it is the right way up |
| `numero_serie()` | serial number, such as `"384FFFFF"` |
| `version_application()`, `version_bootloader()` | such as `"0.15.79.818"` |
| `etat()` | `Etat(mode, valeur, memoire)`. `etat().normal` tells whether its reactions are active. |

There are three events:

```python
from tain import PucePosee, PuceRetiree, Retournement

for evenement in miroir.evenements():
    match evenement:
        case PucePosee(puce):
            print("placed", puce)
        case PuceRetiree(puce):
            print("removed", puce)
        case Retournement(a_l_endroit):
            print("right way up" if a_l_endroit else "upside down")
```

An event that arrives during another command is not lost: the next call to
`evenements()` returns it.

> ⚠️ Do not call `etat()` in a loop: it disturbs tag reading.

## Lighting the ring

```python
miroir.couleur("vert")                         # the whole ring in green, 2 s
miroir.couleur("#ff8000", led=1, duree=5)      # one third, 5 s
miroir.couleur((0, 0, 255), led=(2, 3))        # two thirds
```

A colour is a French name (`tain.COULEURS`), a hexadecimal code or an RGB triplet.
The LEDs are described in [the README](../README.md#the-ring).

## Composing a choreography

```python
from tain import Choregraphie

danse = Choregraphie(pas_ms=50)
for _ in range(3):
    danse.couleur("rouge").attendre(0.2).couleur("bleu").attendre(0.2)
danse.eteindre()

miroir.jouer(danse)
```

- `pas_ms` is the time step, in milliseconds. Waits are rounded to it, and one
  wait lasts 255 steps at most.
- Colours are added at the current time; `attendre()` moves time forward.
- To play a `.chor` file, pass its bytes and a duration:
  `miroir.jouer(open("dance.chor", "rb").read(), duree=10)`.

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
`jouer(..., garder=True)`, the function returns at once and calling `normal()` is
up to you.

## Errors

They all inherit from `ErreurMiroir`.

| Error | Cause |
|---|---|
| `MiroirIntrouvable` | not plugged in, or missing udev rule |
| `MiroirDebranche` | disappeared during the exchange |
| `PasDeReponse` | no reply within 2 s: it may be frozen, replug it |
| `CommandeRefusee` | refused by the device, or by tain because it touches the firmware |

## Raw commands

`requete(commande, donnees)` sends any command from the [protocol](protocol.md)
and returns the `Trame` (frame) it receives:

```python
print(miroir.requete(0x01FF, b"hello"))   # echo
```

On the command line: `tain brut 0307`.
