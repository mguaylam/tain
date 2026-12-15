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
5. **The cause of the freezes.**
6. **Lighting a colour when a tag is placed.** This is the most natural use, but
   the command would arrive during its built-in reaction, just when it seems to
   freeze. To try with a delay. Lead 1 would avoid the problem.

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
