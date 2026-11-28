# AI Traitors: the episode score, made here from simple synthesis (no recorded or copyrighted music): a low drone, a slow
# minor string pad, a heartbeat pulse, and a low hit with a short swell on each host moment (murder, banishment, role
# reveal, the draw). It ducks under the spoken lines (CLAUDE.md: audible but 8-12 dB under the voice, louder in gaps).
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
CHORDS = [(57, 60, 64), (53, 57, 60), (50, 53, 57), (52, 56, 59)]   # A minor, F, D minor, E (MIDI)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def make_score(dur, speech, hits, seed=1):
    n = int(dur * SR) + SR
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    # drone: two low saws, slowly breathing
    for f0, g in ((55.0, 0.10), (82.4, 0.06)):
        saw = sum(np.sin(2 * np.pi * f0 * k * t + rng.uniform(0, 6)) / k for k in range(1, 8))
        out += g * saw * (0.75 + 0.25 * np.sin(2 * np.pi * t / 9.0))
    out = sosfilt(butter(2, 400, btype="low", fs=SR, output="sos"), out)
    # pad: a minor chord progression, 8 s per chord, soft attack
    pad = np.zeros(n)
    for i, start in enumerate(np.arange(0, dur + 8, 8.0)):
        a, b = int(start * SR), min(n, int((start + 8.5) * SR))
        if a >= n:
            break
        tt = np.arange(b - a) / SR
        env = np.minimum(1, tt / 1.5) * np.minimum(1, (8.5 - tt) / 1.0)
        for m in CHORDS[i % 4]:
            for det in (-0.12, 0.12):
                pad[a:b] += 0.022 * env * np.sin(2 * np.pi * hz(m + det) * tt)
    out += sosfilt(butter(2, 2200, btype="low", fs=SR, output="sos"), pad)
    # heartbeat: a soft double thump at 70 bpm
    beat = 60 / 70
    for k in np.arange(0, dur, beat):
        for off, g in ((0, 0.22), (0.18, 0.14)):
            a = int((k + off) * SR)
            L = int(0.16 * SR)
            if a + L >= n:
                continue
            tt = np.arange(L) / SR
            out[a:a + L] += g * np.sin(2 * np.pi * (48 + 30 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 22)
    # hits: a short noise swell into a low boom
    for h in hits:
        a = int(h * SR)
        sw = int(0.8 * SR)
        if a - sw > 0:
            nz = rng.standard_normal(sw) * np.linspace(0, 1, sw) ** 2
            out[a - sw:a] += 0.12 * sosfilt(butter(2, [300, 3000], btype="band", fs=SR, output="sos"), nz)
        L = int(1.6 * SR)
        if a + L < n:
            tt = np.arange(L) / SR
            out[a:a + L] += 0.5 * np.sin(2 * np.pi * (42 + 60 * np.exp(-tt * 12)) * tt) * np.exp(-tt * 3.2)
    # duck under speech (-11 dB), with 120 ms ramps
    g = np.ones(n)
    for s0, s1 in speech:
        g[int(max(0, s0 - 0.08) * SR):int((s1 + 0.1) * SR)] = 0.28
    k = int(0.12 * SR)
    g = np.convolve(g, np.ones(k) / k, mode="same")
    out = out[:int(dur * SR)] * g[:int(dur * SR)]
    fade = int(1.0 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.5
    return np.stack([out, out], 1).astype(np.float32)
