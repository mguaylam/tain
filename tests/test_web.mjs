// Run with: node --test tests/
import assert from "node:assert/strict";
import { test } from "node:test";

import { allowed, Choreography, decode, encode, Mirror, PretendDevice } from "../web/mirror.js";

const hex = (bytes) => Buffer.from(bytes).toString("hex");

async function connect(options) {
  const device = new PretendDevice();
  const mirror = new Mirror(device, { timeout: 100, calm: 0, ...options });
  await mirror.open();
  return { device, mirror, commands: () => device.sent.map((s) => s.command) };
}

test("frames round-trip", () => {
  const frame = encode(0x0301, 0x1234, [1, 2, 3]);
  assert.equal(frame.length, 64);
  assert.deepEqual(decode(frame), { command: 0x0301, message: 0x1234, data: Uint8Array.of(1, 2, 3) });
  assert.equal(decode(new Uint8Array(64)), null);
});

test("same bytes as the Python library, verified on the device", () => {
  const c = new Choreography().color([255, 0, 0]).wait(2).off();
  assert.equal(hex(c.bytes), "00010a000700ff000000001407000000000000");
  assert.equal(c.duration, 2);
});

test("the firmware interface is closed, except for versions", async () => {
  for (let c = 0x0400; c < 0x0500; c++) assert.equal(allowed(c), c === 0x0404 || c === 0x0406);
});

test("reads information", async () => {
  const { mirror } = await connect();
  assert.deepEqual(await mirror.info(), {
    serial: "4321FFFF",
    application: "0.15.79.818",
    bootloader: "0.10.75.750",
    upright: true,
  });
});

test("splits long choreographies and goes back to normal", async () => {
  const { device, mirror, commands } = await connect();
  const c = new Choreography(10);
  for (let i = 0; i < 20; i++) c.color([i, 0, 0]).wait(0.01);
  await mirror.play(c);
  assert.deepEqual(commands(), [0x0301, 0x0302, 0x0302, 0x0304, 0x0303]);
  const sent = [device.sent[0].data.slice(6), device.sent[1].data, device.sent[2].data];
  assert.equal(sent.map(hex).join(""), hex(c.bytes));
  assert.equal(hex(device.sent[3].data), "000c00000000");
});

test("stop ends it early, still going back to normal", async () => {
  const { mirror, commands } = await connect();
  const started = performance.now();
  await mirror.play(new Choreography().color([1, 1, 1]).wait(20), () => mirror.stop());
  assert.ok(performance.now() - started < 1000);
  assert.equal(commands().at(-1), 0x0303);
});

test("tags and flips become events", async () => {
  const { device, mirror } = await connect();
  const seen = [];
  mirror.addEventListener("tag", (e) => seen.push(e.detail));
  mirror.addEventListener("flip", (e) => seen.push(e.detail));
  device.tag("d0021a053b4546d1", true);
  device.tag("d0021a053b4546d1", false);
  device.flip(false);
  assert.deepEqual(seen, [
    { id: "d0021a053b4546d1", placed: true },
    { id: "d0021a053b4546d1", placed: false },
    { upright: false },
  ]);
});

test("waits for its reaction to end before sending anything", async () => {
  const { device, mirror } = await connect({ calm: 80 });
  device.tag("01020304", true);
  const sending = mirror.normal();
  await new Promise((done) => setTimeout(done, 40));
  assert.equal(device.sent.length, 0);
  await sending;
  assert.equal(device.sent.length, 1);
});

test("a silent device is reported as frozen, and does not block what follows", async () => {
  const { device, mirror } = await connect();
  const send = device.sendReport;
  device.sendReport = async () => {};
  await assert.rejects(mirror.normal(), /frozen/);
  device.sendReport = send;
  await mirror.normal();
});
