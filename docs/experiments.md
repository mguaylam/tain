# Experiment log

Experiments on a mir:ror running version 0.15.79.818, connected to a computer
running Fedora. The conclusions are in [protocol.md](protocol.md); this log keeps
what was done and observed, failures included.

## 14 December 2026

### Reactions and reading

| Experiment | Observation |
|---|---|
| Flip the device | `01 05` face down, `01 04` right way up |
| Place and remove tags | `02 01` and `02 02` with the identifier. Ztamps (8 bytes) and cards with 4-byte identifiers are read. |
| Leave it idle | a mauve halo in normal conditions |
| Poll its state every second | some tag removals reported late, or never |

### Choreographies

| Experiment | Observation |
|---|---|
| `03 04` on slots 0 to 20 in a row | the device seemed overwhelmed; loop stopped before the end |
| `03 04` on slot 0 | nothing visible, no reaction to tags until replugged |
| `03 04` on slot 1 | one choreography seen, then no more tag reading; it can be flipped over but does not light up again |
| Red, green, blue on slot 12 | colours seen, then no more reactions |
| Same without the end bytes, then without the header | colours seen, the device still gets stuck |
| `03 03` after the choreography | back to normal, mode `04` |

### LEDs

Red, green, blue then white, 2 s each, one LED at a time.

| LED | Observation |
|---|---|
| 0 | the whole ring |
| 1 | the third next to the cable |
| 2 | the second third |
| 3 | the last third |
| 4 | nothing |

The final white, on the whole ring, comes from going back to normal.

### Sound and volume

| Experiment | Observation |
|---|---|
| Opcode `10` (random MIDI note on the Nabaztag) | no sound |
| Opcodes `02` to `06`, `0b` to `0d`, `0f`, `11` to `20` | no sound; `06` makes free memory drop to 0 |
| `03 05` with `00 96` | unknown command |
| `03 06` with `00 96`, then `32` | accepted, no change in volume |
| Colours at full intensity | noise at the start, reduced to a faint beep at 25% |

### Power supply

Connected directly to the computer instead of through three levels of hubs: it
still froze, then woke up by itself. Inconclusive.

## 15 December 2026, with the tain library

| Experiment | Observation |
|---|---|
| `tain info` | correct serial number, versions and orientation; normal mode |
| Red on LED 1, green on LED 2, blue on LED 3, all at once | the three colours, each on its own third. Cable at the back: red next to the cable, green on the right. |
| Back to normal, twice | mode `04` |
| `tain ecoute` for 60 s, on a device that had already frozen, through three levels of hubs | one removal and one placement of the same Ztamp within the first second, then nothing |
| One state request right after that | answered normally: `04 64 00 fc` |
| Replugged, then `tain ecoute` left running while placing and flipping | 12 events in a row, no freeze |
| Connect it to the web page in Chromium | it does not freeze while the page is connected. Painting and the little shows work. |
| Use it with no program listening | it freezes. Opened with `tain ecoute`, it immediately sends a waiting event (a tag removal). |
