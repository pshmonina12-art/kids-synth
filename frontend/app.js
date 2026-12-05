function note(fill, x, y, s) {
  return `<g transform="translate(${x} ${y}) scale(${s})" fill="${fill}"><ellipse cx="8" cy="26" rx="8" ry="5.5"/><rect x="14.2" y="2" width="3.4" height="24" rx="1"/><path d="M17.6 2c9 2.6 15 7 15 7v4.4c-7.2-2.6-15-5.4-15-5.4V2z"/></g>`;
}

function scene(field, disk, body) {
  return `<svg viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="320" height="200" fill="${field}"/><circle cx="118" cy="104" r="74" fill="${disk}"/>${body}${note("#e23b3b", 214, 18, 1)}${note("#2f6adf", 250, 78, 0.82)}${note("#3c9a4a", 206, 118, 0.7)}</svg>`;
}

const SOUNDS = [
  {
    id: "bell",
    name: "Колокольчик",
    color: "#f0c445",
    art: scene("#f0c445", "#ffe7a8", `<path fill="#ee5c32" d="M118 46c-34 8-50 42-50 66h100c0-24-16-58-50-66z"/><rect x="64" y="110" width="108" height="14" rx="6" fill="#ee5c32"/><circle cx="118" cy="136" r="11" fill="#2b2b2b"/><rect x="112" y="26" width="12" height="22" rx="4" fill="#ee5c32"/>`),
  },
  {
    id: "rain",
    name: "Дождь",
    color: "#3a45b0",
    art: scene("#3a45b0", "#5d68d6", `<g fill="#fffaf0"><ellipse cx="92" cy="112" rx="40" ry="24"/><ellipse cx="128" cy="100" rx="34" ry="26"/><ellipse cx="64" cy="106" rx="26" ry="18"/></g><g fill="#8fd4ff"><rect x="74" y="132" width="8" height="24" rx="4"/><rect x="102" y="136" width="8" height="28" rx="4"/><rect x="130" y="132" width="8" height="22" rx="4"/></g>`),
  },
  {
    id: "laser",
    name: "Лазер",
    color: "#ee5c32",
    art: scene("#ee5c32", "#ff8664", `<polygon points="28,156 196,78 196,122" fill="#ffe08a"/><circle cx="196" cy="100" r="24" fill="#fff6e4"/><circle cx="196" cy="100" r="10" fill="#2b2b2b"/>`),
  },
  {
    id: "robot",
    name: "Робот",
    color: "#3a45b0",
    art: scene("#3a45b0", "#5d68d6", `<rect x="78" y="62" width="84" height="72" rx="16" fill="#fff6e4"/><rect x="112" y="38" width="10" height="26" fill="#fff6e4"/><circle cx="117" cy="32" r="9" fill="#ee5c32"/><circle cx="104" cy="90" r="8" fill="#2b2b2b"/><circle cx="136" cy="90" r="8" fill="#2b2b2b"/><rect x="100" y="112" width="40" height="8" rx="4" fill="#ee5c32"/>`),
  },
  {
    id: "organ",
    name: "Орган",
    color: "#f0c445",
    art: scene("#f0c445", "#ffe7a8", `<rect x="40" y="78" width="168" height="74" rx="8" fill="#fffaf0"/><g fill="#2b2b2b"><rect x="66" y="78" width="14" height="42"/><rect x="96" y="78" width="14" height="42"/><rect x="126" y="78" width="14" height="42"/><rect x="156" y="78" width="14" height="42"/></g>`),
  },
  {
    id: "bass",
    name: "Бас",
    color: "#ee5c32",
    art: scene("#ee5c32", "#ff8664", `<rect x="156" y="24" width="14" height="96" rx="4" fill="#fff6e4"/><ellipse cx="112" cy="124" rx="52" ry="38" fill="#2b2b2b"/><ellipse cx="112" cy="124" rx="18" ry="14" fill="#f0c445"/>`),
  },
  {
    id: "ufo",
    name: "НЛО",
    color: "#f0c445",
    art: scene("#f0c445", "#ffe7a8", `<ellipse cx="118" cy="118" rx="74" ry="22" fill="#3a45b0"/><path d="M78 108c8-28 72-28 80 0z" fill="#dff4ff"/><circle cx="118" cy="100" r="8" fill="#ee5c32"/><circle cx="86" cy="118" r="5" fill="#f0c445"/><circle cx="118" cy="124" r="5" fill="#3c9a4a"/><circle cx="150" cy="118" r="5" fill="#e23b3b"/>`),
  },
  {
    id: "water",
    name: "Вода",
    color: "#3a45b0",
    art: scene("#3a45b0", "#5d68d6", `<path d="M16 118c28-26 48-26 76 0s48 26 76 0 48-26 76 0 36 26 60 8" fill="none" stroke="#b7e4ff" stroke-width="12" stroke-linecap="round"/><path d="M16 148c28-20 48-20 76 0s48 20 76 0 48-20 76 0" fill="none" stroke="#fff6e4" stroke-width="10" stroke-linecap="round"/><ellipse cx="118" cy="78" rx="16" ry="22" fill="#8fd4ff"/>`),
  },
  {
    id: "arcade",
    name: "Аркада",
    color: "#ee5c32",
    art: scene("#ee5c32", "#ff8664", `<rect x="62" y="128" width="112" height="30" rx="8" fill="#2b2b2b"/><rect x="110" y="64" width="14" height="70" rx="6" fill="#fff6e4"/><circle cx="117" cy="54" r="24" fill="#f0c445"/>`),
  },
];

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

const PHRASE_RATES = [1, 1.2599, 1.4983];
const NOTE_STEP = 0.35;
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
  for (const source of old.sources) {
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

  const session = { cancelled: false, sources: [] };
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
    PHRASE_RATES.forEach((rate, index) => {
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.playbackRate.value = rate;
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
  for (const sound of SOUNDS) {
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

    const by = document.createElement("span");
    by.className = "by";
    by.textContent = "семпл";

    meta.append(name, by);
    button.append(art, meta);
    gallery.appendChild(button);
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
    const cheer = [slots["1"], slots["2"], slots["3"]];
    const playCheer = (index) => {
      if (index >= cheer.length) return;
      playSound(cheer[index], null, () => playCheer(index + 1));
    };
    playCheer(0);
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
