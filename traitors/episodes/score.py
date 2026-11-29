# AI Traitors: the episode score, made here from simple synthesis (no recorded or copyrighted music): a low drone, a slow
# minor string pad, a heartbeat pulse, and a low hit with a short swell on each host moment (murder, banishment, role
# reveal, the draw). It ducks under the spoken lines (CLAUDE.md: audible but 8-12 dB under the voice, louder in gaps).
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
CHORDS = [(57, 60, 64), (53, 57, 60), (50, 53, 57), (52, 56, 59)]   # A minor, F, D minor, E (MIDI)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def make_score(dur, speech, hits, seed=1, drops=(), ticks=(), night=(), stings=(), lift=None):
    """drops: times of the hard hits (murder, banishment, reveal); the music cuts out for about a second before each.
    ticks: a short clock tick as each vote is shown. night: (start, end) spans in the tower, scored lower and darker.
    stings: a high, bright chord on top of the hit (the role reveal). lift: the end card's time; the music builds over
    the 12 s before it and stays up to the end (render review: the last quarter was the quietest)."""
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
        if a - sw > 0 and not any(abs(h - d) < 0.05 for d in drops):
            nz = rng.standard_normal(sw) * np.linspace(0, 1, sw) ** 2
            out[a - sw:a] += 0.12 * sosfilt(butter(2, [300, 3000], btype="band", fs=SR, output="sos"), nz)
        L = int(1.6 * SR)
        if a + L < n:
            tt = np.arange(L) / SR
            out[a:a + L] += 0.5 * np.sin(2 * np.pi * (42 + 60 * np.exp(-tt * 12)) * tt) * np.exp(-tt * 3.2)
    # the tower: the pad drops out and a lower, slower drone with a tremolo takes over
    for a0, a1 in night:
        a, b = int(a0 * SR), min(n, int(a1 * SR))
        if b <= a:
            continue
        tt = np.arange(b - a) / SR
        env = np.minimum(1, tt / 0.6) * np.minimum(1, (a1 - a0 - tt) / 0.6)
        low = sum(np.sin(2 * np.pi * 41.2 * k * tt) / k for k in range(1, 6)) * (0.7 + 0.3 * np.sin(2 * np.pi * 5.5 * tt))
        out[a:b] = out[a:b] * (1 - 0.6 * env) + 0.12 * env * low
    # vote ticks: a dry wooden click
    for h in ticks:
        a = int(h * SR); L = int(0.05 * SR)
        if a + L < n:
            tt = np.arange(L) / SR
            out[a:a + L] += 0.35 * np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 140)
    # stings: a bright A minor chord over the reveal hit
    for h in stings:
        a = int(h * SR); L = int(2.2 * SR)
        if a + L < n:
            tt = np.arange(L) / SR
            for m in (69, 72, 76, 81):
                out[a:a + L] += 0.06 * np.sin(2 * np.pi * hz(m) * tt) * np.exp(-tt * 1.6) * np.minimum(1, tt / 0.01)
    # silence before each hard hit: the music cuts to nothing about a second before (the swell is kept short)
    cut = np.ones(n)
    for h in drops:
        a, b = int(max(0, h - 1.1) * SR), int(max(0, h - 0.02) * SR)
        cut[a:b] = 0.0
    k2 = int(0.05 * SR)
    cut = np.convolve(cut, np.ones(k2) / k2, mode="same")
    for h in drops:   # put the boom back after the silence
        a = int(h * SR); L = int(1.6 * SR)
        if a + L < n:
            cut[a:a + L] = 1.0
    out = out * cut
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
    # the lift into the end card (after the level is set, so the rest of the score keeps its level): pad and drone grow, a rising pulse joins
    if lift is not None:
        a = int(max(0, lift - 12) * SR)
        ramp = np.ones(len(out))
        ramp[a:] = 1 + 0.8 * np.minimum(1, (np.arange(len(out) - a) / SR) / 12.0)
        out[:len(ramp)] *= ramp[:len(out)]
        for k in np.arange(max(0, lift - 12), dur, 0.25):
            if any(d - 1.15 <= k <= d for d in drops):
                continue   # keep the silent beat silent
            b0 = int(k * SR); L = int(0.08 * SR)
            if b0 + L < len(out):
                tt = np.arange(L) / SR
                out[b0:b0 + L] += 0.05 * min(1, (k - lift + 12) / 12) * np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 40)
    out = np.clip(out, -0.95, 0.95)
    return np.stack([out, out], 1).astype(np.float32)
