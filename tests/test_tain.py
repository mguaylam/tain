"""Tests without a device: a fake mir:ror answers at the other end of a socket."""

import contextlib
import io
import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import tain
from tain import cli
from tain.protocol import Frame


class FakeMirror:
    """Answers like the device, and keeps the frames it receives."""

    REPLIES = {
        0x0101: (0x0102, "fffff483"),
        0x0103: (0x0104, ""),
        0x0307: (0x0308, "046400fc"),
        0x0404: (0x0405, "000f004f0332"),
        0x0406: (0x0407, "000a004b02ee"),
    }

    def __init__(self):
        self.host, self.device = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.received: list[Frame] = []
        self.before_reply: list[Frame] = []
        self.refusals: dict[int, int] = {}
        self.silent = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while raw := self.device.recv(100):
            assert len(raw) == 65 and raw[0] == 0
            frame = Frame.decode(raw[1:])
            self.received.append(frame)
            for spontaneous in self.before_reply:
                self.report(spontaneous)
            if self.silent:
                continue
            command, data = self.REPLIES.get(frame.command, (0xFF01, ""))
            if frame.command in self.refusals:
                command, data = self.refusals[frame.command], ""
            self.report(Frame(command, frame.message, bytes.fromhex(data)))

    def report(self, frame):
        self.device.send(frame.encode())

    @property
    def commands(self):
        return [f.command for f in self.received]


class WithFakeMirror(unittest.TestCase):
    def setUp(self):
        self.fake = FakeMirror()
        fd = os.dup(self.fake.host.fileno())
        with mock.patch("tain.device.os.open", return_value=fd):
            self.mirror = tain.Mirror("/dev/fake", timeout=0.2)
        self.addCleanup(self.fake.device.close)
        self.addCleanup(self.fake.host.close)
        self.addCleanup(self.mirror.close)
        patch = mock.patch("tain.device.time.sleep")
        self.sleep = patch.start()
        self.addCleanup(patch.stop)


class TestMirror(WithFakeMirror):
    def test_information(self):
        self.assertEqual(self.mirror.serial_number(), "384FFFFF")
        self.assertEqual(self.mirror.application_version(), "0.15.79.818")
        self.assertEqual(self.mirror.bootloader_version(), "0.10.75.750")
        self.assertTrue(self.mirror.is_upright())
        self.assertEqual(self.mirror.state(), tain.State(4, 0x64, 0xFC))

    def test_events(self):
        self.fake.report(Frame(0x0201, 0, bytes.fromhex("d0021a053b4546d1")))
        self.fake.report(Frame(0x0202, 0, bytes.fromhex("01020304")))
        self.fake.report(Frame(0x0105))
        self.assertEqual(
            list(self.mirror.events(0.1)),
            [
                tain.TagPlaced("d0021a053b4546d1"),
                tain.TagRemoved("01020304"),
                tain.Flipped(upright=False),
            ],
        )

    def test_event_received_during_a_request_is_kept(self):
        self.fake.before_reply = [Frame(0x0201, 0, b"\x01\x02")]
        self.mirror.serial_number()
        self.assertEqual(next(self.mirror.events(0.1)), tain.TagPlaced("0102"))

    def test_firmware_commands_are_never_sent(self):
        for command in set(range(0x0400, 0x0500)) - {0x0404, 0x0406}:
            with self.assertRaises(tain.CommandRefused):
                self.mirror.request(command)
        self.assertEqual(self.fake.received, [])

    def test_message_number_is_never_zero(self):
        self.mirror._message = 0xFFFF
        self.mirror.state()
        self.assertEqual(self.fake.received[0].message, 1)

    def test_color_gives_reactions_back(self):
        self.mirror.color("red")
        self.assertEqual(self.fake.commands, [0x0301, 0x0304, 0x0303])
        self.assertEqual(self.fake.received[1].data.hex(), "000c00000000")
        self.sleep.assert_called_once_with(2.5)

    def test_long_choreography_is_split(self):
        raw = bytes(range(200))
        self.mirror.play(raw, duration=1)
        sent = self.fake.received[:-2]
        self.assertEqual([f.command for f in sent], [0x0301, 0x0302, 0x0302, 0x0302])
        self.assertEqual(sent[0].data[:6].hex(), "000c000000c8")
        self.assertEqual(sent[0].data[6:] + b"".join(f.data for f in sent[1:]), raw)

    def test_keep_does_not_go_back_to_normal(self):
        self.mirror.play(b"\x00\x01\x0a", keep=True)
        self.assertEqual(self.fake.commands, [0x0301, 0x0304])

    def test_ctrl_c_gives_reactions_back(self):
        self.sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.mirror.color("blue")
        self.assertEqual(self.fake.commands[-1], 0x0303)

    def test_refused_by_the_device(self):
        self.fake.refusals = {0x0301: 0xFF32}
        with self.assertRaisesRegex(tain.CommandRefused, "no space left"):
            self.mirror.color("blue")
        self.assertEqual(self.fake.commands, [0x0301, 0x0303])

    def test_frozen(self):
        self.fake.silent = True
        with self.assertRaises(tain.NoReply):
            self.mirror.state()

    def test_unplugged(self):
        self.fake.device.shutdown(socket.SHUT_RDWR)
        with self.assertRaises(tain.MirrorDisconnected):
            list(self.mirror.events(0.1))


class TestChoreography(unittest.TestCase):
    def test_bytes_verified_on_the_device(self):
        # The format played on a real mir:ror on 14 December 2026.
        c = tain.Choreography().color("red").wait(2).off()
        self.assertEqual(bytes(c).hex(), "00010a" + "000700ff00000000" + "1407000000000000")
        self.assertEqual(c.duration, 2)

    def test_several_leds_at_once(self):
        c = tain.Choreography().wait(1).color("green", led=(1, 3))
        self.assertEqual(bytes(c).hex(), "00010a" + "0a070100ff000000" + "00070300ff000000")

    def test_limits(self):
        with self.assertRaises(ValueError):
            tain.Choreography().wait(26)
        with self.assertRaises(ValueError):
            tain.Choreography().color("green", led=4)
        with self.assertRaises(ValueError):
            tain.Choreography(step_ms=5)

    def test_colors(self):
        for color in ("green", "GREEN", "#00ff00", "00FF00", (0, 255, 0)):
            self.assertEqual(tain.parse_color(color), (0, 255, 0))
        for color in ("gren", "00ff", (0, 0, 256)):
            with self.assertRaises(ValueError):
                tain.parse_color(color)


class TestFind(unittest.TestCase):
    def test_find(self):
        with tempfile.TemporaryDirectory() as root:
            for name, hid in (("hidraw0", "046D:0000C52B"), ("hidraw3", "00001DA8:00001301")):
                (Path(root) / name / "device").mkdir(parents=True)
                (Path(root) / name / "device" / "uevent").write_text(f"HID_ID=0003:{hid}\n")
            self.assertEqual(tain.find(root), "/dev/hidraw3")

    def test_not_found(self):
        with tempfile.TemporaryDirectory() as root, self.assertRaises(tain.MirrorNotFound):
            tain.find(root)


class TestCommand(WithFakeMirror):
    def run_tain(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli, "Mirror", return_value=self.mirror),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = cli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_info(self):
        code, out, _ = self.run_tain("info")
        self.assertEqual(code, 0)
        self.assertIn("0.15.79.818", out)

    def test_listen_json(self):
        self.fake.report(Frame(0x0201, 0, b"\xd0\x02"))
        _, out, _ = self.run_tain("listen", "--json", "--duration", "0.1")
        item = json.loads(out)
        self.assertEqual((item["type"], item["tag"]), ("tag_placed", "d002"))

    def test_color(self):
        code, _, _ = self.run_tain("color", "green", "--led", "1,2", "--duration", "60")
        self.assertEqual(code, 0)
        self.assertEqual(self.fake.commands, [0x0301, 0x0304, 0x0303])

    def test_play(self):
        with tempfile.NamedTemporaryFile(suffix=".chor") as f:
            f.write(b"\x00\x01\x0a")
            f.flush()
            self.assertEqual(self.run_tain("play", f.name)[0], 0)
        self.assertEqual(self.fake.received[0].data.hex(), "000c0000000300010a")

    def test_raw_refuses_firmware_commands(self):
        code, _, err = self.run_tain("raw", "0409")
        self.assertEqual(code, 1)
        self.assertIn("firmware", err)


if __name__ == "__main__":
    unittest.main()
