#!/usr/bin/env python3
"""Annotate a function's disassembly with the strings addressed through %ebx (i386 PIC).

annotate.py libMirrorCoreLib.so.1.0.0 core.asm 'MirrorDeviceC::ProcessErrorMessage'
"""

import re
import subprocess
import sys

if len(sys.argv) != 4:
    sys.exit(__doc__)
lib, asm, name = sys.argv[1:]
data = open(lib, "rb").read()
# LOAD segments: virtual address -> file offset
segs = []
for line in subprocess.run(
    ["readelf", "-lW", lib], capture_output=True, text=True
).stdout.splitlines():
    p = line.split()
    if p and p[0] == "LOAD":
        off, va, fsz = int(p[1], 16), int(p[2], 16), int(p[4], 16)
        segs.append((va, off, fsz))


def s_at(va):
    for v, o, n in segs:
        if v <= va < v + n:
            o2 = o + va - v
            e = data.index(b"\0", o2)
            return data[o2:e].decode("latin1")
    return None


lines, on = [], False
for line in open(asm):
    if re.match(r"^[0-9a-f]+ <", line):
        on = name in line and "@plt" not in line
    elif on:
        lines.append(line.rstrip())
ebx = None
for i, line in enumerate(lines):
    m = re.search(r"add\s+\$0x([0-9a-f]+),%ebx", line)
    if m and ebx is None and i > 0:
        addr = int(lines[i].split(":")[0], 16)
        ebx = addr + int(m.group(1), 16)
    m = re.search(r"lea\s+(-?)0x([0-9a-f]+)\(%ebx\)", line)
    if m and ebx:
        va = ebx + (-1 if m.group(1) else 1) * int(m.group(2), 16)
        s = s_at(va)
        if s and len(s) > 1:
            line += f'    ; "{s[:70]}"'
    if (
        re.search(r"cmp|lea .*ebx|call .*(Choreo|Firmware|Mirror|emit|activate)|j[a-z]+ ", line)
        or "esp)" in line
        and "$" in line
    ):
        print(line)
