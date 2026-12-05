#!/usr/bin/env python3
"""Generate loopable kids synth samples as Mozzi headers and WAV previews."""

from __future__ import annotations

import math
import os
import random
import struct
import wave

SAMPLE_RATE = 16384
NUM_CELLS = 6554
DURATION = NUM_CELLS / SAMPLE_RATE  # 0.4 s
FADE_SAMPLES = 50
PEAK = 120
INT16_SCALE = 256  # 120 -> 30720

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MOZZI_DIR = os.path.join(SCRIPT_DIR, "samples_library")
WAV_DIR = os.path.join(SCRIPT_DIR, "frontend", "audio")

SOUND_NAMES = (
    "bell",
    "rain",
    "laser",
    "robot",
    "organ",
    "bass",
    "ufo",
    "water",
    "arcade",
)


def clamp(value, lo, hi):
    return lo if value < lo else hi if value > hi else value


def fade_edges(samples, fade=FADE_SAMPLES):
    n = len(samples)
    fade = min(fade, n // 2)
    for i in range(fade):
        g = i / fade
        samples[i] *= g
        samples[n - 1 - i] *= g
    if n:
        samples[0] = 0.0
        samples[-1] = 0.0
    return samples


def normalize_to_int8(samples, peak=PEAK):
    mag = 0.0
    for x in samples:
        ax = -x if x < 0 else x
        if ax > mag:
            mag = ax
    if mag < 1e-12:
        return [0] * len(samples)
    scale = peak / mag
    out = []
    for x in samples:
        v = int(round(x * scale))
        out.append(int(clamp(v, -peak, peak)))
    if out:
        out[0] = 0
        out[-1] = 0
    return out


def write_wav(path, int8_samples):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = b"".join(
            struct.pack("<h", int(s) * INT16_SCALE) for s in int8_samples
        )
        wf.writeframes(frames)


def write_mozzi_header(path, name, int8_samples):
    uname = name.upper()
    lines = [
        f"#ifndef {uname}_H_",
        f"#define {uname}_H_",
        "",
        "#include <avr/pgmspace.h>",
        "",
        f"#define {uname}_NUM_CELLS {NUM_CELLS}",
        f"#define {uname}_SAMPLERATE {SAMPLE_RATE}",
        "",
        f'const int8_t __attribute__((section(".progmem.data"))) {uname}_DATA[] = {{',
    ]
    per_line = 16
    for i in range(0, len(int8_samples), per_line):
        chunk = int8_samples[i : i + per_line]
        joined = ", ".join(str(v) for v in chunk)
        comma = "," if i + per_line < len(int8_samples) else ""
        lines.append(f"  {joined}{comma}")
    lines.extend(
        [
            "};",
            "",
            "#endif",
            "",
        ]
    )
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines))


def frac(x):
    return x - math.floor(x)


def gen_bell(rng):
    """FM bell: carrier ~880 Hz, modulator ~1760 Hz, decaying index."""
    samples = []
    carrier = 880.0
    ratio = 2.0
    phase_c = 0.0
    phase_m = 0.0
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        t = n * dt
        env = math.exp(-t * 7.5)
        index = 4.0 * math.exp(-t * 10.0)
        fm = math.sin(2.0 * math.pi * phase_m)
        osc = math.sin(2.0 * math.pi * phase_c + index * fm)
        samples.append(osc * env)
        inst_c = carrier * (1.0 + 0.002 * math.sin(2.0 * math.pi * 2.5 * t))
        phase_c += inst_c * dt
        phase_m += carrier * ratio * dt
    return samples


def gen_rain(rng):
    """Filtered noise plus soft droplet pings."""
    samples = [0.0] * NUM_CELLS
    lp = 0.0
    alpha_lp = 0.22
    droplets = []
    t = 0.0
    while t < DURATION:
        t += rng.uniform(0.018, 0.055)
        if t < DURATION:
            droplets.append(t)
    for n in range(NUM_CELLS):
        white = rng.uniform(-1.0, 1.0)
        lp += alpha_lp * (white - lp)
        samples[n] = lp * 0.55
        time = n / SAMPLE_RATE
        for start in droplets:
            dt = time - start
            if 0.0 <= dt < 0.035:
                env = math.sin(math.pi * dt / 0.035)
                freq = 1800.0 + 900.0 * dt / 0.035
                samples[n] += 0.55 * env * math.sin(2.0 * math.pi * freq * dt)
    return samples


def gen_laser(rng):
    """Fast downward frequency sweep."""
    samples = []
    f0, f1 = 3200.0, 180.0
    phase = 0.0
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        u = n / (NUM_CELLS - 1)
        freq = f0 * (f1 / f0) ** u
        index = 0.35 * (1.0 - u)
        osc = math.sin(2.0 * math.pi * phase + index * math.sin(2.0 * math.pi * phase * 2.0))
        env = (1.0 - 0.15 * u) * (0.15 + 0.85 * (1.0 - u) ** 0.4)
        samples.append(osc * env)
        phase += freq * dt
    return samples


def gen_robot(rng):
    """Vibrato saw at ~180 Hz."""
    samples = []
    base = 180.0
    phase = 0.0
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        t = n * dt
        vib = 1.0 + 0.045 * math.sin(2.0 * math.pi * 7.0 * t)
        freq = base * vib
        saw = 2.0 * frac(phase) - 1.0
        # mild pulse / formant-ish AM
        am = 0.75 + 0.25 * math.sin(2.0 * math.pi * 12.0 * t)
        samples.append(saw * am)
        phase += freq * dt
    return samples


def loop_freq(cycles):
    """Frequency with an integer number of periods in NUM_CELLS samples."""
    return cycles * SAMPLE_RATE / NUM_CELLS


def gen_organ(rng):
    """Electric organ chord with integer-period sines."""
    # Near C4-E4-G4-C5: 262, 330, 392, 523 Hz
    freqs = [
        loop_freq(105),  # ~262.4 Hz
        loop_freq(132),  # ~329.9 Hz
        loop_freq(157),  # ~392.4 Hz
        loop_freq(209),  # ~522.4 Hz
    ]
    weights = [1.0, 0.85, 0.75, 0.45]
    samples = []
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        t = n * dt
        v = 0.0
        for f, w in zip(freqs, weights):
            v += w * math.sin(2.0 * math.pi * f * t)
            v += 0.18 * w * math.sin(2.0 * math.pi * 2.0 * f * t)
        trem = 0.92 + 0.08 * math.sin(2.0 * math.pi * loop_freq(2) * t)
        samples.append(v * trem)
    return samples


def gen_bass(rng):
    """Deep pulsing space bass."""
    f = loop_freq(22)  # ~55 Hz
    samples = []
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        t = n * dt
        s1 = math.sin(2.0 * math.pi * f * t)
        s2 = math.sin(2.0 * math.pi * 2.0 * f * t)
        tri = 2.0 * abs(2.0 * frac(f * t) - 1.0) - 1.0
        pulse = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 5.0 * t))
        samples.append((0.7 * s1 + 0.18 * s2 + 0.22 * tri) * pulse)
    return samples


def gen_ufo(rng):
    """Sine with fast LFO vibrato and a slight glide."""
    samples = []
    phase = 0.0
    dt = 1.0 / SAMPLE_RATE
    for n in range(NUM_CELLS):
        t = n * dt
        u = n / (NUM_CELLS - 1)
        base = 480.0 + 80.0 * u
        vib = 1.0 + 0.12 * math.sin(2.0 * math.pi * 26.0 * t)
        freq = base * vib
        samples.append(math.sin(2.0 * math.pi * phase))
        phase += freq * dt
    return samples


def gen_water(rng):
    """Random short rising-frequency bubble blips."""
    samples = [0.0] * NUM_CELLS
    bubbles = []
    t = 0.012
    while t < DURATION - 0.02:
        dur = rng.uniform(0.018, 0.048)
        f0 = rng.uniform(420.0, 900.0)
        f1 = f0 * rng.uniform(1.35, 2.1)
        amp = rng.uniform(0.55, 1.0)
        bubbles.append((t, dur, f0, f1, amp))
        t += rng.uniform(0.028, 0.07)
    for n in range(NUM_CELLS):
        time = n / SAMPLE_RATE
        v = 0.0
        for start, dur, f0, f1, amp in bubbles:
            dt = time - start
            if 0.0 <= dt < dur:
                u = dt / dur
                env = math.sin(math.pi * u) ** 1.2
                freq = f0 + (f1 - f0) * (u ** 0.7)
                v += amp * env * math.sin(2.0 * math.pi * freq * dt)
        samples[n] = v
    return samples


def gen_arcade(rng):
    """8-bit square arpeggio."""
    # C major pentatonic-ish, integer cycles per note slice
    note_len = NUM_CELLS // 8
    cycle_counts = [33, 41, 49, 66, 49, 41, 33, 26]  # ~330, 410, 490, 660 Hz
    samples = []
    for i, cycles in enumerate(cycle_counts):
        start = i * note_len
        end = NUM_CELLS if i == 7 else (i + 1) * note_len
        length = end - start
        freq = cycles * SAMPLE_RATE / float(length)
        for k in range(length):
            t = k / SAMPLE_RATE
            s = 1.0 if frac(freq * t) < 0.5 else -1.0
            # tiny click-softening inside the note
            local_fade = min(8, length // 8)
            g = 1.0
            if k < local_fade:
                g = k / local_fade
            elif k >= length - local_fade:
                g = (length - 1 - k) / local_fade
            samples.append(s * g)
    return samples[:NUM_CELLS]


GENERATORS = {
    "bell": gen_bell,
    "rain": gen_rain,
    "laser": gen_laser,
    "robot": gen_robot,
    "organ": gen_organ,
    "bass": gen_bass,
    "ufo": gen_ufo,
    "water": gen_water,
    "arcade": gen_arcade,
}


def generate_one(name):
    rng = random.Random(42)
    floats = GENERATORS[name](rng)
    if len(floats) != NUM_CELLS:
        raise RuntimeError(f"{name}: expected {NUM_CELLS} samples, got {len(floats)}")
    fade_edges(floats)
    return normalize_to_int8(floats)


def file_kib(path):
    return os.path.getsize(path) / 1024.0


def main():
    os.makedirs(MOZZI_DIR, exist_ok=True)
    os.makedirs(WAV_DIR, exist_ok=True)

    created = []
    for name in SOUND_NAMES:
        data = generate_one(name)
        wav_path = os.path.join(WAV_DIR, f"{name}.wav")
        hdr_path = os.path.join(MOZZI_DIR, f"{name}.h")
        write_wav(wav_path, data)
        write_mozzi_header(hdr_path, name, data)
        created.append(wav_path)
        created.append(hdr_path)

    print("Created files:")
    for path in created:
        rel = os.path.relpath(path, SCRIPT_DIR)
        print(f"  {rel}: {file_kib(path):.2f} KB")


if __name__ == "__main__":
    main()
