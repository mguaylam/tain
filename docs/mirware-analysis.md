# Analysing mirware

mirware is Violet's official software. Its files are **not** in this repository,
because they belong to their authors. Here is where to find them and how to
repeat the analysis.

## The installers (captured on 19 December 2008)

| System | Address | SHA-256 |
|---|---|---|
| Linux (tar.gz) | `https://web.archive.org/web/20081219174243id_/http://my.violet.net:80/mirror/download_mirware?application=linux` | `ec580f1c6b16a74b1de63f2134e5f34b6e71fbbb8aad2122a898e26f694019b3` |
| Windows (Inno Setup) | `https://web.archive.org/web/20081219183236id_/http://my.violet.net:80/mirror/download_mirware?application=windows` | `4fa4bd30089d3bc38dace9623a3466c834e0b811b532329b1eca74c4847304ef` |

The Wayback Machine sometimes answers “Temporarily Offline”: try again. The
Windows version opens with `innoextract`, not with 7z. Neither contains any
firmware or choreography.

## Disassembly

The whole protocol is in `libMirrorCoreLib.so.1.0.0` (i386, Qt), which still has
its symbols:

```sh
objdump -d -C --no-show-raw-insn libMirrorCoreLib.so.1.0.0 > core.asm
tools/function.sh core.asm 'ChoreographyHandlerC::SendPlayChoreoReport'
tools/annotate.py libMirrorCoreLib.so.1.0.0 core.asm 'MirrorDeviceC::ProcessErrorMessage'
```

`function.sh` prints one function; `annotate.py` adds the strings it refers to.

| Class | Role |
|---|---|
| `MirrorDeviceC` | connection, incoming and outgoing frames, tags, orientation |
| `ChoreographyHandlerC` | sending, playing and resetting choreographies |
| `FirmwareUploaderC` | firmware update (`04 08` to `04 0b`) |

To find a command, look for calls to
`MirrorDeviceC::SetOutputReportHeader(type, command, msgid, length)`.

## What we could not find

- **mirware 0.9.9**, a newer version: the links on `broad.violet.net`,
  `karotz.com` and `websvn.ow2.org` are dead, or archived without the file.
- **libmirror 2.0.0** (SourceForge) can still be downloaded, but knows no more
  commands than mirlite.
