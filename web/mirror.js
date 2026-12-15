// Talks to a Violet mir:ror through WebHID. See docs/protocol.md.

export const FILTER = { vendorId: 0x1da8, productId: 0x1301 };
export const RING = 0;
const FRAME = 64;
const MAX_DATA = FRAME - 5;
const HOST_SLOT = 12;
const OK = 0xff01;

const REFUSALS = {
  0xff02: "unknown command",
  0xff03: "unknown interface",
  0xff32: "no space left for this choreography",
  0xff33: "undefined choreography",
};

// Interface 04 updates the firmware, and scanning it has bricked a mir:ror.
// Only the two version requests are allowed.
export const allowed = (command) =>
  command >> 8 !== 0x04 || command === 0x0404 || command === 0x0406;

export function encode(command, message, data = []) {
  if (data.length > MAX_DATA) throw new RangeError(`${data.length} bytes, ${MAX_DATA} at most`);
  const frame = new Uint8Array(FRAME);
  frame.set([command >> 8, command & 0xff, message >> 8, message & 0xff, data.length]);
  frame.set(data, 5);
  return frame;
}

export function decode(bytes) {
  if (bytes.length < 5 || bytes.every((b) => b === 0)) return null;
  return {
    command: (bytes[0] << 8) | bytes[1],
    message: (bytes[2] << 8) | bytes[3],
    data: bytes.slice(5, 5 + bytes[4]),
  };
}

const hex = (bytes) => Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
const word = (n) => [n >> 8, n & 0xff];
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

/** Colours and waits, in the Nabaztag's .chor format. */
export class Choreography {
  #bytes;
  #step;
  #delay = 0;
  #steps = 0;
  /** What each LED shows and when, in seconds: lets the page draw the same thing. */
  cues = [];

  constructor(stepMs = 100) {
    const tempo = Math.floor(stepMs / 10);
    if (!(tempo >= 1 && tempo <= 255)) throw new RangeError("stepMs must be between 10 and 2550");
    this.#step = tempo / 100;
    this.#bytes = [0, 0x01, tempo];
  }

  get duration() {
    return this.#steps * this.#step;
  }

  get bytes() {
    return Uint8Array.from(this.#bytes);
  }

  color(rgb, led = RING) {
    if (!(led >= 0 && led <= 3)) throw new RangeError("LEDs go from 0 (ring) to 3");
    this.#bytes.push(this.#delay, 0x07, led, ...rgb, 0, 0);
    this.#delay = 0;
    this.cues.push({ at: this.duration, led, rgb });
    return this;
  }

  wait(seconds) {
    const steps = Math.max(1, Math.round(seconds / this.#step));
    if (this.#delay + steps > 255) throw new RangeError("wait too long for this step");
    this.#delay += steps;
    this.#steps += steps;
    return this;
  }

  off() {
    return this.color([0, 0, 0]);
  }
}

/**
 * Events: "tag" {id, placed}, "flip" {upright}, "busy" {reason}, "gone".
 * `device` is a WebHID HIDDevice, or anything that behaves like one.
 */
export class Mirror extends EventTarget {
  #device;
  #timeout;
  #calm;
  #message = 0;
  #pending = new Map();
  #lastEvent = -Infinity;
  #queue = Promise.resolve();
  #stop = null;
  #onReport = (event) => this.#receive(new Uint8Array(event.data.buffer, event.data.byteOffset, event.data.byteLength));

  constructor(device, { timeout = 2000, calm = 2000 } = {}) {
    super();
    this.#device = device;
    this.#timeout = timeout;
    this.#calm = calm;
  }

  async open() {
    if (!this.#device.opened) await this.#device.open();
    this.#device.addEventListener("inputreport", this.#onReport);
  }

  async close() {
    this.#device.removeEventListener("inputreport", this.#onReport);
    if (this.#device.opened) await this.#device.close();
  }

  #emit(type, detail) {
    this.dispatchEvent(new CustomEvent(type, { detail }));
  }

  #receive(bytes) {
    const frame = decode(bytes);
    if (!frame) return;
    if (frame.message !== 0) {
      this.#pending.get(frame.message)?.(frame);
      return;
    }
    this.#lastEvent = performance.now();
    if (frame.command === 0x0201 || frame.command === 0x0202) {
      this.#emit("tag", { id: hex(frame.data), placed: frame.command === 0x0201 });
    } else if (frame.command === 0x0104 || frame.command === 0x0105) {
      this.#emit("flip", { upright: frame.command === 0x0104 });
    }
  }

  async #request(command, data = []) {
    if (!allowed(command)) throw new Error("This command touches the firmware: never sent.");
    this.#message = (this.#message % 0xffff) + 1; // 0 is for spontaneous events
    const message = this.#message;
    let timer;
    const reply = new Promise((resolve, reject) => {
      this.#pending.set(message, resolve);
      timer = setTimeout(
        () => reject(new Error("The mir:ror did not answer. It may be frozen: replug it.")),
        this.#timeout,
      );
    });
    reply.catch(() => {}); // sendReport may fail first
    try {
      await this.#device.sendReport(0, encode(command, message, data));
      const frame = await reply;
      if (frame.command >> 8 === 0xff && frame.command !== OK) {
        const code = frame.command.toString(16);
        throw new Error(`The mir:ror refused: ${REFUSALS[frame.command] ?? `status ${code}`}.`);
      }
      return frame;
    } finally {
      clearTimeout(timer);
      this.#pending.delete(message);
    }
  }

  /** One thing at a time, and not during its own reactions: it seems to freeze then. */
  #inTurn(task) {
    const turn = this.#queue.then(async () => {
      let left;
      while ((left = this.#lastEvent + this.#calm - performance.now()) > 0) {
        this.#emit("busy", { reason: "Waiting for its own reaction to end…" });
        await sleep(left);
      }
      return task();
    });
    this.#queue = turn.catch(() => {});
    return turn;
  }

  info() {
    return this.#inTurn(async () => {
      const version = ({ data }) =>
        [0, ...[0, 2, 4].map((i) => (data[i] << 8) | data[i + 1])].join(".");
      const serial = hex((await this.#request(0x0101)).data);
      return {
        serial: [...serial].reverse().join("").toUpperCase(),
        application: version(await this.#request(0x0404)),
        bootloader: version(await this.#request(0x0406)),
        upright: (await this.#request(0x0103)).command === 0x0104,
      };
    });
  }

  /** Plays a choreography, then gives the mir:ror its own reactions back. */
  play(choreography, onStart = () => {}) {
    return this.#inTurn(async () => {
      try {
        const bytes = choreography.bytes;
        const head = [...word(HOST_SLOT), 0, 0, ...word(bytes.length)];
        const first = MAX_DATA - head.length;
        await this.#request(0x0301, [...head, ...bytes.slice(0, first)]);
        for (let i = first; i < bytes.length; i += MAX_DATA) {
          await this.#request(0x0302, bytes.slice(i, i + MAX_DATA));
        }
        const stopped = new Promise((resolve) => (this.#stop = resolve));
        await this.#request(0x0304, [...word(HOST_SLOT), 0, 0, 0, 0]);
        onStart();
        const timer = setTimeout(this.#stop, choreography.duration * 1000 + 500);
        await stopped;
        clearTimeout(timer);
      } catch (error) {
        await this.#request(0x0303).catch(() => {});
        throw error;
      } finally {
        this.#stop = null;
      }
      await this.#request(0x0303);
    });
  }

  /** Ends the current choreography early. */
  stop() {
    this.#stop?.();
  }

  normal() {
    this.stop();
    return this.#inTurn(() => this.#request(0x0303));
  }

  /** Last resort when the page closes while playing: no time to wait for a reply. */
  abandon() {
    if (this.#stop) this.#device.sendReport(0, encode(0x0303, 0xffff)).catch(() => {});
  }
}

/** Behaves like a HIDDevice, to try the page without a mir:ror. */
export class PretendDevice extends EventTarget {
  opened = false;
  sent = [];

  async open() {
    this.opened = true;
  }

  async close() {
    this.opened = false;
  }

  async sendReport(_id, bytes) {
    const { command, message, data } = decode(bytes);
    this.sent.push({ command, data });
    const replies = {
      0x0101: [0x0102, [0xff, 0xff, 0x12, 0x34]],
      0x0103: [0x0104, []],
      0x0404: [0x0405, [0, 15, 0, 79, 3, 50]],
      0x0406: [0x0407, [0, 10, 0, 75, 2, 238]],
    };
    const [reply, body] = replies[command] ?? [OK, []];
    setTimeout(() => this.#report(encode(reply, message, body)), 5);
  }

  #report(frame) {
    const event = new Event("inputreport");
    event.data = new DataView(frame.buffer);
    this.dispatchEvent(event);
  }

  tag(id, placed) {
    const bytes = id.match(/../g).map((pair) => parseInt(pair, 16));
    this.#report(encode(placed ? 0x0201 : 0x0202, 0, bytes));
  }

  flip(upright) {
    this.#report(encode(upright ? 0x0104 : 0x0105, 0));
  }
}
