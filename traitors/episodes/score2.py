# AI Traitors, run 2: the score. A different music bed for each kind of scene (MEME_STYLE.md), all synthesized here:
#   villain  the tower: a low drone and a slow minor bass ostinato        sneaky  private talks: tiptoe pizzicato
#   bouncy   daytime chatter: light major plucks and a shaker            secret  plans and thoughts: a quiet music box
#   tense    the round table: a ticking clock over a low pulse           drum    the vote: soft toms
#   sad      a murder: a slow minor pad                                   drama   banishment and reveal: low strings
#   soft     the diary room: a warm pad                                   rise    the end card: the bed builds
# Beds cross-fade at scene changes, duck about 11 dB under speech, cut to silence before each hard moment (the hush
# beats), and the meme sound effects sit on top, unducked.
import numpy as np
from scipy.signal import butter, sosfilt

from sfx import SFX

SR = 44100


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(f, d, bright=1.0):
    t = np.arange(int(d * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * k * t) * (bright / k) ** 1.2 for k in range(1, 6))
    return x * np.exp(-t * 9) * np.minimum(1, t / 0.004)


def pad(chord, d, cutoff=1600, level=0.05):
    t = np.arange(int(d * SR)) / SR
    x = sum(np.sin(2 * np.pi * hz(m + det) * t) for m in chord for det in (-0.1, 0.1))
    x = sosfilt(butter(2, cutoff, btype="low", fs=SR, output="sos"), x)
    return x * level * np.minimum(1, t / 0.6) * np.minimum(1, (d - t) / 0.6)


def place(buf, x, at):
    a = int(at * SR)
    if a >= len(buf):
        return
    b = min(len(buf), a + len(x))
    buf[a:b] += x[:b - a]


def bed(kind, d, rng):
    out = np.zeros(int(d * SR) + 1)
    if kind == "villain":
        t = np.arange(len(out)) / SR
        out += 0.05 * np.sin(2 * np.pi * 55 * t) * (0.8 + 0.2 * np.sin(2 * np.pi * t / 4))
        notes = [57, 60, 64, 63]   # an octave up from the first cut: phone speakers can play it
        for i, k in enumerate(np.arange(0, d, 0.8)):
            place(out, pluck(hz(notes[i % 4]), 0.7, 0.8) * 0.22, k)
            place(out, pluck(hz(notes[i % 4] - 12), 0.7, 0.6) * 0.18, k)
        place(out, pad([57, 60, 63], d, 900, 0.03), 0)
    elif kind == "sneaky":   # tiptoe: low-high staccato plucks, C minor pentatonic, 120 bpm
        seq = [48, 60, 51, 63, 53, 65, 55, 63]
        for i, k in enumerate(np.arange(0, d, 0.25)):
            if i % 8 in (3, 7) and rng.random() < 0.5:
                continue
            place(out, pluck(hz(seq[i % 8]), 0.18, 1.2) * (0.22 if seq[i % 8] < 56 else 0.12), k)
    elif kind == "bouncy":
        seq = [60, 64, 67, 64, 65, 69, 72, 69, 67, 71, 74, 71]
        for i, k in enumerate(np.arange(0, d, 0.27)):
            place(out, pluck(hz(seq[i % 12]), 0.25, 1.0) * 0.1, k)
            if i % 2 == 1:
                n = rng.standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / SR * 120) * 0.03
                place(out, n, k)
        for i, k in enumerate(np.arange(0, d, 1.08)):
            place(out, pluck(hz([48, 53, 55, 53][i % 4]), 0.9, 0.5) * 0.25, k)
    elif kind == "secret":   # music box: high soft plucks, a little slow
        seq = [76, 79, 83, 79, 81, 76, 72, 74]
        for i, k in enumerate(np.arange(0, d, 0.42)):
            place(out, pluck(hz(seq[i % 8]), 0.6, 1.6) * 0.06, k)
        place(out, pad([57, 60, 64], d, 1200, 0.025), 0)
    elif kind == "tense":
        for k in np.arange(0, d, 0.5):
            place(out, SFX["tick"]() * 0.35, k)
        for k in np.arange(0, d, 1.0):
            t = np.arange(int(0.3 * SR)) / SR
            place(out, np.sin(2 * np.pi * (50 + 30 * np.exp(-t * 25)) * t) * np.exp(-t * 12) * 0.25, k)
        place(out, pad([45, 46, 52], d, 700, 0.03), 0)
    elif kind == "drum":   # the vote: toms that build, a snare on the off-beat, a low pad under it (render review: endings sagged)
        for i, k in enumerate(np.arange(0, d, 0.45)):
            t = np.arange(int(0.25 * SR)) / SR
            f = 95 if i % 2 == 0 else 120
            grow = 0.6 + 0.6 * min(1.0, k / max(d, 1e-3))
            place(out, np.sin(2 * np.pi * f * t) * np.exp(-t * 14) * 0.45 * grow, k)
            if i % 2 == 1:
                L = int(0.12 * SR)
                place(out, rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 35) * 0.12 * grow, k)
        place(out, pad([45, 52, 57], d, 800, 0.05), 0)
    elif kind == "sad":
        place(out, pad([57, 60, 64], d, 1400, 0.06), 0)
    elif kind == "drama":
        place(out, pad([45, 48, 52, 57], d, 1200, 0.1), 0)
        t = np.arange(int(1.2 * SR)) / SR
        place(out, np.sin(2 * np.pi * (60 + 40 * np.exp(-t * 10)) * t) * np.exp(-t * 3) * 0.4, 0)
    elif kind == "soft":
        place(out, pad([60, 64, 67, 71], d, 1100, 0.04), 0)
    elif kind == "rise":
        pd = pad([57, 60, 64, 69], d, 2400, 0.06)
        t = np.arange(len(pd)) / SR
        place(out, pd * (0.6 + 0.6 * np.minimum(1, t / max(d, 1e-3))), 0)
        for i, k in enumerate(np.arange(0, d, 0.25)):
            place(out, pluck(hz([69, 72, 76, 81][i % 4]), 0.2, 1.2) * 0.08 * (0.5 + 0.5 * k / max(d, 1e-3)), k)
    return out


def make_score2(dur, speech, beds, sfx, drops=(), seed=1):
    n = int(dur * SR) + SR
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    # merge consecutive segments with the same bed so a pattern runs on through them
    merged = []
    for a, b, k in beds:
        if merged and merged[-1][2] == k and abs(merged[-1][1] - a) < 0.05:
            merged[-1] = (merged[-1][0], b, k)
        else:
            merged.append((a, b, k))
    fade = int(0.25 * SR)
    for a, b, k in merged:
        if not k or b - a < 0.1:
            continue
        x = bed(k, b - a + 0.3, rng)
        x[:fade] *= np.linspace(0, 1, fade)[:len(x[:fade])]
        x[-fade:] *= np.linspace(1, 0, fade)[-len(x[-fade:]):]
        place(out, x, a)
    # duck under speech (-11 dB), with 120 ms ramps
    g = np.ones(n)
    for s0, s1 in speech:
        g[int(max(0, s0 - 0.08) * SR):int((s1 + 0.1) * SR)] = 0.28
    k = int(0.12 * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    out *= g
    # silence before each hard moment
    cut = np.ones(n)
    for h in drops:
        cut[int(max(0, h - 1.1) * SR):int(max(0, h - 0.02) * SR)] = 0.0
    k2 = int(0.05 * SR)
    cut = np.convolve(cut, np.ones(k2) / k2, mode="same")
    out *= cut
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.45
    # the meme sound effects, on top
    for at, name, gain in sfx:
        if name in SFX:
            place(out, SFX[name]() * 0.55 * gain, at)
    out = out[:int(dur * SR)]
    f = int(1.0 * SR)
    out[-f:] *= np.linspace(1, 0, f)
    out = np.clip(out, -0.95, 0.95)
    return np.stack([out, out], 1).astype(np.float32)
