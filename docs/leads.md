# Leads to explore

## Safety rules

- One command at a time, while watching the device, and never during one of its
  reactions.
- Do not poll its state continuously.
- Never send `04 01`, nor `04 08` to `04 0b`. Someone else's mir:ror was bricked
  by scanning interface `04`.
- Restore normal behaviour with `03 03`, or else by replugging it.

## Without touching the firmware

1. **Replace its built-in reactions.** Slots 0 to 6 and 9 exist at startup and may
   be its reactions. Experiment: write a colour to slot 2 with `03 01`, without
   playing it, then place a tag. If it works, its colours can be chosen, and it
   might even be silenced.
2. **The other banks.** Only bank 0 has been used.
3. **`03 06` without parameters.** Phil (nomzit) heard “chirps” while exploring
   interface `03`.
4. **The palette (`0e`) and fades**, for richer animations.
5. **Confirm the cause of the freezes** (see
   [protocol.md](protocol.md#why-it-freezes)). Experiment: with no program
   listening, place a tag a few times until it stops reacting, then run
   `tain ecoute`. The waiting events should arrive at once. If so, a small
   background service would fix it, or the kernel option
   `usbhid.quirks=0x1da8:0x1301:0x400` (`HID_QUIRK_ALWAYS_POLL`, not tried),
   which makes Linux read it all the time.
6. **Lighting a colour when a tag is placed.** This is the most natural use, but
   the command would arrive during its built-in reaction. To try with a delay.

## Connecting it to an ESP32

It looks possible, but has not been tried. The mir:ror needs a USB **host**, so:

- **Board**: an ESP32-S3, ESP32-S2 or ESP32-P4. The original ESP32, the C3 and
  the C6 cannot act as a USB host.
- **Software**: Espressif's
  [`usb_host_hid`](https://components.espressif.com/components/espressif/usb_host_hid)
  component for ESP-IDF. The mir:ror is a full-speed HID device with 64-byte
  reports, which fits.
- **Power**: it requests 500 mA at 5 V. Many boards do not supply 5 V on their USB
  host port, so it may have to be wired separately.
- **To check**: that component sends reports through the control endpoint
  (`SET_REPORT`), while Linux uses the mir:ror's OUT endpoint. Reading tags does
  not depend on it, but lighting the ring does.

An ESP32 would listen all the time, which should avoid the freezes, and could
send tags to Home Assistant over Wi-Fi without any computer.

## The firmware

As far as we know, it was never published. We are looking for a copy, its source
code, how to build it and the format of the updates. We have written to people
close to Violet and to the Nabaztag community.

- According to the reflek:tor project, the author is Vinzenz Weber. Their blog,
  `zubzone.com`, is gone.
- Without an answer, the remaining option is to open the device and read the chip
  over JTAG, if it is not locked. The chip model (LPC2141) is still to be
  confirmed.
- [Naboot](https://github.com/ClaraVnk/nabaztag), the custom firmware for the
  Nabaztag:tag, shows what becomes possible when the source code exists.
