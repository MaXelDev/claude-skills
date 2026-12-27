# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "soundfile"]
# ///
"""Fabrique les bruitages et un fond musical discret, libres de droits.   Usage : uv run sons.py <moteur/public/sons>"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HZ = 48000
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(HZ * d)) / HZ


def filtre(x, coupe):
    """Passe-bas à un pôle ; coupe = Hz, fixe ou variable."""
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(coupe, x.shape) / HZ)
    y, v = np.empty_like(x), 0.0
    for i in range(len(x)):
        v += a[i] * (x[i] - v)
        y[i] = v
    return y


def souffle(d=0.42):
    x = t(d)
    cloche = np.sin(np.pi * (x / d) ** 0.7) ** 2
    b = rng.normal(size=len(x))
    return (filtre(b, 400 + 5200 * cloche) - filtre(b, 250)) * cloche


def pop():
    x = t(0.11)
    return np.sin(2 * np.pi * np.cumsum(420 + 520 * np.exp(-x * 55)) / HZ) * np.exp(-x * 42)


def clic():
    x = t(0.05)
    return (rng.normal(size=len(x)) * np.exp(-x * 420) + 0.6 * np.sin(2 * np.pi * 1900 * x) * np.exp(-x * 190)) * 0.7


def impact():
    x = t(0.9)
    return np.sin(2 * np.pi * np.cumsum(44 + 95 * np.exp(-x * 22)) / HZ) * np.exp(-x * 5.5) + 0.25 * filtre(rng.normal(size=len(x)), 900) * np.exp(-x * 30)


def eveil():
    x = t(1.4)
    return sum(np.sin(2 * np.pi * f * x) * np.exp(-np.maximum(0, x - i * 0.07) * 3.2) * (x > i * 0.07) for i, f in enumerate((523.25, 783.99, 1046.5, 1567.98))) / 4


def fond(bpm=104, mesures=8):
    """Nappe et pulsation douce ; se répète sans coupure."""
    temps = 60 / bpm
    n = int(HZ * temps * 4 * mesures)
    y, x = np.zeros(n), np.arange(n) / HZ
    accords = [(110, 164.81, 261.63, 329.63), (87.31, 130.81, 220, 329.63), (130.81, 196, 261.63, 392), (98, 146.83, 246.94, 293.66)]
    dm = temps * 8
    for i in range(mesures // 2):
        loc = (x - i * dm) % (n / HZ)
        env = np.clip(loc / 0.5, 0, 1) * np.clip((dm + 0.5 - loc) / 0.5, 0, 1)
        y += env * sum(np.sin(2 * np.pi * f * x + k) + 0.35 * np.sin(2 * np.pi * f * 2.003 * x) for k, f in enumerate(accords[i % 4])) * 0.05
    for b in range(mesures * 8):
        d = int(b * temps / 2 * HZ)
        x2 = t(0.22)
        note = accords[(b // 16) % 4][(b * 3) % 4] * 4
        coup = 0.05 * np.sin(2 * np.pi * note * x2) * np.exp(-x2 * 17)
        if b % 2 == 0:
            coup = coup + 0.24 * np.sin(2 * np.pi * np.cumsum(46 + 70 * np.exp(-x2 * 40)) / HZ) * np.exp(-x2 * 15)
        y[(d + np.arange(len(x2))) % n] += coup
    return y


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sortie = Path(sys.argv[1])
    sortie.mkdir(parents=True, exist_ok=True)
    for f in (souffle, pop, clic, impact, eveil, fond):
        y = f()
        sf.write(sortie / f"{f.__name__}.wav", 0.8 * y / np.abs(y).max(), HZ, subtype="PCM_16")
        print(f.__name__, f"{len(y) / HZ:.1f} s")
