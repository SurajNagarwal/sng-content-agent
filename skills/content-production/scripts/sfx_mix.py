#!/usr/bin/env python3
"""Sound design for viral-format Reels: an original synthesized music bed (no samples,
no copyright), UI sound effects on every visual beat, and ducking under the voice.

build(voice_path, cues, duration, out_wav, music=True)
  cues: [(name, time_s)] from reel_viral.py. Names: whoosh, pop, boom, tick, key, ding, hit, stamp, vroom.
Needs numpy and ffmpeg.
"""
import subprocess
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t_(d): return np.arange(int(SR * d)) / SR
def env(n, a=0.005, r=0.2):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    return e * np.exp(-np.arange(n) / (r * SR))
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))
def sweep(f0, f1, d, shape="sine"):
    t = t_(d); f = np.geomspace(f0, f1, len(t)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) if shape == "sine" else 2 * ((ph / (2 * np.pi)) % 1) - 1
def norm(x, peak=1.0): m = np.max(np.abs(x)) or 1; return x / m * peak


def sfx(name):
    if name == "whoosh":
        d = 0.42; n = int(SR * d); x = rng.standard_normal(n)
        # rising then falling band: filter in chunks with a moving centre
        out = np.zeros(n); ch = 1024
        for i in range(0, n, ch):
            p = i / n; c = 300 + 3200 * np.sin(np.pi * p)
            out[i:i + ch] = band(x[i:i + ch], c * 0.5, c * 1.6)
        return norm(out * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5, 0.35)
    if name == "pop":
        return norm(sweep(500, 1300, 0.09) * env(int(SR * 0.09), 0.002, 0.03), 0.35)
    if name == "boom":
        n = int(SR * 0.9); low = sweep(110, 42, 0.9) * env(n, 0.003, 0.35)
        click = band(rng.standard_normal(n), 1500, 6000) * env(n, 0.001, 0.015)
        return norm(low + 0.4 * click, 0.75)
    if name == "tick":
        n = int(SR * 0.12); return norm((np.sin(2 * np.pi * 1760 * t_(0.12)) + 0.5 * np.sin(2 * np.pi * 2640 * t_(0.12))) * env(n, 0.001, 0.035), 0.3)
    if name == "key":
        n = int(SR * 0.03); return norm(band(rng.standard_normal(n), 2000, 8000) * env(n, 0.0005, 0.006), 0.18)
    if name == "ding":
        n = int(SR * 0.7); t = t_(0.7)
        return norm((np.sin(2 * np.pi * 1318 * t) + 0.6 * np.sin(2 * np.pi * 1976 * t)) * env(n, 0.002, 0.25), 0.3)
    if name == "hit":
        n = int(SR * 0.4); return norm(sweep(140, 55, 0.4) * env(n, 0.002, 0.12) + 0.5 * band(rng.standard_normal(n), 200, 3000) * env(n, 0.001, 0.04), 0.6)
    if name == "stamp":
        n = int(SR * 0.5); thud = sweep(120, 40, 0.5) * env(n, 0.001, 0.15)
        slap = band(rng.standard_normal(n), 400, 5000) * env(n, 0.0005, 0.05)
        return norm(thud + 0.8 * slap, 0.8)
    if name == "vroom":
        d = 1.3; n = int(SR * d); t = t_(d)
        eng = sweep(70, 150, d, "saw") * (0.7 + 0.3 * np.sin(2 * np.pi * 28 * t))
        eng = band(eng, 40, 900) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8
        return norm(eng, 0.3)
    return np.zeros(1)


def music_bed(dur, bpm=112):
    """Upbeat minimal bed: kick, clap, hats, bass and a soft pad on Am-F-C-G."""
    n = int(SR * dur); L = np.zeros(n); R = np.zeros(n); beat = 60 / bpm
    def add(buf, x, at):
        i = int(at * SR)
        if i >= n: return
        x = x[: n - i]; buf[i:i + len(x)] += x
    kick = sweep(150, 45, 0.3) * env(int(SR * 0.3), 0.001, 0.09)
    clap = band(rng.standard_normal(int(SR * 0.18)), 900, 6000) * env(int(SR * 0.18), 0.001, 0.05)
    hat = band(rng.standard_normal(int(SR * 0.05)), 7000, 15000) * env(int(SR * 0.05), 0.0005, 0.012)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]   # Am F C G (MIDI)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    b = 0; t = 0.0
    while t < dur:
        if b % 4 in (0, 2): add(L, kick * 0.9, t); add(R, kick * 0.9, t)
        if b % 4 in (1, 3): add(L, clap * 0.35, t); add(R, clap * 0.35, t + 0.004)
        add(L, hat * 0.18, t + beat / 2); add(R, hat * 0.22, t + beat / 2)
        if b % 4 == 0:
            ch = chords[(b // 4) % 4]; d = beat * 4; tt = t_(d)
            pad = sum(np.sin(2 * np.pi * hz(m) * tt + k) for k, m in enumerate(ch))
            pad *= np.minimum(1, tt / 0.3) * np.minimum(1, (d - tt) / 0.3) * 0.07
            bass = np.sin(2 * np.pi * hz(ch[0] - 24) * tt) * 0.18
            bass *= (0.6 + 0.4 * np.abs(np.sin(np.pi * tt / beat)))
            add(L, pad + bass, t); add(R, pad * 0.9 + bass, t)
        b += 1; t += beat
    fade = np.minimum(1, np.arange(n) / (0.4 * SR)) * np.minimum(1, (n - np.arange(n)) / (1.2 * SR))
    return np.stack([L, R]) * fade


def read_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.astype(np.float64)


def build(voice_path, cues, dur, out_wav, music=True):
    v = read_audio(voice_path); n = max(int(dur * SR), v.shape[1])
    voice = np.zeros((2, n)); voice[:, :v.shape[1]] = v
    fx = np.zeros((2, n)); last = {}
    for name, at in cues:
        if name == "key" and at - last.get("key", -1) < 0.06: continue
        last[name] = at; x = sfx(name); i = int(at * SR)
        if i >= n: continue
        x = x[: n - i]; pan = 0.15 if name in ("whoosh", "vroom") else 0.0
        fx[0, i:i + len(x)] += x * (1 - pan); fx[1, i:i + len(x)] += x * (1 + pan)
    mix = voice * 1.0 + fx * 0.4
    if music:
        m = music_bed(n / SR)
        if m.shape[-1] != n:  # float rounding can make the bed 1 sample off
            m = np.pad(m, [(0, 0)] * (m.ndim - 1) + [(0, max(0, n - m.shape[-1]))])[..., :n]
        # duck the music under the voice (smoothed voice envelope)
        e = np.abs(voice).mean(0); k = int(0.08 * SR)
        e = np.convolve(e, np.ones(k) / k, mode="same"); thr = (np.percentile(e, 90) or 1e-3)
        duck = 1 - 0.6 * np.clip(e / thr, 0, 1)
        mix += m * 0.2 * duck
    mix = mix / max(1e-6, np.max(np.abs(mix))) * 0.89      # -1 dBFS peak
    pcm = (mix.T * 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", out_wav],
                   input=pcm, check=True)
    return out_wav
