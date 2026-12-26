function note(fill, x, y, s) {
  return `<g transform="translate(${x} ${y}) scale(${s})" fill="${fill}"><ellipse cx="8" cy="26" rx="8" ry="5.5"/><rect x="14.2" y="2" width="3.4" height="24" rx="1"/><path d="M17.6 2c9 2.6 15 7 15 7v4.4c-7.2-2.6-15-5.4-15-5.4V2z"/></g>`;
}

function scene(field, disk, body) {
  return `<svg viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="320" height="200" fill="${field}"/><circle cx="118" cy="104" r="74" fill="${disk}"/>${body}${note("#e23b3b", 214, 18, 1)}${note("#2f6adf", 250, 78, 0.82)}${note("#3c9a4a", 206, 118, 0.7)}</svg>`;
}

const PALETTES = {
  sun: { field: "#f0c445", disk: "#ffe7a8" },
  sea: { field: "#3a45b0", disk: "#5d68d6" },
  fox: { field: "#ee5c32", disk: "#ff8664" },
};

const EMOJI_FONT = "'Segoe UI Emoji','Apple Color Emoji','Noto Color Emoji',sans-serif";

function emojiArt(tone, emoji) {
  const palette = PALETTES[tone];
  return scene(
    palette.field,
    palette.disk,
    `<text x="118" y="106" font-size="80" text-anchor="middle" dominant-baseline="central" font-family="${EMOJI_FONT}">${emoji}</text>`
  );
}

// Пружина, калимба, музыка ветра и арфа рисуются вручную: эмодзи на инструмент не похожи.
const SPRING_ART = scene(
  PALETTES.sun.field,
  PALETTES.sun.disk,
  `<rect x="94" y="44" width="48" height="12" rx="6" fill="#2b2b2b"/><path d="M118 56L96 66L140 78L96 90L140 102L96 114L140 126L118 140" fill="none" stroke="#ee5c32" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/><rect x="88" y="140" width="60" height="14" rx="6" fill="#2b2b2b"/>`
);

const KALIMBA_ART = scene(
  PALETTES.sun.field,
  PALETTES.sun.disk,
  `<rect x="58" y="46" width="120" height="112" rx="18" fill="#ee5c32"/><rect x="68" y="56" width="100" height="92" rx="12" fill="#ff9a72"/><circle cx="118" cy="128" r="13" fill="#2b2b2b"/><rect x="74" y="86" width="88" height="9" rx="3" fill="#2b2b2b"/><g fill="#fff6e4"><rect x="80" y="54" width="8" height="58" rx="3"/><rect x="92" y="48" width="8" height="66" rx="3"/><rect x="104" y="44" width="8" height="72" rx="3"/><rect x="116" y="42" width="8" height="76" rx="3"/><rect x="128" y="46" width="8" height="70" rx="3"/><rect x="140" y="52" width="8" height="62" rx="3"/><rect x="152" y="58" width="8" height="54" rx="3"/></g>`
);

const HARP_ART = scene(
  PALETTES.fox.field,
  PALETTES.fox.disk,
  `<rect x="64" y="150" width="108" height="16" rx="6" fill="#2b2b2b"/><path d="M78 150V52" stroke="#fff6e4" stroke-width="16" stroke-linecap="round"/><rect x="66" y="38" width="26" height="14" rx="4" fill="#f0c445"/><path d="M78 46C112 28 168 42 164 88C160 124 142 142 108 150" fill="none" stroke="#fff6e4" stroke-width="13" stroke-linecap="round"/><path d="M90 148L150 148L156 102L92 68Z" fill="#f0c445"/><g stroke="#2b2b2b" stroke-width="1.7" stroke-linecap="round"><path d="M98 62V140"/><path d="M108 58V136"/><path d="M118 56V130"/><path d="M128 58V122"/><path d="M138 64V114"/><path d="M148 74V106"/></g>`
);

const CHIMES_ART = scene(
  PALETTES.sun.field,
  PALETTES.sun.disk,
  `<rect x="114" y="28" width="8" height="18" rx="3" fill="#2b2b2b"/><ellipse cx="118" cy="48" rx="48" ry="11" fill="none" stroke="#ee5c32" stroke-width="8"/><g fill="#fff6e4"><rect x="76" y="54" width="11" height="58" rx="4"/><rect x="92" y="54" width="11" height="74" rx="4"/><rect x="108" y="54" width="11" height="86" rx="4"/><rect x="124" y="54" width="11" height="70" rx="4"/><rect x="140" y="54" width="11" height="54" rx="4"/></g><circle cx="118" cy="108" r="9" fill="#2b2b2b"/><rect x="116" y="114" width="4" height="28" fill="#2b2b2b"/><circle cx="118" cy="152" r="13" fill="#ee5c32"/>`
);

const GROUPS = [
  {
    id: "instruments",
    title: "Музыкальные инструменты",
    hint: "Калимба, барабан, колокольчик и другие инструменты.",
  },
  {
    id: "world",
    title: "Звуки окружающего мира",
    hint: "Дождь, птицы, сирена и то, что можно услышать вокруг.",
  },
  {
    id: "imagined",
    title: "Выдуманные звуки",
    hint: "Лазер, робот и звуки, которых нет в обычной жизни.",
  },
];

// id совпадает с именем файла: firmware/samples_library/<id>.h и frontend/audio/<id>.wav
// play: events — короткая фраза, textures — длинная петля. group — только подпись на сайте.
const SOUND_DEFS = [
  { id: "kalimba", name: "Калимба", art: KALIMBA_ART, group: "instruments", play: "events", tone: "sun" },
  { id: "bell", name: "Колокольчик", emoji: "🔔", group: "instruments", play: "events", tone: "sea" },
  { id: "harp", name: "Арфа", art: HARP_ART, group: "instruments", play: "events", tone: "fox" },
  { id: "kick", name: "Бочка", emoji: "🥁", group: "instruments", play: "events", tone: "sun" },
  { id: "tom", name: "Том-том", emoji: "🪘", group: "instruments", play: "events", tone: "sea" },
  { id: "chimes", name: "Музыка ветра", art: CHIMES_ART, group: "instruments", play: "textures", tone: "sun" },

  { id: "drop", name: "Капля", emoji: "💧", group: "world", play: "events", tone: "sun" },
  { id: "meow", name: "Котёнок", emoji: "🐱", group: "world", play: "events", tone: "fox" },
  { id: "spring", name: "Пружина", art: SPRING_ART, group: "world", play: "events", tone: "sun" },
  { id: "clap", name: "Хлопок", emoji: "👏", group: "world", play: "events", tone: "sun" },
  { id: "bird", name: "Птичка", emoji: "🐦", group: "world", play: "events", tone: "fox" },
  { id: "rain", name: "Дождь", emoji: "🌧️", group: "world", play: "textures", tone: "sea" },
  { id: "crickets", name: "Сверчки", emoji: "🦗", group: "world", play: "textures", tone: "sun" },
  { id: "purr", name: "Мурлыкание", emoji: "🐈", group: "world", play: "textures", tone: "fox" },
  { id: "bubbles", name: "Пузырьки", emoji: "🫧", group: "world", play: "textures", tone: "sea" },
  { id: "fire", name: "Костёр", emoji: "🔥", group: "world", play: "textures", tone: "fox" },
  { id: "siren", name: "Сирена", emoji: "🚨", group: "world", play: "textures", tone: "sea" },

  { id: "laser", name: "Лазер", emoji: "⚡", group: "imagined", play: "events", tone: "sea" },
  { id: "sparkle", name: "Волшебные искорки", emoji: "✨", group: "imagined", play: "events", tone: "fox" },
  { id: "wind", name: "Космический ветер", emoji: "🌬️", group: "imagined", play: "textures", tone: "sun" },
  { id: "robot", name: "Робот", emoji: "🤖", group: "imagined", play: "textures", tone: "fox" },
  { id: "organ", name: "Волшебный орган", emoji: "🎹", group: "imagined", play: "textures", tone: "sea" },
  { id: "choir", name: "Космический хор", emoji: "🎤", group: "imagined", play: "textures", tone: "fox" },
];

const SOUNDS = SOUND_DEFS.map((sound) => ({
  ...sound,
  color: PALETTES[sound.tone].field,
  art: sound.art || emojiArt(sound.tone, sound.emoji),
}));

const SLOT_META = [
  { id: "1", title: "Лево", phrase: "слева" },
  { id: "2", title: "Центр", phrase: "в центре" },
  { id: "3", title: "Право", phrase: "справа" },
];

const STORAGE_PORT = "kids-synth-port";
const STORAGE_BOOT = "kids-synth-bootloader";
const STORAGE_SLOTS = "kids-synth-slots";

const gallery = document.getElementById("gallery");
const slotsEl = document.getElementById("slots");
const hint = document.getElementById("hint");
const statusEl = document.getElementById("status");
const uploadBtn = document.getElementById("upload");
const uploadLabel = document.getElementById("upload-label");
const pauseBtn = document.getElementById("pause-upload");
const teacher = document.getElementById("teacher");
const teacherToggle = document.getElementById("teacher-toggle");
const teacherBody = document.getElementById("teacher-body");
const portSelect = document.getElementById("port-select");
const portRefresh = document.getElementById("port-refresh");
const portNote = document.getElementById("port-note");

const slots = loadSlots();
let picked = null;
let bootloader = loadBootloader();
let busy = false;
let preview = null;
let previewCard = null;

function soundById(id) {
  return SOUNDS.find((sound) => sound.id === id) || null;
}

function loadSlots() {
  const fallback = { "1": "bell", "2": "rain", "3": "laser" };
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_SLOTS) || "");
    if (!saved || typeof saved !== "object") return fallback;
    for (const slot of SLOT_META) {
      if (!soundById(saved[slot.id])) return fallback;
    }
    return { "1": saved["1"], "2": saved["2"], "3": saved["3"] };
  } catch (_error) {
    return fallback;
  }
}

function saveSlots() {
  localStorage.setItem(STORAGE_SLOTS, JSON.stringify(slots));
}

function loadBootloader() {
  const saved = localStorage.getItem(STORAGE_BOOT);
  return saved === "old" || saved === "new" ? saved : "new";
}

function setHint(text) {
  hint.textContent = text;
}

// Короткие звуки играются тремя-четырьмя нотами; рисунок мелодии выбирается случайно.
// Числа — полутона относительно исходной высоты семпла.
const NOTE_STEP = 0.35;
const EVENT_PATTERNS = [
  { id: "up", notes: [0, 4, 7] },
  { id: "down", notes: [7, 4, 0] },
  { id: "peak", notes: [0, 7, 3] },
  { id: "valley", notes: [7, 0, 4] },
  { id: "up-down-up", notes: [0, 7, 2, 9] },
  { id: "down-up-down", notes: [9, 2, 7, 0] },
];

// Текстуры играют непрерывной петлёй, а высота плавно скользит по этим точкам.
const TEXTURE_SECONDS = 2.6;
const TEXTURE_SHAPES = [
  { id: "up", points: [0, 7] },
  { id: "down", points: [0, -7] },
  { id: "up-down", points: [0, 7, 0] },
  { id: "down-up", points: [0, -7, 0] },
  { id: "up-down-up", points: [0, 6, -1, 6] },
  { id: "down-up-down", points: [0, -6, 1, -6] },
];

const lastShape = { events: "", textures: "" };

function pickShape(list, kind) {
  const options = list.filter((item) => item.id !== lastShape[kind]);
  const chosen = options[Math.floor(Math.random() * options.length)];
  lastShape[kind] = chosen.id;
  return chosen;
}

function randomInt(min, max) {
  return min + Math.floor(Math.random() * (max - min + 1));
}

function semitoneRate(semitones) {
  return Math.pow(2, semitones / 12);
}

// Кривая скорости: косинусная интерполяция между точками даёт плавный ход без изломов.
function glideCurve(points, count = 256) {
  const curve = new Float32Array(count);
  const spans = points.length - 1;
  for (let i = 0; i < count; i += 1) {
    const pos = (i / (count - 1)) * spans;
    const seg = Math.min(Math.floor(pos), spans - 1);
    const ease = (1 - Math.cos(Math.PI * (pos - seg))) / 2;
    const semitones = points[seg] + (points[seg + 1] - points[seg]) * ease;
    curve[i] = semitoneRate(semitones);
  }
  return curve;
}

const bufferLoads = new Map();
let audioCtx = null;

function getAudioContext() {
  if (!audioCtx) {
    const Context = window.AudioContext || window.webkitAudioContext;
    audioCtx = new Context();
  }
  if (audioCtx.state === "suspended") audioCtx.resume();
  return audioCtx;
}

function loadBuffer(id) {
  if (!bufferLoads.has(id)) {
    const ctx = getAudioContext();
    const pending = fetch(`audio/${encodeURIComponent(id)}.wav`)
      .then((response) => {
        if (!response.ok) throw new Error("missing");
        return response.arrayBuffer();
      })
      .then((bytes) => ctx.decodeAudioData(bytes.slice(0)))
      .catch((error) => {
        bufferLoads.delete(id);
        throw error;
      });
    bufferLoads.set(id, pending);
  }
  return bufferLoads.get(id);
}

function clearPreviewHighlight() {
  if (!previewCard) return;
  previewCard.classList.remove("is-playing");
  previewCard = null;
}

function stopPreview() {
  if (!preview) return;
  const old = preview;
  preview = null;
  old.cancelled = true;
  const fading = new Set((old.fades || []).map((item) => item.source));
  for (const source of old.sources) {
    if (fading.has(source)) continue;
    try {
      source.onended = null;
      source.stop();
    } catch (_error) {
      /* нота ещё не стартовала или уже закончилась */
    }
    try {
      source.disconnect();
    } catch (_error) {
      /* узел уже отсоединён */
    }
  }
  // Текстура обрывается быстрым затуханием, чтобы не щёлкало.
  for (const { source, gain, ctx } of old.fades || []) {
    try {
      const now = ctx.currentTime;
      gain.gain.cancelScheduledValues(now);
      gain.gain.setValueAtTime(gain.gain.value, now);
      gain.gain.linearRampToValueAtTime(0, now + 0.03);
      source.onended = null;
      source.stop(now + 0.04);
      window.setTimeout(() => {
        try {
          source.disconnect();
          gain.disconnect();
        } catch (_error) {
          /* узел уже отсоединён */
        }
      }, 120);
    } catch (_error) {
      /* текстура уже закончилась */
    }
  }
  clearPreviewHighlight();
}

function playSound(id, card, afterEnd) {
  stopPreview();
  let ctx;
  try {
    ctx = getAudioContext();
  } catch (_error) {
    setHint("Браузер не включил звук. Обнови страницу и нажми карточку ещё раз.");
    return;
  }

  const session = { cancelled: false, sources: [], fades: [] };
  preview = session;
  const target = card || gallery.querySelector(`.sound-card[data-sound="${id}"]`);
  if (target) {
    target.classList.add("is-playing");
    previewCard = target;
  }

  const finish = () => {
    if (preview !== session) return;
    preview = null;
    clearPreviewHighlight();
    if (afterEnd) afterEnd();
  };

  loadBuffer(id).then((buffer) => {
    if (preview !== session) return;
    const startAt = ctx.currentTime + 0.02;
    const sound = soundById(id);

    if (sound && sound.play === "textures") {
      // Один непрерывный проигрыш петли: высота скользит плавно, без новых запусков.
      const shape = pickShape(TEXTURE_SHAPES, "textures");
      const base = randomInt(-2, 2);
      const scale = 0.7 + Math.random() * 0.5;
      const points = shape.points.map((point) => base + point * scale);
      const curve = glideCurve(points);
      const endAt = startAt + TEXTURE_SECONDS;

      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.loop = true;
      source.playbackRate.setValueAtTime(curve[0], startAt);
      source.playbackRate.setValueCurveAtTime(curve, startAt, TEXTURE_SECONDS);

      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0, startAt);
      gain.gain.linearRampToValueAtTime(1, startAt + 0.04);
      gain.gain.setValueAtTime(1, endAt - 0.12);
      gain.gain.linearRampToValueAtTime(0, endAt);

      source.connect(gain);
      gain.connect(ctx.destination);
      source.start(startAt);
      source.stop(endAt + 0.02);
      source.onended = finish;
      session.sources.push(source);
      session.fades.push({ source, gain, ctx });
      return;
    }

    // Короткие звуки: ноты идут вверх, вниз или зигзагом, с небольшим случайным сдвигом.
    const pattern = pickShape(EVENT_PATTERNS, "events");
    const shift = randomInt(-3, 2);
    pattern.notes.forEach((semitones, index) => {
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.playbackRate.value = semitoneRate(semitones + shift);
      source.connect(ctx.destination);
      source.start(startAt + index * NOTE_STEP);
      session.sources.push(source);
    });
    const last = session.sources[session.sources.length - 1];
    last.onended = finish;
  }).catch(() => {
    if (preview !== session) return;
    preview = null;
    clearPreviewHighlight();
    setHint("Звук не загрузился. Запусти START_SYNTH.bat и обнови страницу.");
  });
}

function bounce(element) {
  element.classList.remove("is-bouncing");
  void element.offsetWidth;
  element.classList.add("is-bouncing");
}

function renderGallery() {
  gallery.replaceChildren();
  for (const group of GROUPS) {
    const items = SOUNDS.filter((sound) => sound.group === group.id);

    const section = document.createElement("section");
    section.className = "sound-group";
    section.dataset.group = group.id;
    section.setAttribute("aria-labelledby", `group-${group.id}`);

    const head = document.createElement("div");
    head.className = "group-head";

    const title = document.createElement("h3");
    title.className = "group-title";
    title.id = `group-${group.id}`;
    title.textContent = group.title;

    const count = document.createElement("span");
    count.className = "group-count";
    count.textContent = String(items.length);

    const hintText = document.createElement("p");
    hintText.className = "group-hint";
    hintText.textContent = group.hint;

    head.append(title, count, hintText);

    const grid = document.createElement("div");
    grid.className = "gallery-grid";

    for (const sound of items) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "sound-card";
      button.dataset.sound = sound.id;
      button.draggable = true;
      button.setAttribute("aria-pressed", "false");
      button.setAttribute("aria-label", `Послушать и выбрать: ${sound.name}`);

      const art = document.createElement("span");
      art.className = "art";
      art.innerHTML = sound.art;

      const meta = document.createElement("span");
      meta.className = "meta";

      const name = document.createElement("span");
      name.className = "name";
      name.textContent = sound.name;

      meta.append(name);
      button.append(art, meta);
      grid.appendChild(button);
    }

    section.append(head, grid);
    gallery.appendChild(section);
  }
}

function renderSlots() {
  slotsEl.replaceChildren();
  for (const slot of SLOT_META) {
    const sound = soundById(slots[slot.id]);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "slot";
    button.dataset.slot = slot.id;
    button.setAttribute("aria-label", `${slot.title}: ${sound.name}. Нажми, чтобы положить сюда выбранный звук`);

    const art = document.createElement("span");
    art.className = "art";
    art.innerHTML = sound.art;

    const meta = document.createElement("span");
    meta.className = "meta";

    const tag = document.createElement("span");
    tag.className = "slot-tag";
    tag.textContent = slot.title;

    const name = document.createElement("span");
    name.className = "slot-name";
    name.textContent = sound.name;

    meta.append(tag, name);
    button.append(art, meta);
    slotsEl.appendChild(button);
  }
  syncPicked();
}

function syncPicked() {
  for (const card of gallery.querySelectorAll(".sound-card")) {
    const active = card.dataset.sound === picked;
    card.classList.toggle("is-picked", active);
    card.setAttribute("aria-pressed", active ? "true" : "false");
  }
  for (const slot of slotsEl.querySelectorAll(".slot")) {
    slot.classList.toggle("is-ready", Boolean(picked));
  }
}

function pick(id) {
  if (!soundById(id)) return;
  picked = id;
  syncPicked();
  const sound = soundById(id);
  setHint(`Выбран звук «${sound.name}». Нажми Лево, Центр или Право — или перетащи карточку.`);
}

function assign(slotId, soundId) {
  const sound = soundById(soundId);
  const slot = SLOT_META.find((item) => item.id === slotId);
  if (!sound || !slot) return;
  slots[slotId] = soundId;
  saveSlots();
  renderSlots();
  const element = slotsEl.querySelector(`[data-slot="${slotId}"]`);
  if (element) bounce(element);
  playSound(soundId);
  setHint(`«${sound.name}» теперь ${slot.phrase}.`);
}

function openTeacher(open) {
  const next = open == null ? !teacher.classList.contains("is-open") : open;
  teacher.classList.toggle("is-open", next);
  teacherBody.hidden = !next;
  teacherToggle.setAttribute("aria-expanded", next ? "true" : "false");
}

function showStatus(kind, text, log) {
  statusEl.hidden = false;
  statusEl.className = `status status-${kind}`;
  statusEl.replaceChildren();
  const message = document.createElement("p");
  message.textContent = text;
  statusEl.appendChild(message);
  if (log) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Подробности для преподавателя";
    const pre = document.createElement("pre");
    pre.textContent = log;
    details.append(summary, pre);
    statusEl.appendChild(details);
  }
  statusEl.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function syncBootButtons() {
  for (const button of teacher.querySelectorAll("[data-boot]")) {
    button.setAttribute("aria-pressed", button.dataset.boot === bootloader ? "true" : "false");
  }
}

function fillPorts(ports) {
  const saved = localStorage.getItem(STORAGE_PORT) || "";
  const addresses = ports.map((port) => port.address);
  portSelect.replaceChildren();
  if (!ports.length && !saved) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "Порты не найдены";
    portSelect.appendChild(option);
    portNote.textContent = "Подключи плату и нажми «Обновить».";
    return;
  }
  const items = ports.slice();
  if (saved && !addresses.includes(saved)) {
    items.unshift({ address: saved, label: `${saved} — сохранённый` });
  }
  for (const port of items) {
    const option = document.createElement("option");
    option.value = port.address;
    option.textContent = port.label || port.address;
    portSelect.appendChild(option);
  }
  if (saved && [...portSelect.options].some((option) => option.value === saved)) {
    portSelect.value = saved;
  }
  if (portSelect.value) localStorage.setItem(STORAGE_PORT, portSelect.value);
  portNote.textContent = ports.length ? `Найдено портов: ${ports.length}` : "Сохранённый порт сейчас не виден.";
}

async function refreshPorts() {
  portNote.textContent = "Обновляю список…";
  portRefresh.disabled = true;
  try {
    const response = await fetch("/api/ports");
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.success === false) {
      portNote.textContent = data.error || "Не удалось обновить порты.";
      return;
    }
    fillPorts(Array.isArray(data.ports) ? data.ports : []);
  } catch (_error) {
    portNote.textContent = "Сервер не отвечает. Запусти START_SYNTH.bat.";
  } finally {
    portRefresh.disabled = false;
  }
}

function setBusy(isBusy) {
  busy = isBusy;
  uploadBtn.disabled = isBusy;
  uploadBtn.classList.toggle("is-busy", isBusy);
  uploadBtn.setAttribute("aria-busy", isBusy ? "true" : "false");
  pauseBtn.hidden = !isBusy;
  pauseBtn.disabled = false;
  pauseBtn.textContent = "ПАУЗА ЗАГРУЗКИ";
  if (isBusy) {
    uploadLabel.textContent = "ЗАГРУЖАЮ...";
    if (!uploadBtn.querySelector(".spinner")) {
      const spinner = document.createElement("span");
      spinner.className = "spinner";
      spinner.setAttribute("aria-hidden", "true");
      uploadBtn.insertBefore(spinner, uploadLabel);
    }
  } else {
    const spinner = uploadBtn.querySelector(".spinner");
    if (spinner) spinner.remove();
    uploadLabel.textContent = "ЗАГРУЗИТЬ В МОЙ СИНТЕЗАТОР!";
  }
}

async function pauseUpload() {
  if (!busy || pauseBtn.disabled) return;
  pauseBtn.disabled = true;
  pauseBtn.textContent = "ОСТАНАВЛИВАЮ...";
  showStatus("info", "Останавливаю загрузку...");
  try {
    const response = await fetch("/api/upload/pause", { method: "POST" });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      showStatus("error", data.error || "Не удалось остановить загрузку.");
      pauseBtn.disabled = false;
      pauseBtn.textContent = "ПАУЗА ЗАГРУЗКИ";
    }
  } catch (_error) {
    showStatus("error", "Не удалось остановить загрузку. Проверь, что окно START_SYNTH.bat ещё открыто.");
    pauseBtn.disabled = false;
    pauseBtn.textContent = "ПАУЗА ЗАГРУЗКИ";
  }
}

function celebrate() {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const canvas = document.createElement("canvas");
  canvas.className = "confetti";
  document.body.appendChild(canvas);
  const ctx = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.floor(window.innerWidth * ratio);
  canvas.height = Math.floor(window.innerHeight * ratio);
  const colors = ["#ff5d8f", "#ffd23f", "#4dabf7", "#8ce99a", "#d0bfff", "#ff922b"];
  const emojis = ["🎉", "✨", "⭐", "🎵", "🌈"];
  const pieces = Array.from({ length: 120 }, (_, index) => ({
    x: Math.random() * canvas.width,
    y: -Math.random() * canvas.height * 0.4,
    w: (7 + Math.random() * 8) * ratio,
    h: (12 + Math.random() * 10) * ratio,
    vy: (2.2 + Math.random() * 3.4) * ratio,
    vx: (Math.random() - 0.5) * 2.4 * ratio,
    rot: Math.random() * 6,
    vr: (Math.random() - 0.5) * 0.2,
    color: colors[index % colors.length],
    emoji: index % 5 === 0 ? emojis[index % emojis.length] : "",
  }));
  const started = performance.now();
  function frame(now) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const piece of pieces) {
      piece.x += piece.vx;
      piece.y += piece.vy;
      piece.vy += 0.04 * ratio;
      piece.rot += piece.vr;
      ctx.save();
      ctx.translate(piece.x, piece.y);
      ctx.rotate(piece.rot);
      if (piece.emoji) {
        ctx.font = `${22 * ratio}px sans-serif`;
        ctx.fillText(piece.emoji, 0, 0);
      } else {
        ctx.fillStyle = piece.color;
        ctx.fillRect(-piece.w / 2, -piece.h / 2, piece.w, piece.h);
      }
      ctx.restore();
    }
    if (now - started < 3200) requestAnimationFrame(frame);
    else canvas.remove();
  }
  requestAnimationFrame(frame);
}

async function uploadFirmware() {
  if (busy) return;
  const port = portSelect.value;
  if (!port) {
    openTeacher(true);
    showStatus("error", "Сначала выбери COM-порт в панели «Для преподавателя».");
    return;
  }
  setBusy(true);
  showStatus("info", "Собираю прошивку и отправляю её в синтезатор. Это может занять минутку.");
  try {
    const response = await fetch("/api/upload", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        slot1: slots["1"],
        slot2: slots["2"],
        slot3: slots["3"],
        port,
        bootloader,
      }),
    });
    const raw = await response.text();
    let data = {};
    try {
      data = raw ? JSON.parse(raw) : {};
    } catch (_error) {
      data = { error: "Сервер ответил не так, как мы ждали." };
    }
    if (data.paused) {
      showStatus("info", "Загрузка остановлена. Выбери COM-порт в панели «Для преподавателя» и запусти снова.");
      return;
    }
    if (response.status === 429 || data.error === "Идет прошивка, подождите") {
      showStatus("error", "Идет прошивка, подождите");
      return;
    }
    if (!response.ok || data.success !== true) {
      showStatus("error", data.error || "Не получилось загрузить звуки в синтезатор.", data.log || "");
      return;
    }
    showStatus("ok", "Ура! Синтезатор обновлён. Можно светить на датчики и крутить ручку.");
    celebrate();
  } catch (_error) {
    showStatus("error", "Не удалось связаться с конфигуратором. Проверь, что окно START_SYNTH.bat ещё открыто.");
  } finally {
    setBusy(false);
  }
}

gallery.addEventListener("click", (event) => {
  const card = event.target.closest(".sound-card");
  if (!card || card.dataset.dragging === "1") return;
  playSound(card.dataset.sound, card);
  pick(card.dataset.sound);
});

gallery.addEventListener("dragstart", (event) => {
  const card = event.target.closest(".sound-card");
  if (!card) return;
  card.dataset.dragging = "1";
  event.dataTransfer.setData("text/plain", card.dataset.sound);
  event.dataTransfer.effectAllowed = "copy";
  playSound(card.dataset.sound, card);
  pick(card.dataset.sound);
});

gallery.addEventListener("dragend", (event) => {
  const card = event.target.closest(".sound-card");
  if (!card) return;
  window.setTimeout(() => {
    delete card.dataset.dragging;
  }, 80);
});

slotsEl.addEventListener("click", (event) => {
  const slot = event.target.closest(".slot");
  if (!slot) return;
  if (!picked) {
    setHint("Сначала выбери звук в галерее.");
    bounce(slot);
    return;
  }
  assign(slot.dataset.slot, picked);
});

slotsEl.addEventListener("dragover", (event) => {
  if (!event.target.closest(".slot")) return;
  event.preventDefault();
  event.target.closest(".slot").classList.add("is-over");
});

slotsEl.addEventListener("dragleave", (event) => {
  const slot = event.target.closest(".slot");
  if (!slot) return;
  const next = event.relatedTarget;
  if (next && slot.contains(next)) return;
  slot.classList.remove("is-over");
});

slotsEl.addEventListener("drop", (event) => {
  const slot = event.target.closest(".slot");
  if (!slot) return;
  event.preventDefault();
  slot.classList.remove("is-over");
  const id = event.dataTransfer.getData("text/plain");
  if (!id) return;
  assign(slot.dataset.slot, id);
});

teacherToggle.addEventListener("click", () => openTeacher());

portSelect.addEventListener("change", () => {
  if (portSelect.value) localStorage.setItem(STORAGE_PORT, portSelect.value);
});

portRefresh.addEventListener("click", () => {
  refreshPorts();
});

teacher.addEventListener("click", (event) => {
  const button = event.target.closest("[data-boot]");
  if (!button) return;
  bootloader = button.dataset.boot;
  localStorage.setItem(STORAGE_BOOT, bootloader);
  syncBootButtons();
});

uploadBtn.addEventListener("click", () => {
  uploadFirmware();
});

pauseBtn.addEventListener("click", () => {
  pauseUpload();
});

renderGallery();
renderSlots();
syncBootButtons();
refreshPorts();
