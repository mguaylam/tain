# The Violet mir:ror USB protocol

This document gathers what is known about the mir:ror protocol (USB `1da8:1301`).
The sources are:

- the disassembly of `libMirrorCoreLib.so`, the library of the official “mirware”
  software for Linux (2008 version, recovered from the Wayback Machine; see
  [mirware-analysis.md](mirware-analysis.md));
- the code of [mirlite](https://github.com/suan/mirlite) and
  [ruby-mirror](https://github.com/leh/ruby-mirror);
- our experiments of 14 and 15 December 2026 on one mir:ror, serial number
  `384FFFFF` (see [experiments.md](experiments.md)).

Each point is labelled **verified** (tested on the device), **code** (read in
mirware but not tested), **source** (reported by someone else) or **hypothesis**.

## Hardware

- Full-speed USB, generic HID class. The descriptor declares no standard usage:
  page `0xFF00` (vendor), 64 bytes in and 64 bytes out, on interrupt endpoints
  (16 ms).
- On Linux, the kernel handles it with `hid-generic` and creates a
  `/dev/hidrawN` node. The udev rule in this repository (`70-mirror.rules`)
  grants access to the logged-in user.
- Internal chips, according to a 2011 Arduino forum thread based on a blurry
  photo (**hypothesis**): NXP LPC2141 (ARM7) and NXP MFRC523 (13.56 MHz reader,
  ISO 14443 A and B).
- **Verified**: it reads Ztamps (8-byte identifier, `d002…`) and various
  contactless cards with 4-byte identifiers. It can read several tags at once.

## Frame format

Frames are 64 bytes long. The device does not use report identifiers, so when
writing to hidraw the frame is prefixed with a `0x00` byte.

| Byte | Content |
|---|---|
| 0 | type: `01` device, `02` tag, `03` choreography, `04` firmware, `ff` status |
| 1 | command |
| 2–3 | message identifier. mirware writes it in big-endian, and the device returns it unchanged in its reply. It is 0 in spontaneous events. |
| 4 | data length |
| 5… | data |

## Spontaneous events (verified)

| Frame | Meaning |
|---|---|
| `01 04` | right way up |
| `01 05` | flipped, face down on the table |
| `02 01` + identifier | tag placed |
| `02 02` + identifier | tag removed |

mirlite swaps the meanings of `01 04` and `01 05`. The meanings given here have
been verified.

mirware never acknowledges these events (code).

## Status replies

| Frame | Meaning | Status |
|---|---|---|
| `ff 01` | **OK**, acknowledgement. mirlite wrongly called it “invalid parameters”. | verified |
| `ff 02` | unknown command | verified |
| `ff 03` | unknown interface, or firmware error: nomzit gets it for `04 00` to `04 03` | source |
| `ff 32` | no space left for the choreography | code |
| `ff 33` | undefined choreography | verified |
| `ff c8` | handled by mirware along with acknowledgements, meaning unknown | code |

## Commands

| Command | Data | Reply | Meaning | Status |
|---|---|---|---|---|
| `01 01` | – | `01 02` + 4 bytes | Identifier. Our device returns `ff ff f4 83`, which is the USB serial number `384FFFFF` with its hexadecimal digits in reverse order. | verified |
| `01 03` | – | `01 04` or `01 05` | orientation | verified |
| `01 ff` | any | `01 ff` + the same data | echo (nomzit) | source |
| `03 01` | slot(2) bank(2) size(2) + ≤ 53 bytes | `ff 01` | start sending a choreography | verified |
| `03 02` | ≤ 59 bytes | `ff 01` | next part of the choreography | verified |
| `03 03` | – | `ff 01` | restores the original choreographies and **goes back to normal mode** | verified |
| `03 04` | slot(2) bank(2) `00 00` | `ff 01` or `ff 33` | play a slot | verified |
| `03 05` | `00 96` | `ff 02` | unknown to this firmware | verified |
| `03 06` | `00 96` or `32` | `ff 01` | accepted, effect unknown. It is not the volume: no audible change, and none in `03 08`. | verified |
| `03 07` | – | `03 08` + 4 bytes | choreography state (see below) | verified |
| `04 01` | – | | “UsbUpdate” in ref-lect and libmirror. nomzit's stuck device answered `04 01` to everything. | source, ⛔ |
| `04 04` | – | `04 05` + 6 bytes | application version. Our device returns `00 0f 00 4f 03 32`. | verified |
| `04 06` | – | `04 07` + 6 bytes | bootloader version. Our device returns `00 0a 00 4b 02 ee`. | verified |
| `04 08` | – | | **erase the application** (firmware update) | code, ⛔ |
| `04 09` | 2 bytes | | start sending the firmware | code, ⛔ |
| `04 0a` | ≤ 59 bytes | | firmware data | code, ⛔ |
| `04 0b` | – | | end of the firmware | code, ⛔ |

Commands `04 01` and `04 08` to `04 0b` can leave the device without a program.
As far as we know, the firmware was never published: mirware downloaded it from
Violet's servers, which no longer exist. tain refuses to send them.

Versions are three 16-bit big-endian integers, which the factory tool displays
with a leading `0.`: its screenshot shows `000E004E0331` as version 0.14.78.817.
`00 0f 00 4f 03 32` therefore reads 0.15.79.818. Our device has application
0.15.79.818 and bootloader 0.10.75.750.

## The factory test tool

A screenshot of “Mirror Factory Test Tool 0.12”, Violet's test tool, has survived
on Blogger
(`2.bp.blogspot.com/_NcFT1bJ_drE/SPRnEuvht3I/AAAAAAAABek/GIx05u3bGz8/s1600/MirrorFactoryTestTool.jpg`).
It shows these choreography functions:

- **Download Choreo** (`id`, `bank`): this is `03 01`. The first two words are
  therefore the **identifier** and the **bank**. The screenshot shows id 10,
  bank 0; mirware used id 12, bank 0.
- **Play Choreo** (`id`, `bank`): this is `03 04`.
- **Reset all Choreos**: this is `03 03`.
- **Set Volume** (`vol`, 150 in the example): we have not found the command.
  `03 05` is unknown, and `03 06` does not change the volume. In mirware,
  `ChoreographyHandlerC::NotifySuccess` still handles the result of a volume
  change (operation 4, `setVolumeResult`), but no function sends the command:
  only `03 01` to `03 04` and `03 07` are ever sent (code).
- **Get Choreo Info** (`vol`, `heap`): this is `03 07`.
- “Magic Playback” and “Start Test”: meaning and commands unknown.

Its packet log writes frames as `type.cmd.msgid.len`, for example
`getmirrorid [1.1.1.0]` or `applversion [4.5.2.6] 000E004E0331`.

## Choreography state (`03 08`)

Four bytes of data: `MM xx HH HH`.

- `MM` is the **mode**: `04` in normal operation, `02` or `03` after a
  choreography has been played from the computer (verified).
- `xx` is `64` in normal mode. After a choreography it takes another value, which
  then stays the same (`63`, `bd`, `c1`…). Meaning unknown.
- `HH HH` is probably the choreography player's free memory. It is `00 fc` when
  idle and drops during the device's reactions (`e8`, `ac`, `64`, `04`…), then
  rises again (**hypothesis**).

⚠️ **Polling the state continuously disturbs tag reading** (verified): while it
receives `03 07` every second, the device reports some removals late, or never.
Only poll for short diagnostics.

## Choreography slots

- At startup, slots 0 to 6 and 9 exist. Slots 7, 8 and 10 to 15 answer
  “undefined” (verified). Slots 16 and above have not been tested.
- Its usual reactions (tag placed, flip…) are themselves choreographies
  (hypothesis, based on the memory drop during each reaction).
- **Slot 12** is the one mirware used for choreographies sent by the computer
  (code). It never played the other slots directly.
- Playing an original slot with `03 04` (0: nothing visible, 1: a choreography)
  blocks its reactions until it is replugged. `03 03` did not get it out of that
  state when we tried (verified).

## Sending and playing a choreography (verified)

This is mirware's sequence:

1. `03 01`: slot `00 0c`, bank `00 00`, total size on 2 bytes, then the first 53
   bytes. Wait for `ff 01`.
2. `03 02`: the rest, in packets of 59 bytes, waiting for `ff 01` after each one.
3. `03 04 00 0c 00 00 00 00`: play. The device answers `ff 01` and plays the
   choreography.
4. The device then stays in mode `02` or `03`: its usual reactions are suspended,
   and playing slot 12 again does nothing. **`03 03` brings it back to mode
   `04`**, with its original reactions.

Replugging it also restores everything.

All our commands used **bank 0**. The other banks have never been tried.

## Choreography format (partly verified)

The mir:ror accepts the Nabaztag's choreography format, as written by
[OpenJabNab](https://github.com/OpenJabNab/OpenJabNab/blob/master/server/lib/choregraphy.cpp).
A choreography is a series of instructions of the form `[delay] [opcode]
[arguments]`. The delay is counted in tempo steps since the previous instruction.

| Opcode | Arguments | Meaning | Status |
|---|---|---|---|
| `01` | t | tempo: one step lasts t × 10 ms | verified (accepted) |
| `06` | ? | reserved on the Nabaztag. On the mir:ror, free memory drops to 0 and stays there until it is replugged. No sound heard. | verified |
| `07` | led r g b `00 00` | colour of one LED | verified |
| `08` | … | ear motors on the Nabaztag, irrelevant here | – |
| `10` | – | random MIDI note on the Nabaztag. On the mir:ror: no sound. | verified |

The Nabaztag firmware (published by Mindscape, see
[ServerlessNabaztag](https://github.com/andreax79/ServerlessNabaztag/blob/master/firmware/chor/choreographic.mtl))
also defines `09` (all LEDs), `0a` (turn off one LED), `0e` (palette) and `11` to
`14` (ears, conditional jump, wait for the end of the sound). On the Nabaztag, an
unknown opcode ends the choreography.

Scanning opcodes `02` to `06`, `0b` to `0d`, `0f` and `11` to `20` (each followed
by 6 zero bytes) revealed no sound. Only `06` had a measurable effect, and the
measurements after it are skewed by the memory remaining at 0. The sound
instructions, if any, are unknown.

- The Nabaztag's 4-byte header (length, big-endian) and 4 trailing zero bytes are
  accepted but **not required**: the choreography also plays without them.
- The speaker makes a noise at the start of each colour choreography. It lasts
  longer without the header. At reduced intensity (25%), only a faint beep
  remains. Possible cause: electrical interference from the LEDs in the
  amplifier.

### LEDs (verified)

The ring is made of three RGB segments. Red, green and blue work separately on
each of them, and all three can have their own colour at the same time.

![The ring's LEDs, seen from above with the cable at the back](../images/leds.svg)

| LED | Effect | Position, cable at the back |
|---|---|---|
| 0 | the whole ring at once | – |
| 1 | the third next to the cable | back |
| 2 | the second third | right |
| 3 | the last third | left |
| 4 | nothing visible | – |

Seen from above, the thirds therefore go clockwise from the cable.

When it goes back to normal mode (`03 03`), the ring lights up white: this is its
original reaction.

## What the Violet platform did

Mindscape published the source code of Violet's server in 2011
(`code.google.com/p/nabaztag-source-code`, archived at
`storage.googleapis.com/google-code-archive-source/v2/code.google.com/nabaztag-source-code/source-archive.zip`).
It shows that:

- `WEB-INF/conf/mirror.properties` declares what the mir:ror can do:
  `net.violet.choregraphy.mirror = 1`, `net.violet.sound = 1`,
  `net.violet.palette = 0` and `net.violet.tts = 0`.
- Sounds were **MP3 files that mirware played on the computer's speakers**, not on
  the mir:ror's own speaker.
- Choreographies were the **same `.chor` files as for the Nabaztag**, produced by
  `net.violet.platform.chor.DanceGenerator`: tempo `01`, LED `07`, palette `0e`,
  motor `08`. The platform therefore had no documented way to play a sound on the
  mir:ror's speaker, which seems to serve only its original reactions.

## Other sources

- [Phil, “Decoding the mir:ror comms protocol”](https://web.archive.org/web/20120304064850/http://blog.nomzit.com/2010/01/30/decoding-the-mirror-comms-protocol/)
  (2010), called “nomzit” here. Phil sent every command without parameters. On
  interface `03`: `03 01`, `03 03` and `03 06` → `ff 01`, `03 04` → `ff 33`,
  `03 07` → `04 64 00 f8`. Phil heard “chirps” while exploring interface `03`,
  and **bricked the mir:ror** by scanning interface `04` (the suspect is `04 09`,
  which puts the device in USB update mode). The comments add that three LEDs
  light the ring, and that unplugging the speaker also disabled the orientation
  sensor.
- [guyou/ref-lect](https://github.com/guyou/ref-lect) (2015): a driver in Vala, a
  PAM module to log in with a tag, and `erawrim`. It knows no additional commands.
- The [mir:ror section of nabaztag.forumactif.fr](https://nabaztag.forumactif.fr/f70-mirror-mon-beau-mirror)
  (in French): in 2015, nobody there knew how to change the colours or sounds.

## History

- Launched by Violet, the maker of the Nabaztag, and sold from September 2008. It
  worked with the “mirware” software, which relied on Violet's servers.
- Violet went bankrupt in 2009 and was taken over by Mindscape, then by Aldebaran
  in 2011. The servers are closed.

## Why it freezes

**It freezes when no program is listening to it** (verified; the explanation is a
hypothesis). On Linux, the kernel only collects a HID device's reports while a
program has it open. The rest of the time, the mir:ror's events have nowhere to
go, and it apparently gets stuck waiting to send them.

- With `tain ecoute` running, it handled 12 events in a row (tags and flips)
  without freezing. It does not freeze either while connected to the web page.
- With no program listening, it froze after some use. Opening it then released a
  waiting event within the same second. This was seen twice.
- Several times it “woke up” when a program opened it, and froze after a program
  closed it. A typical case: it reacts to the first flip, but not to the next one.
- USB itself keeps working during a freeze: the device still answers `03 07`,
  reports mode `04` and shows its memory as free. The state does not reveal the
  freeze (verified).
- mirware kept a thread reading all the time (`MirrorDeviceC::StartReadThread`,
  code).

So **keep the device open while using it**: with `tain ecoute`, or the
[web page](https://mguaylam.github.io/tain/) while connected.

Still unexplained:

- It once seemed to restart without disconnecting from USB.
- Playing original slots 0 or 1 blocks its reactions until it is replugged.
- Sending a command during one of its reactions was our first suspect. It may
  have been a coincidence, but the web page still waits 2 s to be safe.
- It requests 500 mA and froze both behind three USB hubs and when connected
  directly, so the power supply is probably not the cause.
