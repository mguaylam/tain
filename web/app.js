import { Choreography, FILTER, Mirror, PretendDevice } from "./mirror.js";

const $ = (id) => document.getElementById(id);
const DARK = [0, 0, 0];
const COLOURS = {
  red: [255, 0, 0], orange: [255, 80, 0], yellow: [255, 190, 0], green: [0, 255, 0],
  cyan: [0, 255, 255], blue: [0, 0, 255], mauve: [128, 0, 255], pink: [255, 0, 128],
  white: [255, 255, 255], off: DARK,
};
const PLACES = { 1: "next to the cable", 2: "on the right", 3: "on the left" };

const painted = { 1: [255, 0, 128], 2: [128, 0, 255], 3: [0, 255, 255] };
let colour = COLOURS.red;
let mirror = null;
let device = null;
let playing = false;
let restTimer = 0;

/* ---------- the ring on screen ---------- */

function arc(centre) {
  const at = (degrees) => {
    const a = (degrees * Math.PI) / 180;
    return `${(200 + 134 * Math.cos(a)).toFixed(1)} ${(222 + 134 * Math.sin(a)).toFixed(1)}`;
  };
  return `M${at(centre - 47)}A134 134 0 0 1 ${at(centre + 47)}`;
}

const arcs = {};
for (const [led, angle] of [[1, 270], [2, 30], [3, 150]]) {
  const make = (parent) => {
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", arc(angle));
    $(parent).append(path);
    return path;
  };
  const light = make("arcs");
  arcs[led] = { glow: make("glow"), light };
  light.setAttribute("tabindex", "0");
  light.setAttribute("role", "button");
  light.setAttribute("aria-label", `Paint the third ${PLACES[led]}`);
  onPress(light, () => paint([led]));
}
onPress($("centre"), () => paint([1, 2, 3]));

function onPress(element, action) {
  element.addEventListener("click", action);
  element.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    action();
  });
}

function show(led, rgb) {
  const dark = rgb.every((c) => c === 0);
  arcs[led].light.setAttribute("stroke", dark ? "#1c1429" : `rgb(${rgb})`);
  arcs[led].glow.setAttribute("stroke", dark ? "none" : `rgb(${rgb})`);
}

function showPainted() {
  for (const led of [1, 2, 3]) show(led, painted[led]);
}

function paint(leds) {
  for (const led of leds) painted[led] = colour;
  if (!playing) showPainted();
}

/** Draws on screen what the mir:ror is playing. */
function perform(choreography) {
  return choreography.cues.map(({ at, led, rgb }) =>
    setTimeout(() => (led === 0 ? [1, 2, 3] : [led]).forEach((one) => show(one, rgb)), at * 1000),
  );
}

/* ---------- colours ---------- */

function choose(rgb, element) {
  colour = rgb;
  for (const one of $("swatches").children) one.setAttribute("aria-checked", one === element);
}

for (const [name, rgb] of Object.entries(COLOURS)) {
  const button = document.createElement("button");
  button.id = `colour-${name}`;
  button.style.background = name === "off" ? "#1c1429" : `rgb(${rgb})`;
  button.title = name;
  button.setAttribute("aria-label", name);
  button.setAttribute("role", "radio");
  button.addEventListener("click", () => choose(rgb, button));
  $("swatches").append(button);
}
const custom = document.createElement("input");
Object.assign(custom, { type: "color", id: "colour-custom", value: "#ff8800", title: "another colour" });
custom.setAttribute("aria-label", "another colour");
custom.addEventListener("input", () =>
  choose([1, 3, 5].map((i) => parseInt(custom.value.slice(i, i + 2), 16)), custom),
);
$("swatches").append(custom);
choose(COLOURS.red, $("colour-red"));

/* ---------- shows: kept short, the mir:ror has little memory ---------- */

const lit = (rgb) => rgb.some((c) => c > 0);

const SHOWS = {
  Chase(c) {
    for (let i = 0; i < 9; i++) {
      c.color(DARK, ((i + 2) % 3) + 1).color(painted[(i % 3) + 1], (i % 3) + 1).wait(0.3);
    }
  },
  Heartbeat(c) {
    const rgb = lit(colour) ? colour : COLOURS.red;
    for (let i = 0; i < 4; i++) {
      c.color(rgb).wait(0.2).off().wait(0.1).color(rgb).wait(0.2).off().wait(0.7);
    }
  },
  Rainbow(c) {
    for (const name of ["red", "orange", "yellow", "green", "cyan", "blue", "mauve", "pink"]) {
      c.color(COLOURS[name]).wait(0.5);
    }
  },
  "Fill up"(c) {
    c.off();
    for (const led of [1, 2, 3]) c.wait(0.6).color(painted[led], led);
    c.wait(2);
  },
};

for (const [name, compose] of Object.entries(SHOWS)) {
  const button = document.createElement("button");
  button.textContent = name;
  button.className = "needs-mirror";
  button.addEventListener("click", () => {
    const choreography = new Choreography();
    compose(choreography);
    send(choreography.off());
  });
  $("shows").append(button);
}

$("seconds").addEventListener("input", () => ($("shown").textContent = `${$("seconds").value} s`));
$("play").addEventListener("click", () => {
  const choreography = new Choreography();
  for (const led of [1, 2, 3]) choreography.color(painted[led], led);
  send(choreography.wait(Number($("seconds").value)).off());
});
$("stop").addEventListener("click", () => mirror?.stop());

async function send(choreography) {
  if (!mirror || playing) return;
  const current = mirror;
  let timers = [];
  playing = true;
  refresh();
  say("Sending…");
  try {
    await current.play(choreography, () => {
      $("stop").hidden = false;
      say("Playing");
      timers = perform(choreography);
    });
    if (mirror === current) say(connectedText());
  } catch (error) {
    if (mirror === current) say(error.message, true);
  } finally {
    timers.forEach(clearTimeout);
    playing = false;
    showPainted();
    refresh();
  }
}

/* ---------- connection ---------- */

let info = null;
const pretend = () => device instanceof PretendDevice;
const connectedText = () =>
  pretend() ? "Pretend mir:ror, nothing is plugged in"
  : info ? `Connected: ${info.serial}, version ${info.application}`
  : "Connected";

function say(text, bad = false) {
  $("status").textContent = text;
  $("status").classList.toggle("bad", bad);
}

function refresh() {
  const connected = mirror !== null;
  $("connect").hidden = connected;
  $("disconnect").hidden = !connected;
  $("disconnect").disabled = playing;
  $("demo").hidden = connected;
  $("pretend").hidden = !connected || !pretend();
  $("stop").hidden = $("stop").hidden || !playing;
  for (const button of [$("play"), ...document.querySelectorAll(".needs-mirror")]) {
    button.disabled = !connected || playing;
  }
}

async function connect(chosen) {
  const next = new Mirror(chosen);
  next.addEventListener("tag", ({ detail }) => onTag(detail));
  next.addEventListener("flip", ({ detail }) => onFlip(detail.upright));
  next.addEventListener("busy", ({ detail }) => say(detail.reason));
  say("Connecting…");
  try {
    await next.open();
  } catch (error) {
    say(`Could not open it: ${error.message} On Linux, check the udev rule.`, true);
    return;
  }
  mirror = next;
  device = chosen;
  info = null;
  refresh();
  try {
    info = await next.info();
    if (mirror !== next) return;
    onFlip(info.upright);
    if (!playing) say(connectedText());
  } catch (error) {
    if (mirror === next) say(error.message, true);
  }
}

async function forget(message) {
  const old = mirror;
  mirror = device = info = null;
  for (const tag of tags.values()) tag.here = false;
  drawTags();
  onFlip(true);
  say(message);
  refresh();
  await old?.close().catch(() => {});
}

const sameKind = (d) => d.vendorId === FILTER.vendorId && d.productId === FILTER.productId;

$("connect").addEventListener("click", async () => {
  wakeAudio();
  try {
    const [chosen] = await navigator.hid.requestDevice({ filters: [FILTER] });
    if (chosen) await connect(chosen);
  } catch (error) {
    say(error.message, true);
  }
});
$("disconnect").addEventListener("click", () => forget("Disconnected"));
$("demo").addEventListener("click", () => {
  wakeAudio();
  connect(new PretendDevice());
  scrollTo({ top: 0 });
});

if (navigator.hid) {
  navigator.hid.addEventListener("disconnect", ({ device: gone }) => {
    if (gone === device) forget("The mir:ror was unplugged");
  });
  navigator.hid.addEventListener("connect", ({ device: back }) => {
    if (!mirror && sameKind(back)) connect(back);
  });
  navigator.hid.getDevices().then((known) => {
    const ours = known.find(sameKind);
    if (ours && !mirror) connect(ours);
  });
} else {
  $("support").hidden = false;
  $("connect").disabled = true;
}
addEventListener("pagehide", () => mirror?.abandon());

/* ---------- tags ---------- */

const STORE = "tain-tags";
const tags = new Map();
try {
  for (const [id, name] of Object.entries(JSON.parse(localStorage.getItem(STORE)) ?? {})) {
    tags.set(id, { name: String(name), here: false, seen: null });
  }
} catch {
  // Storage unavailable or damaged: start with no tags.
}

function save() {
  try {
    localStorage.setItem(STORE, JSON.stringify(Object.fromEntries([...tags].map(([id, t]) => [id, t.name]))));
  } catch {
    // Names then last until the page closes.
  }
}

/** A steady number for each tag, to derive its colour and tune. */
function seed(id) {
  let h = 2166136261;
  for (const c of id) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  h = Math.imul(h ^ (h >>> 15), 2246822507);
  return (h ^ (h >>> 13)) >>> 0;
}
const tagColour = (id) => `hsl(${seed(id) % 360} 85% 70%)`;

function onTag({ id, placed }) {
  const tag = tags.get(id) ?? { name: "", here: false, seen: null };
  tags.delete(id);
  Object.assign(tag, { here: placed, seen: new Date() });
  tags.set(id, tag); // most recent last
  save();
  drawTags();
  tell(placed ? tag.name || "New tag" : "Bye!", placed ? (tag.name ? "is here" : id) : tag.name || id);
  if (placed) playTune(id);
}

function onFlip(upright) {
  $("mirror").classList.toggle("flipped", !upright);
  if (upright) tell("", "");
  else tell("Upside down", "flip it back to wake it", true);
}

function tell(big, small, stay = false) {
  clearTimeout(restTimer);
  $("big").textContent = big.length > 12 ? `${big.slice(0, 11)}…` : big;
  $("small").textContent = small;
  if (!stay) restTimer = setTimeout(() => tell("", "", true), 4000);
}

function drawTags() {
  const focused = document.activeElement?.id;
  $("empty").hidden = tags.size > 0;
  $("tags").replaceChildren(
    ...[...tags].reverse().map(([id, tag]) => {
      const item = document.createElement("li");
      item.className = tag.here ? "here" : "";
      const dot = document.createElement("span");
      dot.className = "dot";
      dot.style.color = tagColour(id);
      const name = Object.assign(document.createElement("input"), {
        id: `name-${id}`, value: tag.name, placeholder: "Give it a name", maxLength: 40,
      });
      name.setAttribute("aria-label", `Name of tag ${id}`);
      name.addEventListener("input", () => {
        tag.name = name.value;
        save();
      });
      const listen = document.createElement("button");
      listen.textContent = "Tune";
      listen.setAttribute("aria-label", `Play the tune of ${tag.name || id}`);
      listen.addEventListener("click", () => playTune(id, true));
      const when = tag.seen?.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      const details = document.createElement("small");
      details.textContent = [id, tag.here ? "on the mir:ror" : when && `last seen at ${when}`].filter(Boolean).join(", ");
      item.append(dot, name, listen, details);
      return item;
    }),
  );
  if (focused?.startsWith("name-")) $(focused)?.focus();
}

/* ---------- tunes, on the computer's speakers as mirware did ---------- */

let audio = null;
function wakeAudio() {
  audio ??= new AudioContext();
  audio.resume();
}

function playTune(id, asked = false) {
  if (!asked && !$("tunes").checked) return;
  wakeAudio();
  const scale = [0, 2, 4, 7, 9, 12, 14, 16]; // major pentatonic: always pleasant
  let n = seed(id);
  for (let i = 0; i < 5; i++, n = Math.floor(n / 8)) {
    const start = audio.currentTime + 0.05 + i * 0.13;
    const note = new OscillatorNode(audio, { type: "triangle", frequency: 440 * 2 ** (scale[n % 8] / 12) });
    const volume = new GainNode(audio, { gain: 0 });
    volume.gain.setValueAtTime(0, start);
    volume.gain.linearRampToValueAtTime(0.2, start + 0.01);
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.35);
    note.connect(volume).connect(audio.destination);
    note.start(start);
    note.stop(start + 0.4);
  }
}

/* ---------- pretend mir:ror ---------- */

const FAKE = ["d0021a0500000001", "d0021a0500000002", "04000003"];
let fakeTurn = 0;
$("fake-tag").addEventListener("click", () => {
  const id = FAKE[Math.floor(fakeTurn / 2) % FAKE.length];
  device.tag(id, fakeTurn % 2 === 0);
  fakeTurn++;
  $("fake-tag").textContent = fakeTurn % 2 ? "Remove the tag" : "Place a tag";
});
let fakeUpright = true;
$("fake-flip").addEventListener("click", () => {
  fakeUpright = !fakeUpright;
  device.flip(fakeUpright);
  $("fake-flip").textContent = fakeUpright ? "Flip it over" : "Flip it back";
});

showPainted();
drawTags();
refresh();
