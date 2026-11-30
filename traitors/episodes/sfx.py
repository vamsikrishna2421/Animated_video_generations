# AI Traitors: meme sound effects, all synthesized here from sine waves, noise and envelopes (no recorded, film or
# library audio; MEME_STYLE.md). Each function returns a mono float array at SR.
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
_rng = np.random.default_rng(7)


def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(n, a=0.005, r=None):
    e = np.ones(n)
    k = max(1, int(a * SR))
    e[:k] = np.linspace(0, 1, k)
    return e if r is None else e * np.exp(-np.arange(n) / SR * r)


def _lp(x, f):
    return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)


def _bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def boom():   # the punchline boom: a deep sine drop, a little grit
    t = _t(1.6)
    x = np.sin(2 * np.pi * (38 + 90 * np.exp(-t * 9)) * t) * np.exp(-t * 2.6)
    return np.tanh(2.2 * x) * 0.9


def dhin():   # a dhol-style hit: a pitched membrane plus a slap
    t = _t(1.1)
    x = np.sin(2 * np.pi * (70 + 55 * np.exp(-t * 18)) * t) * np.exp(-t * 5)
    slap = _bp(_rng.standard_normal(len(t)), 800, 3500) * np.exp(-t * 60) * 0.5
    return np.tanh(1.6 * (x + slap)) * 0.9


def scratch():   # record scratch: a noise burst swept up then down
    t = _t(0.55)
    sweep = 600 + 2400 * np.sin(np.pi * t / 0.55) ** 2
    ph = 2 * np.pi * np.cumsum(sweep) / SR
    x = np.sign(np.sin(ph)) * 0.25 + _bp(_rng.standard_normal(len(t)), 900, 5000) * 0.6
    return x * _env(len(t), 0.01) * np.minimum(1, (0.55 - t) / 0.08)


def crickets(d=2.2):   # chirps: short bursts of a 4.6 kHz tone, in threes
    t = _t(d)
    x = np.zeros(len(t))
    for k in np.arange(0.1, d - 0.2, 0.55):
        for j in range(3):
            a = int((k + j * 0.045) * SR); L = int(0.03 * SR)
            if a + L < len(x):
                tt = np.arange(L) / SR
                x[a:a + L] += np.sin(2 * np.pi * 4600 * tt) * np.sin(np.pi * tt / 0.03)
    return x * 0.35


def wahwah():   # the sad trombone: four falling notes, the last one wobbling
    out = []
    for i, (f, d) in enumerate([(311, 0.32), (293, 0.32), (277, 0.32), (262, 1.0)]):
        t = _t(d)
        vib = 1 + (0.03 * np.sin(2 * np.pi * 6 * t) if i == 3 else 0)
        ph = 2 * np.pi * np.cumsum(f * vib * (1 - 0.04 * (i == 3) * t)) / SR
        x = sum(np.sin(k * ph) / k for k in range(1, 7))
        out.append(_lp(x, 1800) * _env(len(t), 0.02) * np.minimum(1, (d - t) / 0.05))
    return np.concatenate(out) * 0.35


def reed(d=2.4):   # a shehnai-style reed phrase in a minor mode (a murder): buzzy, with vibrato
    notes = [(69, 0.5), (70, 0.35), (72, 0.45), (70, 0.4), (69, 0.7)]
    out = []
    for m, dd in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        t = _t(dd)
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))) / SR
        x = np.tanh(3 * np.sin(ph)) + 0.4 * np.sin(2 * ph)
        out.append(_bp(x, 400, 3200) * _env(len(t), 0.03) * np.minimum(1, (dd - t) / 0.06))
    return np.concatenate(out) * 0.28


def bell():   # boxing bell: two strikes of an inharmonic FM bell
    out = np.zeros(int(1.4 * SR))
    for k in (0.0, 0.28):
        t = _t(1.1)
        x = np.sin(2 * np.pi * 1180 * t + 2.2 * np.sin(2 * np.pi * 1640 * t)) * np.exp(-t * 3.5)
        a = int(k * SR); out[a:a + len(x)] += x[:len(out) - a]
    return out * 0.4


def gavel():   # two dry wooden knocks
    out = np.zeros(int(0.6 * SR))
    for k in (0.0, 0.22):
        t = _t(0.15)
        x = (np.sin(2 * np.pi * 420 * t) + _bp(_rng.standard_normal(len(t)), 300, 2500) * 0.6) * np.exp(-t * 45)
        a = int(k * SR); out[a:a + len(x)] += x
    return out * 0.8


def shing():   # a knife being drawn: bright metallic sweep
    t = _t(0.7)
    x = sum(np.sin(2 * np.pi * f * (1 + 0.3 * t) * t) for f in (2900, 4300, 6100)) / 3
    return (x * np.exp(-t * 4) + _bp(_rng.standard_normal(len(t)), 4000, 9000) * np.exp(-t * 20) * 0.3) * 0.45


def ghost():   # a theremin-like "ooo": a slow sliding sine with wide vibrato
    t = _t(1.6)
    f = 520 + 120 * np.sin(np.pi * t / 1.6) + 18 * np.sin(2 * np.pi * 5 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return x * np.sin(np.pi * t / 1.6) ** 1.5 * 0.3


def rimshot():   # "ba dum tss": two toms and a cymbal
    out = np.zeros(int(1.3 * SR))
    for k, f in ((0.0, 180), (0.16, 130)):
        t = _t(0.25)
        x = np.sin(2 * np.pi * f * t) * np.exp(-t * 18)
        a = int(k * SR); out[a:a + len(x)] += x
    t = _t(0.9)
    cym = _bp(_rng.standard_normal(len(t)), 5000, 12000) * np.exp(-t * 4)
    a = int(0.36 * SR); out[a:a + len(t)] += cym * 0.5
    return out * 0.6


def whistles(d=1.8):   # a crowd's whistles (a mass entry): several sliding pure tones
    t = _t(d)
    x = np.zeros(len(t))
    for k in range(5):
        st = _rng.uniform(0, d * 0.5); L = _rng.uniform(0.4, 0.9)
        a, b = int(st * SR), int(min(d, st + L) * SR)
        tt = np.arange(b - a) / SR
        f = _rng.uniform(1900, 2600) * (1 + 0.25 * np.sin(np.pi * tt / L))
        x[a:b] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / (b - a) * SR) ** 0.5
    return x * 0.18 + _bp(_rng.standard_normal(len(t)), 300, 2500) * 0.04 * np.sin(np.pi * t / d)


def tick():   # a clock tick
    t = _t(0.06)
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120) * 0.5


def ding():   # correct answer
    t = _t(0.9)
    return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 5) * 0.35


def buzzer():   # wrong answer
    t = _t(0.6)
    return np.sign(np.sin(2 * np.pi * 110 * t)) * 0.18 * _env(len(t), 0.01) * np.minimum(1, (0.6 - t) / 0.05)


def drumroll(d=1.4):
    t = _t(d)
    x = np.zeros(len(t))
    for k in np.arange(0, d, 0.045):
        a = int(k * SR); L = int(0.04 * SR)
        if a + L < len(x):
            x[a:a + L] += _bp(_rng.standard_normal(L), 200, 3000) * np.exp(-np.arange(L) / SR * 60)
    return x * (0.3 + 0.5 * t / d) * 0.6


def dundun():   # "dun dun duuun": three brass-like stabs, the last one long
    out = []
    for m, d in ((48, 0.3), (48, 0.3), (44, 1.3)):
        f = 440 * 2 ** ((m - 69) / 12)
        t = _t(d)
        x = sum(np.sin(2 * np.pi * f * k * t) / k ** 0.8 for k in range(1, 9))
        out.append(_lp(x, 2400) * _env(len(t), 0.02) * np.minimum(1, (d - t) / 0.08) * (np.exp(-t * 1.2) if d > 1 else 1))
    return np.concatenate(out) * 0.25


def boing():
    t = _t(0.7)
    f = 180 + 260 * np.exp(-t * 6) * (1 + 0.5 * np.sin(2 * np.pi * 9 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) * 0.45


def whoosh():
    t = _t(0.5)
    n = _rng.standard_normal(len(t))
    return _bp(n, 500, 4000) * np.sin(np.pi * t / 0.5) ** 2 * 0.35


SFX = {k: v for k, v in globals().items() if callable(v) and not k.startswith("_") and k not in ("butter", "sosfilt")}


if __name__ == "__main__":   # write every effect to a folder, to listen
    import sys
    import soundfile as sf
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sfx"
    import os
    os.makedirs(out, exist_ok=True)
    for k, f in SFX.items():
        sf.write(f"{out}/{k}.wav", f(), SR)
    print(sorted(SFX))
