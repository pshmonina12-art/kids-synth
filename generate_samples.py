#!/usr/bin/env python3
"""Генератор детских семплов для синтезатора (Mozzi .h + WAV-превью).

Требует numpy и scipy (pip install numpy scipy).

Формат: 6554 отсчёта (0.4 с), моно, 16384 Гц, int8 в диапазоне -122..122.
Каждый семпл играется в `setLoopingOn()`, поэтому стык конца и начала
сделан бесшовно двумя способами:

* «петли» (текстуры, аккорды): все частоты, LFO и шумы периодичны на длине
  буфера (целое число периодов, шум строится через FFT, фильтры считаются
  по трижды склеенному сигналу и берётся средняя копия), капли и удары
  кладутся с заворотом через границу буфера;
* «события» (щипки, удары, мяуканье): громкость плавно уходит в ноль к
  концу и стартует из нуля, поэтому повтор звучит как ритмичный пульс.
"""

from __future__ import annotations

import os
import struct
import sys
import wave

import numpy as np
from scipy import signal

SAMPLE_RATE = 16384
NUM_CELLS = 6554
DURATION = NUM_CELLS / SAMPLE_RATE  # 0.4 s
PEAK = 122
INT16_SCALE = 256  # 122 -> 31232

SR = SAMPLE_RATE
N = NUM_CELLS
DUR = DURATION
TWO_PI = 2.0 * np.pi
T = np.arange(N) / SR          # время, с
U = np.arange(N) / N           # доля буфера 0..1 (для периодических LFO)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MOZZI_DIR = os.path.join(SCRIPT_DIR, "firmware", "samples_library")
WAV_DIR = os.path.join(SCRIPT_DIR, "frontend", "audio")


# ---------------------------------------------------------------------------
# Общие инструменты DSP
# ---------------------------------------------------------------------------

def cycles_for(freq):
    """Целое число периодов на длине буфера, ближайшее к freq Гц."""
    return max(1, int(round(freq * N / SR)))


def loop_hz(cycles):
    return cycles * SR / N


def sin_c(cycles, phase=0.0):
    """Синус с целым числом периодов на буфер (бесшовный)."""
    return np.sin(TWO_PI * (cycles * U + phase))


def attack(t, a):
    x = np.clip(t / a, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def phase_from(freq):
    """Фаза в периодах по мгновенной частоте; начинается с нуля."""
    f = np.asarray(freq, dtype=float)
    return (np.cumsum(f) - f) / SR


def _sosfilt(sos, x, circ):
    if circ:
        if len(x) != N:
            raise ValueError("circ-фильтр только для буфера целиком")
        return signal.sosfilt(sos, np.tile(x, 3))[N:2 * N]
    return signal.sosfilt(sos, x)


def lowpass(x, fc, order=2, circ=False):
    sos = signal.butter(order, min(fc, SR * 0.49), "lowpass", fs=SR, output="sos")
    return _sosfilt(sos, x, circ)


def highpass(x, fc, order=2, circ=False):
    sos = signal.butter(order, fc, "highpass", fs=SR, output="sos")
    return _sosfilt(sos, x, circ)


def bandpass(x, lo, hi, order=2, circ=False):
    sos = signal.butter(order, [lo, min(hi, SR * 0.49)], "bandpass", fs=SR, output="sos")
    return _sosfilt(sos, x, circ)


def resonator(x, fc, q, circ=False):
    """Узкий резонансный пик (деревянный корпус, форманта)."""
    b, a = signal.iirpeak(fc, q, fs=SR)
    return _sosfilt(signal.tf2sos(b, a), x, circ)


def svf(x, fc, q, mode="bp", circ=False):
    """Фильтр состояний (TPT) с меняющейся во времени частотой среза.

    mode: "bp" (единичный пик), "lp" или "hp". circ=True — фильтрует три
    копии буфера и берёт среднюю, поэтому периодический вход даёт
    периодический выход.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    fc = np.broadcast_to(np.asarray(fc, dtype=float), (n,))
    q = np.broadcast_to(np.asarray(q, dtype=float), (n,))
    if circ:
        x, fc, q = np.tile(x, 3), np.tile(fc, 3), np.tile(q, 3)
    g = np.tan(np.pi * np.clip(fc, 20.0, SR * 0.45) / SR)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    out = np.empty(len(x))
    ic1 = ic2 = 0.0
    sel = {"bp": 0, "lp": 1, "hp": 2}[mode]
    for i, (xi, A1, A2, A3, ki) in enumerate(
        zip(x.tolist(), a1.tolist(), a2.tolist(), a3.tolist(), k.tolist())
    ):
        v3 = xi - ic2
        v1 = A1 * ic1 + A2 * v3
        v2 = ic2 + A2 * ic1 + A3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if sel == 0:
            out[i] = ki * v1
        elif sel == 1:
            out[i] = v2
        else:
            out[i] = xi - ki * v1 - v2
    return out[n:2 * n] if circ else out


def _harmonic_sum(phase, freq, harmonics, amp):
    freq = np.broadcast_to(np.asarray(freq, dtype=float), (len(phase),))
    out = np.zeros(len(phase))
    limit = 0.45 * SR
    for h in harmonics:
        mask = h * freq < limit
        if not mask.any():
            break
        out += np.where(mask, amp(h) * np.sin(TWO_PI * h * phase), 0.0)
    return out


def saw_bl(phase, freq, rolloff=1.0):
    """Пила без алиасинга (аддитивно, гармоники до 0.45 * SR)."""
    fmin = max(float(np.min(freq)), 1.0)
    hmax = min(int(0.45 * SR / fmin), 300)
    return _harmonic_sum(phase, freq, range(1, hmax + 1), lambda h: 1.0 / h ** rolloff)


def square_bl(phase, freq):
    fmin = max(float(np.min(freq)), 1.0)
    hmax = min(int(0.45 * SR / fmin), 300)
    return _harmonic_sum(phase, freq, range(1, hmax + 1, 2), lambda h: 1.0 / h)


def periodic_noise(rng, beta=0.0, std=1.0):
    """Шум с наклоном спектра 1/f^beta, строго периодичный на N отсчётов."""
    spec = rng.normal(size=N // 2 + 1) + 1j * rng.normal(size=N // 2 + 1)
    f = np.fft.rfftfreq(N, 1.0 / SR)
    f[0] = f[1]
    spec *= f ** (-beta / 2.0)
    spec[0] = 0.0
    x = np.fft.irfft(spec, N)
    return x / x.std() * std


def smooth_random(rng, max_cycles=8, depth=0.4):
    """Плавная периодическая огибающая 1 +- depth из случайных синусов."""
    x = np.zeros(N)
    for c in range(1, max_cycles + 1):
        x += rng.uniform(0.3, 1.0) / c ** 0.5 * sin_c(c, rng.uniform())
    x /= np.abs(x).max()
    return 1.0 + depth * x


def add_at(buf, start, sig, wrap=False):
    start = int(start)
    if wrap:
        idx = (start + np.arange(len(sig))) % len(buf)
        np.add.at(buf, idx, sig)
    else:
        end = min(len(buf), start + len(sig))
        if 0 <= start < end:
            buf[start:end] += sig[: end - start]


def reverb(x, rt60=0.5, wet=0.3, circ=False, seed=7, damp=4500.0):
    """Шумовая реверберация. circ=True — циклическая свёртка (для петель)."""
    r = np.random.default_rng(seed)
    n_ir = max(64, int(rt60 * SR))
    t = np.arange(n_ir) / SR
    ir = r.normal(size=n_ir) * np.exp(-6.91 * t / rt60)
    ir = lowpass(ir, damp)
    ir /= np.sqrt(np.sum(ir ** 2))
    if circ:
        folded = np.zeros(N)
        np.add.at(folded, np.arange(n_ir) % N, ir)
        y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(folded), N)
    else:
        y = signal.fftconvolve(x, ir)[: len(x)]
    return x + wet * y


def pluck_excitation(rng, length, bright, pos):
    e = rng.uniform(-1.0, 1.0, length)
    a = 1.0 - bright * 0.9
    e = signal.lfilter([1.0 - a], [1.0, -a], e)
    shift = max(1, int(pos * length))
    e = e - np.roll(e, shift)  # положение щипка -> гребёнка
    e -= e.mean()
    return e / np.abs(e).max()


def karplus(freq, rng, n=N, bright=0.5, pos=0.3, damp=0.5, decay=0.996):
    """Карплус-Стронг с дробной задержкой (all-pass) и регулируемым затуханием."""
    period = SR / freq
    d_int = int(period - damp - 0.5)
    frac = period - damp - d_int
    ap = (1.0 - frac) / (1.0 + frac)
    line = pluck_excitation(rng, d_int, bright, pos).tolist()
    out = np.empty(n)
    prev = ax1 = ay1 = 0.0
    idx = 0
    for i in range(n):
        v = line[idx]
        out[i] = v
        lpv = (1.0 - damp) * v + damp * prev
        prev = v
        y = ap * lpv + ax1 - ap * ay1
        ax1, ay1 = lpv, y
        line[idx] = y * decay
        idx += 1
        if idx == d_int:
            idx = 0
    return out


def unit(x):
    m = np.abs(x).max()
    return x / m if m > 1e-12 else x


def event_edges(x, head=0.0007, tail=0.030):
    """Мягкий вход и затухание в ноль: событие стартует и кончается тишиной."""
    x = x.copy()
    h = max(2, int(head * SR))
    x[:h] *= np.sin(np.linspace(0.0, np.pi / 2, h)) ** 2
    tl = int(tail * SR)
    x[-tl:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, tl)))
    x[0] = 0.0
    x[-1] = 0.0
    return x


# ---------------------------------------------------------------------------
# ГРУППА 1: события и удары
# ---------------------------------------------------------------------------

def snd_kalimba(rng):
    f = 523.25
    ks = unit(karplus(f, rng, bright=0.22, pos=0.45, damp=0.5, decay=0.9965))
    tine = (np.sin(TWO_PI * f * T) * np.exp(-T * 7.0) * 0.55
            + np.sin(TWO_PI * f * 5.4 * T) * np.exp(-T * 38.0) * 0.10)
    body = 1.3 * resonator(ks, 780, 4.0) + 0.7 * resonator(ks, 1500, 5.0)
    thump = lowpass(rng.normal(size=N) * np.exp(-T * 450.0), 900) * 0.5
    x = lowpass(0.8 * ks + tine + body + thump, 6500)
    return reverb(x, rt60=0.25, wet=0.15)


def snd_bell(rng):
    fc = 880.0
    index = 2.2 * np.exp(-T * 6.5) + 0.35
    main = np.sin(TWO_PI * fc * T + index * np.sin(TWO_PI * fc * 1.4142 * T)) * np.exp(-T * 5.2)
    shimmer = 0.45 * np.sin(TWO_PI * fc * 1.0042 * T) * np.exp(-T * 5.8)
    p2 = 0.38 * np.sin(TWO_PI * fc * 2.76 * T) * np.exp(-T * 9.0)
    p3 = 0.20 * np.sin(TWO_PI * fc * 5.4 * T) * np.exp(-T * 15.0)
    twinkle = (0.28 * np.sin(TWO_PI * fc * 4.07 * T) * np.exp(-T * 9.0)
               * (0.5 + 0.5 * np.sin(TWO_PI * 11.0 * T)))
    x = main + shimmer + p2 + p3 + twinkle
    return reverb(x, rt60=0.45, wet=0.3)


def snd_harp(rng):
    f = 392.0
    s1 = unit(karplus(f, rng, bright=1.0, pos=0.18, damp=0.5, decay=0.9985))
    s2 = unit(karplus(f * 2.0, rng, bright=1.0, pos=0.25, damp=0.5, decay=0.998))
    x = s1.copy()
    add_at(x, int(0.035 * SR), 0.35 * s2)
    x = svf(x, 7500.0 * np.exp(-T * 7.0) + 1200.0, 0.9, "lp")  # быстрый спад верхов
    x = x + 0.5 * resonator(x, 280, 2.5)
    return highpass(x, 90)


def droplet(length, f0, f1, rate, decay):
    t = np.arange(length) / SR
    f = f0 + (f1 - f0) * (1.0 - np.exp(-t * rate))
    ph = TWO_PI * phase_from(f)
    return (np.sin(ph) + 0.12 * np.sin(2 * ph)) * np.exp(-t * decay) * attack(t, 0.0012)


def snd_drop(rng):
    x = np.zeros(N)
    add_at(x, 0, droplet(int(0.30 * SR), 450.0, 1950.0, 45.0, 22.0))
    add_at(x, int(0.19 * SR), 0.28 * droplet(int(0.20 * SR), 600.0, 2300.0, 55.0, 30.0))
    return x


def snd_laser(rng):
    os_ = 4  # 4x оверсэмплинг: дисторшн без алиасинга
    t = np.arange(N * os_) / (SR * os_)
    u = np.clip(t / 0.38, 0.0, 1.0)
    f = 3400.0 * (200.0 / 3400.0) ** u
    ph = TWO_PI * (np.cumsum(f) - f) / (SR * os_)
    core = np.sin(ph + 1.4 * np.sin(2.0 * ph))
    layer = np.sin(ph * 1.012 + 0.6 * np.sin(3.0 * ph))
    x = np.tanh(3.2 * (core + 0.5 * layer))
    env = attack(t, 0.0008) * (1.0 - 0.65 * np.clip(t / 0.40, 0, 1)) ** 0.8
    x = signal.resample_poly(x * env, 1, os_)
    return x[:N]


def snd_meow(rng):
    f0 = np.interp(U, [0, 0.10, 0.35, 0.65, 1.0], [520, 700, 900, 780, 460])
    f0 = f0 * (1.0 + 0.018 * np.sin(TWO_PI * 18.0 * T)) * (1.0 + 0.004 * rng.normal(size=N).cumsum() / 60)
    saw = saw_bl(phase_from(f0), f0, rolloff=1.0)
    f1 = np.interp(U, [0, 0.12, 0.35, 0.65, 1.0], [330, 330, 800, 800, 380])
    f2 = np.interp(U, [0, 0.12, 0.35, 0.65, 1.0], [2400, 2600, 1600, 1300, 900])
    breath = rng.normal(size=N) * 0.05
    x = svf(saw + breath, f1, 6.0, "bp") + 0.8 * svf(saw + breath, f2, 7.0, "bp")
    env = np.sin(np.pi * np.clip(U, 0, 1)) ** 0.7 * attack(T, 0.03)
    return x * env


def snd_kick(rng):
    f = 45.0 + 105.0 * np.exp(-T * 28.0)
    body = np.sin(TWO_PI * phase_from(f))
    env = np.exp(-T * 9.0) * attack(T, 0.0005)
    click = highpass(rng.normal(size=N), 1500) * np.exp(-T * 700.0) * 0.28
    return np.tanh(1.9 * body * env) + click


def snd_coin(rng):
    t1 = int(0.065 * SR)
    note1 = square_bl(phase_from(np.full(t1, 988.0)), np.full(t1, 988.0))
    note1 = note1 * np.sin(np.linspace(0.0, np.pi, t1)) ** 0.5
    n2 = N - t1
    tt = np.arange(n2) / SR
    f2 = np.full(n2, 1319.0)
    note2 = square_bl(phase_from(f2), f2) * np.exp(-tt * 7.0) * attack(tt, 0.001)
    x = np.zeros(N)
    add_at(x, 0, note1)
    add_at(x, t1, note2)
    return lowpass(x, 5000)


def snd_clap(rng):
    noise = bandpass(rng.normal(size=N), 1000, 2800)
    env = np.zeros(N)
    starts = [0.0, 0.009, 0.018, 0.027]
    for i, st in enumerate(starts):
        m = T >= st
        rate = 22.0 if i == len(starts) - 1 else 400.0
        env += np.where(m, np.exp(-(T - st) * rate), 0.0) * (0.8 + 0.1 * i)
    x = noise * env
    return x + 0.6 * resonator(x, 1500, 3.0)


def snd_tom(rng):
    f = 110.0 + 130.0 * np.exp(-T * 22.0)
    ph = TWO_PI * phase_from(f)
    x = (np.sin(ph) + 0.2 * np.sin(2.0 * ph)) * np.exp(-T * 10.0) * attack(T, 0.0006)
    stick = bandpass(rng.normal(size=N), 800, 3000) * np.exp(-T * 500.0) * 0.25
    return np.tanh(1.5 * x) + stick


def snd_bird(rng):
    x = np.zeros(N)

    def chirp(start_ms, dur_ms, fn, amp):
        n = int(dur_ms * SR / 1000.0)
        tt = np.arange(n) / SR
        u = tt / (n / SR)
        f = fn(u, tt)
        sig = np.sin(TWO_PI * phase_from(f)) * np.sin(np.pi * u) ** 0.8
        add_at(x, int(start_ms * SR / 1000.0), amp * sig)

    chirp(0, 70, lambda u, t: 2800 + 1500 * u ** 1.3, 1.0)
    chirp(95, 60, lambda u, t: 4600 - 1300 * u, 0.9)
    chirp(170, 170, lambda u, t: 3600 + 650 * np.sin(TWO_PI * 28.0 * t) + 300 * u, 0.85)
    return x


def snd_spring(rng):
    f = 180.0 * (1.0 + 0.8 * np.exp(-T * 7.0) * np.cos(TWO_PI * 13.0 * T))
    ph = TWO_PI * phase_from(f)
    x = np.tanh(2.0 * (np.sin(ph) + 0.5 * np.sin(2.0 * ph)))
    return x * np.exp(-T * 5.5) * attack(T, 0.002)


def snd_sparkle(rng):
    freqs = [1046.5, 1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2637.0]
    x = np.zeros(N)
    for i, f in enumerate(freqs):
        start = int(i * 0.028 * SR)
        n = N - start
        t = np.arange(n) / SR
        rate = 14.0 if i < len(freqs) - 1 else 7.0
        sig = np.sin(TWO_PI * f * t) + 0.3 * np.sin(TWO_PI * f * 2.0 * t)
        if f * 3.0 < 0.45 * SR:
            sig += 0.1 * np.sin(TWO_PI * f * 3.0 * t)
        add_at(x, start, sig * np.exp(-t * rate) * attack(t, 0.0015) * (0.6 + 0.07 * i))
    return reverb(x, rt60=0.4, wet=0.35)


# ---------------------------------------------------------------------------
# ГРУППА 2: текстуры и атмосфера
# ---------------------------------------------------------------------------

def snd_rain(rng):
    pink = highpass(periodic_noise(rng, beta=1.0), 600, circ=True)
    x = 0.5 * pink
    drops = np.zeros(N)
    for _ in range(55):
        n = int(0.012 * SR)
        t = np.arange(n) / SR
        f = rng.uniform(2200.0, 7000.0)
        amp = rng.uniform(0.15, 1.0) ** 2
        sig = np.sin(TWO_PI * f * t) * np.exp(-t * rng.uniform(500.0, 1200.0))
        sig += rng.normal(size=n) * np.exp(-t * 1800.0) * 0.4
        add_at(drops, rng.integers(0, N), amp * sig, wrap=True)
    for _ in range(8):
        n = int(0.025 * SR)
        t = np.arange(n) / SR
        f = rng.uniform(1200.0, 2200.0)
        sig = np.sin(TWO_PI * f * t) * np.exp(-t * 250.0)
        add_at(drops, rng.integers(0, N), rng.uniform(0.3, 0.8) * sig, wrap=True)
    return x + 1.4 * drops


def snd_crickets(rng):
    x = np.zeros(N)

    def cricket(cycles, offset_ms, bursts, pulses, period_ms, amp):
        carrier = np.sin(TWO_PI * cycles * U)  # целое число периодов на буфер
        plen = int(0.020 * SR)
        tt = np.arange(plen) / SR
        env = (1.0 - np.exp(-tt / 0.0025)) * np.exp(-tt / 0.0065)
        env /= env.max()
        for b in range(bursts):
            base = int(offset_ms * SR / 1000.0) + b * (N // bursts)
            for p in range(pulses):
                start = base + int(p * period_ms * SR / 1000.0)
                seg = (start + np.arange(plen)) % N
                np.add.at(x, seg, amp * env * carrier[seg])

    cricket(1680, 0, 2, 5, 28.0, 1.0)     # ~4.2 кГц
    cricket(1840, 83, 2, 4, 31.0, 0.55)   # ~4.6 кГц
    cricket(1560, 140, 2, 3, 26.0, 0.35)  # ~3.9 кГц
    return resonator(x, 4200, 25.0, circ=True) * 0.6 + x


def snd_purr(rng):
    pulses = 10  # 25 Гц
    imp = np.zeros(N)
    for i in range(pulses):
        imp[int(round(i * N / pulses))] = rng.uniform(0.8, 1.2)
    parts = (unit(resonator(imp, 95, 2.5, circ=True))
             + 0.9 * unit(resonator(imp, 190, 3.0, circ=True))
             + 0.5 * unit(resonator(imp, 420, 3.5, circ=True)))
    rumble = lowpass(periodic_noise(rng, beta=2.0), 350, circ=True)
    rumble = unit(rumble) * (0.3 + 0.7 * (0.5 + 0.5 * np.cos(TWO_PI * pulses * U)) ** 2)
    hum = 0.5 * sin_c(20) + 0.3 * sin_c(30, 0.2)
    x = parts + 0.8 * rumble + 0.5 * hum
    return lowpass(x, 1500, circ=True)


def snd_bubbles(rng):
    x = np.zeros(N)
    for _ in range(36):
        n = int(rng.uniform(0.025, 0.06) * SR)
        t = np.arange(n) / SR
        f0 = np.exp(rng.uniform(np.log(350.0), np.log(1800.0)))
        f = f0 * (1.0 + rng.uniform(30.0, 90.0) * t)
        sig = np.sin(TWO_PI * phase_from(f)) * np.exp(-t * rng.uniform(60.0, 140.0)) * attack(t, 0.001)
        add_at(x, rng.integers(0, N), rng.uniform(0.3, 1.0) * sig, wrap=True)
    bed = lowpass(periodic_noise(rng, beta=2.0), 500, circ=True) * 0.12
    return x + bed


def snd_wind(rng):
    n1 = periodic_noise(rng, 0.0)
    n2 = periodic_noise(rng, 0.0)
    fc1 = 650.0 + 450.0 * sin_c(1) + 220.0 * sin_c(3, 0.2)
    fc2 = 1900.0 + 900.0 * sin_c(2, 0.1) + 300.0 * sin_c(5)
    b1 = svf(n1, fc1, 7.0 + 3.0 * sin_c(2), "bp", circ=True)
    b2 = svf(n2, fc2, 9.0, "bp", circ=True)
    low = lowpass(n1, 200, circ=True) * 0.25
    return (b1 + 0.6 * b2 + low) * (0.75 + 0.25 * sin_c(1, 0.3))


def _vocoder_env(x, attack=0.006, release=0.04):
    """Огибающая полосы. Считается по трём копиям, чтобы петля осталась бесшовной."""
    rect = np.abs(np.tile(x, 3))
    out = np.empty_like(rect)
    env = 0.0
    a_atk = np.exp(-1.0 / (attack * SR))
    a_rel = np.exp(-1.0 / (release * SR))
    for i, sample in enumerate(rect):
        coef = a_atk if sample > env else a_rel
        env = coef * env + (1.0 - coef) * sample
        out[i] = env
    return out[N:2 * N]


def snd_robot(rng):
    """Робот поёт как космический хор: рот переходит от «а» к «о» и обратно, сверху вокодер."""
    src = np.zeros(N)
    carrier = np.zeros(N)
    # Несколько голосов, как у хора, но с более жёсткой несущей для роботного тембра.
    for cycles, detune, weight in ((44, 0, 1.15), (44, 1, 0.55), (66, 0, 0.42), (88, -1, 0.28)):
        c = cycles + detune
        f = loop_hz(c) * (1.0 + 0.008 * sin_c(3, rng.uniform()))
        phase = phase_from(f)
        src += weight * saw_bl(phase, f, rolloff=1.05)
        carrier += weight * saw_bl(phase, f, rolloff=0.75)
    src += 0.08 * periodic_noise(rng, 0.3)

    # Как в космическом хоре: за оборот петли рот открывается от «А» к «О» и закрывается обратно.
    m = 0.5 - 0.5 * np.cos(TWO_PI * U)
    a_f = (760.0, 1200.0, 2650.0)
    o_f = (470.0, 820.0, 2780.0)
    gains = (1.0, 0.74, 0.30)
    qs = (7.5, 8.5, 10.0)
    vowel = np.zeros(N)
    for (fa, fo), gain, q in zip(zip(a_f, o_f), gains, qs):
        vowel += gain * svf(src, fa + (fo - fa) * m, q, "bp", circ=True)

    edges = (160, 280, 420, 600, 820, 1100, 1450, 1900, 2500, 3300, 4300, 5600)
    vocoded = np.zeros(N)
    for lo, hi in zip(edges, edges[1:]):
        mod_band = bandpass(vowel, lo, hi, circ=True)
        car_band = bandpass(carrier, lo, hi, circ=True)
        env = _vocoder_env(mod_band, attack=0.014, release=0.08)
        vocoded += car_band * env

    # Вокодера больше, живой голос тише. Лёгкий дисторшн добавляет роботный край, не ломая гласную.
    mixed = 0.84 * unit(vocoded) + 0.32 * unit(vowel)
    peak = np.abs(mixed).max()
    driven = np.tanh(1.65 * mixed / peak) if peak > 1e-9 else mixed
    return reverb(driven, rt60=0.42, wet=0.2, circ=True)


def snd_siren(rng):
    """Сирена: мягкий вой вверх и вниз за один оборот петли."""
    wail = 0.5 - 0.5 * np.cos(TWO_PI * U)
    freq = 620.0 + 760.0 * wail
    phase = phase_from(freq)
    total = phase[-1] + freq[-1] / SR
    phase = phase * (np.round(total) / total)
    tone = np.sin(TWO_PI * phase)
    tone += 0.18 * np.sin(TWO_PI * 2.0 * phase)
    tone += 0.05 * np.sin(TWO_PI * 3.0 * phase)
    horn = np.tanh(1.15 * tone)
    air = 0.04 * bandpass(periodic_noise(rng, 0.6), 900, 2400, circ=True)
    return horn + air


def snd_organ(rng):
    chord = [105, 132, 157, 210]  # C4 E4 G4 C5, целые периоды
    drawbars = [(1, 1.0), (2, 0.5), (3, 0.3), (4, 0.2)]
    x = np.zeros(N)
    for k in chord:
        for detune, w_d in ((-1, 0.5), (0, 1.0), (1, 0.5)):  # хорус: биения 2.5 Гц
            for h, w_h in drawbars:
                x += w_d * w_h * sin_c((k + detune) * h, rng.uniform())
    x += 0.15 * sin_c(chord[0] * 6) * (0.5 + 0.5 * sin_c(3))  # волшебная искорка
    x *= 0.88 + 0.12 * sin_c(2)
    return reverb(x, rt60=0.5, wet=0.2, circ=True)


def snd_choir(rng):
    voices = [(52, 0), (78, 0), (105, -1), (105, 1), (132, -1), (132, 1),
              (157, -1), (157, 1), (210, -1), (210, 1)]
    src = np.zeros(N)
    for i, (k, d) in enumerate(voices):
        c = k + d
        f = loop_hz(c) * (1.0 + 0.006 * sin_c(2, rng.uniform()))
        src += saw_bl(phase_from(f), f, rolloff=1.0) * (1.0 if k > 60 else 1.4)
    src += rng.normal(size=N) * 0.2
    m = 0.5 - 0.5 * np.cos(TWO_PI * U)  # 0 = «А», 1 = «О»
    a_f = (800.0, 1150.0, 2800.0)
    o_f = (450.0, 800.0, 2830.0)
    gains = (1.0, 0.7, 0.3)
    qs = (8.0, 10.0, 12.0)
    x = np.zeros(N)
    for (fa, fo), g, q in zip(zip(a_f, o_f), gains, qs):
        x += g * svf(src, fa + (fo - fa) * m, q, "bp", circ=True)
    return reverb(x, rt60=0.9, wet=0.4, circ=True)


def snd_chimes(rng):
    tubes = [1046.5, 1318.5, 1568.0, 1760.0, 2093.0, 2349.0, 2637.0]
    x = np.zeros(N)
    starts = np.sort(rng.integers(0, N, size=9))
    length = int(0.38 * SR)
    t = np.arange(length) / SR
    taper = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, int(0.12 * SR))))
    for st in starts:
        f = tubes[rng.integers(0, len(tubes))]
        amp = rng.uniform(0.5, 1.0)
        sig = np.zeros(length)
        for ratio, a, rate in ((1.0, 1.0, 7.0), (2.76, 0.35, 11.0), (5.4, 0.18, 17.0)):
            if f * ratio < 0.45 * SR:
                sig += a * np.sin(TWO_PI * f * ratio * t) * np.exp(-t * rate)
        sig *= attack(t, 0.0015)
        sig[-len(taper):] *= taper
        add_at(x, st, amp * sig, wrap=True)
    return reverb(x, rt60=0.7, wet=0.3, circ=True)


def snd_fire(rng):
    rumble = lowpass(periodic_noise(rng, beta=2.0), 300, circ=True) * smooth_random(rng, 6, 0.4)
    hiss = bandpass(periodic_noise(rng, 0.0), 2500, 6000, circ=True) * 0.15 * smooth_random(rng, 8, 0.6)
    crackles = np.zeros(N)
    for _ in range(90):
        n = int(rng.uniform(0.001, 0.005) * SR)
        sig = rng.normal(size=n) * np.exp(-np.arange(n) / (n / 3.0))
        add_at(crackles, rng.integers(0, N), min(rng.exponential(0.3), 1.0) * sig, wrap=True)
    crackles = highpass(crackles, 1200, circ=True)
    for _ in range(6):
        n = int(0.012 * SR)
        t = np.arange(n) / SR
        pop = np.sin(TWO_PI * rng.uniform(600.0, 1500.0) * t) * np.exp(-t * 280.0)
        add_at(crackles, rng.integers(0, N), rng.uniform(0.5, 1.0) * pop, wrap=True)
    return 0.5 * rumble + hiss + 1.2 * crackles


# ---------------------------------------------------------------------------
# Реестр: имя, группа, функция, тип (event/loop), seed
# ---------------------------------------------------------------------------

SOUNDS = (
    # Группа 1: события и удары
    ("kalimba", "events", snd_kalimba, "event"),
    ("bell", "events", snd_bell, "event"),
    ("harp", "events", snd_harp, "event"),
    ("drop", "events", snd_drop, "event"),
    ("laser", "events", snd_laser, "event"),
    ("meow", "events", snd_meow, "event"),
    ("kick", "events", snd_kick, "event"),
    ("clap", "events", snd_clap, "event"),
    ("tom", "events", snd_tom, "event"),
    ("bird", "events", snd_bird, "event"),
    ("spring", "events", snd_spring, "event"),
    ("sparkle", "events", snd_sparkle, "event"),
    # Группа 2: текстуры и атмосфера
    ("rain", "textures", snd_rain, "loop"),
    ("crickets", "textures", snd_crickets, "loop"),
    ("purr", "textures", snd_purr, "loop"),
    ("bubbles", "textures", snd_bubbles, "loop"),
    ("wind", "textures", snd_wind, "loop"),
    ("robot", "textures", snd_robot, "loop"),
    ("organ", "textures", snd_organ, "loop"),
    ("choir", "textures", snd_choir, "loop"),
    ("chimes", "textures", snd_chimes, "loop"),
    ("fire", "textures", snd_fire, "loop"),
    ("siren", "textures", snd_siren, "loop"),
)

SOUND_NAMES = tuple(item[0] for item in SOUNDS)


# ---------------------------------------------------------------------------
# Нормализация и запись файлов
# ---------------------------------------------------------------------------

def to_int8(x, kind):
    """Нормализует в -PEAK..PEAK; тихие/шумные звуки поджимаются tanh."""
    x = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(x)):
        raise RuntimeError("в сигнале NaN/Inf")
    if kind == "event":
        x = event_edges(x)
        target, max_drive = 0.20, 3.0
    else:
        x = x - x.mean()
        target, max_drive = 0.30, 4.5
    peak = np.abs(x).max()
    if peak < 1e-9:
        raise RuntimeError("тишина")
    x = x / peak
    y = x
    for drive in np.linspace(1.0, max_drive, 60):
        y = np.tanh(drive * x) / np.tanh(drive)
        if np.sqrt(np.mean(y ** 2)) >= target:
            break
    q = np.clip(np.round(y * PEAK / np.abs(y).max()), -PEAK, PEAK).astype(np.int16)
    if kind == "event":
        q[0] = 0
        q[-1] = 0
    return q


def seam_report(q, kind):
    """Скачок на стыке конец->начало не должен превышать любой шаг внутри сигнала."""
    steps = np.abs(np.diff(q.astype(int)))
    typical = max(float(steps.max()), 1.0)  # самый резкий шаг внутри сигнала
    jump = abs(int(q[0]) - int(q[-1]))
    ok = jump <= typical + 2
    return jump, typical, ok


def write_wav(path, int8_samples):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = b"".join(struct.pack("<h", int(s) * INT16_SCALE) for s in int8_samples)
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
    values = [int(v) for v in int8_samples]
    for i in range(0, len(values), per_line):
        chunk = values[i: i + per_line]
        comma = "," if i + per_line < len(values) else ""
        lines.append(f"  {', '.join(str(v) for v in chunk)}{comma}")
    lines.extend(["};", "", "#endif", ""])
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines))


def file_kib(path):
    return os.path.getsize(path) / 1024.0


def main():
    if len(set(SOUND_NAMES)) != len(SOUNDS):
        print("Ошибка: имена звуков в реестре должны быть уникальными", file=sys.stderr)
        return 1
    os.makedirs(MOZZI_DIR, exist_ok=True)
    os.makedirs(WAV_DIR, exist_ok=True)

    created = []
    problems = []
    print(f"{'звук':<10}{'тип':<7}{'peak':>5}{'rms':>6}{'шов':>5}")
    for index, (name, _group, fn, kind) in enumerate(SOUNDS):
        rng = np.random.default_rng(1000 + index)
        try:
            raw = fn(rng)
            if len(raw) != NUM_CELLS:
                raise RuntimeError(f"ожидалось {NUM_CELLS} отсчётов, получено {len(raw)}")
            q = to_int8(raw, kind)
            wav_path = os.path.join(WAV_DIR, f"{name}.wav")
            hdr_path = os.path.join(MOZZI_DIR, f"{name}.h")
            write_wav(wav_path, q)
            write_mozzi_header(hdr_path, name, q)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{name}: {exc}")
            print(f"{name:<10}ОШИБКА: {exc}")
            continue
        jump, typical, ok = seam_report(q, kind)
        if not ok:
            problems.append(f"{name}: щелчок на стыке (скачок {jump}, макс. шаг внутри {typical:.0f})")
        rms = float(np.sqrt(np.mean(q.astype(float) ** 2)))
        print(f"{name:<10}{kind:<7}{int(np.abs(q).max()):>5}{rms:>6.1f}{jump:>5}{'' if ok else '  !'}")
        created.extend([wav_path, hdr_path])

    print(f"\nСоздано файлов: {len(created)}")
    for path in created:
        print(f"  {os.path.relpath(path, SCRIPT_DIR)}: {file_kib(path):.2f} KB")
    if problems:
        print("\nПроблемы:", file=sys.stderr)
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
