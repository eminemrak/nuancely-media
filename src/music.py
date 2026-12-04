"""Original soft lo-fi background loop for Nuancely reels (procedurally generated, no samples).
Usage: python3 music.py OUT.wav DURATION [SEED]
"""
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def lowpass(x, cutoff):
    b, a = butter(2, cutoff / (SR / 2))
    return lfilter(b, a, x)


def pluck(freq, dur, rng, decay=0.996):
    """Karplus-Strong plucked string."""
    n = int(SR * dur)
    period = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, period)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % period]
        buf[i % period] = decay * 0.5 * (buf[i % period] + buf[(i + 1) % period])
    return out


def pad(freqs, dur):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.12):
            s += np.sin(2 * np.pi * (f * (1 + det / 100)) * t)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    return lowpass(s * env / (2 * len(freqs)), 1800)


def kick(dur=0.35):
    t = np.arange(int(SR * dur)) / SR
    f = 50 + 70 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def hat(rng, dur=0.05):
    t = np.arange(int(SR * dur)) / SR
    n = rng.uniform(-1, 1, len(t))
    n = n - lowpass(n, 6000)
    return n * np.exp(-t * 80)


def make(duration, seed=7, bpm=88):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    total = int(SR * (duration + 1))
    mix = np.zeros(total)

    def add(sig, start, gain):
        i = int(start * SR)
        j = min(total, i + len(sig))
        if i < total:
            mix[i:j] += sig[: j - i] * gain

    # Fmaj7 - Em7 - Dm7 - Cmaj7 (warm, calm)
    prog = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]
    bar = 4 * beat
    t0, k = 0.0, 0
    while t0 < duration + bar:
        ch = prog[k % 4]
        add(pad([midi(n) for n in ch], bar + 0.5), t0, 0.22)
        add(np.sin(2 * np.pi * midi(ch[0] - 12) * np.arange(int(SR * bar)) / SR)
            * np.exp(-np.arange(int(SR * bar)) / SR * 1.2), t0, 0.18)
        arp = [ch[0] + 12, ch[2] + 12, ch[1] + 12, ch[3] + 12, ch[2] + 12, ch[1] + 24, ch[3] + 12, ch[2] + 12]
        for i, n in enumerate(arp):
            add(pluck(midi(n), beat * 1.5, rng), t0 + i * beat / 2, 0.16 if i % 2 == 0 else 0.10)
        for b in range(4):
            if b in (0, 2):
                add(kick(), t0 + b * beat, 0.35)
            add(hat(rng), t0 + b * beat + beat / 2, 0.05)
        t0 += bar
        k += 1

    mix = mix[: int(SR * duration)]
    # gentle fade in/out
    n = len(mix); t = np.arange(n) / SR
    mix *= np.minimum(1, t / 0.15) * np.minimum(1, (duration - t) / 0.6)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.5  # peak about -6 dBFS
    st = np.stack([mix, mix], axis=1)
    return (st * 32767).astype(np.int16)


if __name__ == "__main__":
    out, dur = sys.argv[1], float(sys.argv[2])
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    wavfile.write(out, SR, make(dur, seed))
