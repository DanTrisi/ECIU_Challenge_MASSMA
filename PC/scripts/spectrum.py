"""Spectrum of the logged AC current: FFT amplitude and power spectral density.

Reads the whole `ac_current` collection logged by the MADS MongoDB logger,
uses the Arduino `millis` as the time base (one sample every 10 ms = 100 Hz)
and plots, on log-log axes:
  1. the single-sided FFT amplitude spectrum |X(f)| [A]
  2. the power spectral density [A^2/Hz]: periodogram of the whole signal and
     Welch estimate (averaged segments, smoother)

Run from the PC folder:
    .venv\\Scripts\\python.exe scripts\\spectrum.py
Options:
    --db eciu_current --collection ac_current   source of the data
    --session N        which recording session (millis restarts at every
                       Arduino reset); default: the longest one
    --nperseg 4096     Welch segment length [samples]
    --save spectrum.png   save the figure instead of only showing it
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
from pymongo import MongoClient
from scipy import signal


def load(uri, db, collection, field="current"):
    """millis [ms] and current [A] of all documents, in logging order."""
    docs = MongoClient(uri)[db][collection].find(
        {"message.millis": {"$exists": True}, f"message.{field}": {"$exists": True}},
        {"_id": 0, "message.millis": 1, f"message.{field}": 1},
    ).sort("_id", 1)
    data = np.array([(d["message"]["millis"], d["message"][field]) for d in docs], float)
    if data.size == 0:
        raise SystemExit(f"no documents with millis/current in {db}.{collection}")
    return data[:, 0], data[:, 1]


def sessions(millis):
    """Split where millis goes backwards (Arduino reset) -> list of index slices."""
    cuts = np.flatnonzero(np.diff(millis) < 0) + 1
    edges = np.concatenate(([0], cuts, [len(millis)]))
    return [slice(a, b) for a, b in zip(edges[:-1], edges[1:])]


def uniform(millis, current, fs):
    """Resample on a uniform grid at fs (fills the rare gaps by interpolation)."""
    t = (millis - millis[0]) / 1000.0
    t_u = np.arange(0.0, t[-1], 1.0 / fs)
    return t_u, np.interp(t_u, t, current)


def main():
    ap = argparse.ArgumentParser(description="FFT and PSD of the logged AC current")
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="eciu_current")
    ap.add_argument("--collection", default="ac_current")
    ap.add_argument("--field", default="current", help="message field to analyse (e.g. current1)")
    ap.add_argument("--fs", type=float, default=100.0, help="sampling rate [Hz]")
    ap.add_argument("--session", type=int, default=None, help="session index (default: longest)")
    ap.add_argument("--nperseg", type=int, default=4096, help="Welch segment length")
    ap.add_argument("--save", default="", help="save the figure to this file")
    args = ap.parse_args()

    millis, current = load(args.uri, args.db, args.collection, args.field)
    parts = sessions(millis)
    for i, s in enumerate(parts):
        print(f"session {i}: {s.stop - s.start} samples, {(millis[s][-1] - millis[s][0]) / 1000:.1f} s")
    k = args.session if args.session is not None else max(range(len(parts)), key=lambda i: parts[i].stop - parts[i].start)
    s = parts[k]
    m, x = millis[s], current[s]
    dt = np.diff(m)
    print(f"using session {k}: {len(x)} samples, dt median {np.median(dt):.1f} ms, "
          f"max {dt.max():.0f} ms, gaps > 15 ms: {(dt > 15).sum()}")

    t, x = uniform(m, x, args.fs)
    n = len(x)
    mean = x.mean()  # DC component, kept in the signal

    # 1. single-sided amplitude spectrum of the full signal (mean included),
    #    scaled so a sine of amplitude A gives A and the DC bin gives the mean
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, d=1.0 / args.fs)
    amp = np.abs(X) / n
    amp[1:-1] *= 2

    # 2. power spectral density, one-sided [A^2/Hz], mean included (no detrend)
    f_p, p_per = signal.periodogram(x, fs=args.fs, detrend=False, window="boxcar")
    f_w, p_wel = signal.welch(x, fs=args.fs, detrend=False, window="hann",
                              nperseg=min(args.nperseg, n))
    # Parseval check: the integral of the periodogram is the mean power of the
    # signal, mean^2 + variance (the f = 0 bin holds the mean^2 part).
    print(f"mean (DC) {mean:.4f} A, std {x.std():.4f} A, mean power <x^2> {np.mean(x**2):.3e} A^2, "
          f"periodogram integral {np.sum(p_per) * (f_p[1] - f_p[0]):.3e} A^2")
    print(f"DC bin: FFT amplitude {amp[0]:.4f} A (= mean); "
          "f = 0 is not drawn on the log axes")

    fig, ax = plt.subplots(3, 1, figsize=(10, 11))
    ax[0].plot(t, x, lw=0.6)
    ax[0].set(title=f"Current, session {k} ({n} samples at {args.fs:g} Hz)",
              xlabel="time [s]", ylabel="current [A]")
    ax[0].grid(alpha=0.3)

    ax[1].loglog(f[1:], amp[1:], lw=0.7)
    ax[1].set(title=f"FFT amplitude spectrum, single-sided (DC = {mean:.3f} A at f = 0, not drawn)",
              xlabel="frequency [Hz]", ylabel="|X(f)| [A]")
    ax[1].grid(which="both", alpha=0.3)

    ax[2].loglog(f_p[1:], p_per[1:], lw=0.5, alpha=0.5, label="periodogram (whole signal)")
    ax[2].loglog(f_w[1:], p_wel[1:], lw=1.5, label=f"Welch, nperseg = {min(args.nperseg, n)}")
    ax[2].set(title="Power spectral density", xlabel="frequency [Hz]", ylabel="PSD [A²/Hz]")
    ax[2].grid(which="both", alpha=0.3)
    ax[2].legend()

    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
        print(f"saved {args.save}")
    plt.show()


if __name__ == "__main__":
    main()
