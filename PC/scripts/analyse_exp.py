"""Smoothing, machining window and integral of the current of one experiment.

Steps
  1. load current1/current2 from MongoDB, time base from the Arduino `millis`
  2. smooth each channel with a centred moving average (window --smooth s)
  3. find the machining window on the smoothed total current (current1 + current2):
       - base level  = median of the signal
       - high level  = base + --peak-frac x (max - base)
       - first / last sample above the high level = first / last high peak
       - start = walk BACK from the first peak until the signal is again within
         --margin A of the base; end = walk FORWARD from the last peak likewise
       - with --from-start the window starts at the first sample (recording
         started after the machining had begun, e.g. exp3_1158)
  4. integrate the current with the trapezoidal rule: Q = integral of I dt [A s].
     With a constant voltage V, energy E = V x Q [J] (here only as a
     single-phase estimate, V = --voltage).

Run from the PC folder:
    .venv\\Scripts\\python.exe scripts\\analyse_exp.py --db eciu_current_2 --collection exp2_1108
Options: --smooth 1.0  --peak-frac 0.5  --margin 0.1  --voltage 230
         --out ..\\Presentation\\assets\\exp2   (prefix of the 3 figures)  --no-show
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
from pymongo import MongoClient
from scipy.integrate import cumulative_trapezoid


def load(uri, db, collection):
    docs = MongoClient(uri)[db][collection].find(
        {"message.current1": {"$exists": True}},
        {"_id": 0, "message.millis": 1, "message.current1": 1, "message.current2": 1},
    ).sort("message.timestamp", 1)
    a = np.array([(d["message"]["millis"], d["message"]["current1"], d["message"].get("current2", 0.0))
                  for d in docs], float)
    if a.size == 0:
        raise SystemExit(f"no documents in {db}.{collection}")
    t = (a[:, 0] - a[0, 0]) / 1000.0
    return t, a[:, 1], a[:, 2]


def moving_average(x, n):
    """Centred moving average over n samples; at the edges the mean of the available samples."""
    k = np.ones(n)
    return np.convolve(x, k, "same") / np.convolve(np.ones_like(x), k, "same")


def machining_window(x, peak_frac, margin, from_start=False):
    base = np.median(x)
    high = base + peak_frac * (x.max() - base)
    above = np.flatnonzero(x > high)
    first, last = above[0], above[-1]
    near_base = np.abs(x - base) <= margin
    before = np.flatnonzero(near_base[:first])
    after = np.flatnonzero(near_base[last:])
    start = 0 if from_start or not before.size else before[-1]
    end = last + after[0] if after.size else len(x) - 1
    return start, end, first, last, base, high


def main():
    ap = argparse.ArgumentParser(description="Smoothing, machining window and integral of the current")
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="eciu_current_2")
    ap.add_argument("--collection", default="exp2_1108")
    ap.add_argument("--smooth", type=float, default=1.0, help="moving-average window [s]")
    ap.add_argument("--peak-frac", type=float, default=0.5, help="high level = base + frac x (max - base)")
    ap.add_argument("--margin", type=float, default=0.1, help="'back to base' tolerance [A]")
    ap.add_argument("--from-start", action="store_true", help="window starts at the first sample")
    ap.add_argument("--voltage", type=float, default=230.0, help="constant voltage for E = V x Q [V]")
    ap.add_argument("--out", default="", help="prefix of the saved figures (e.g. ..\\Presentation\\assets\\exp2)")
    ap.add_argument("--no-show", action="store_true")
    args = ap.parse_args()

    t, i1, i2 = load(args.uri, args.db, args.collection)
    fs = 1.0 / np.median(np.diff(t))
    n = max(1, int(round(args.smooth * fs)))
    s1, s2 = moving_average(i1, n), moving_average(i2, n)
    tot = s1 + s2

    start, end, first, last, base, high = machining_window(tot, args.peak_frac, args.margin, args.from_start)
    ts, te = t[start], t[end]

    q1 = cumulative_trapezoid(s1, t, initial=0)
    q2 = cumulative_trapezoid(s2, t, initial=0)
    qt = q1 + q2

    def seg(q, a, b):
        return q[b] - q[a]

    dur = te - ts
    print(f"{len(t)} samples, {t[-1]:.1f} s, smoothing {args.smooth:g} s ({n} samples)")
    print(f"base {base:.3f} A, high level {high:.3f} A, first peak {t[first]:.1f} s, last peak {t[last]:.1f} s")
    print(f"machining window {ts:.1f} -> {te:.1f} s ({dur:.1f} s)")
    rows = [("current1", q1), ("current2", q2), ("total", qt)]
    for name, q in rows:
        qw = seg(q, start, end)
        print(f"{name:9s}: Q whole {q[-1]:8.1f} A s | window {qw:8.1f} A s, mean {qw / dur:.3f} A, "
              f"E = {args.voltage:g} V x Q = {args.voltage * qw / 3600:.2f} Wh")

    span = dict(color="tab:green", alpha=0.12, label="machining window")
    figs = []

    # 1. raw vs smoothed
    fig, ax = plt.subplots(2, 1, figsize=(12, 6.5), sharex=True)
    for a, raw, sm, name, c in ((ax[0], i1, s1, "current1", "tab:blue"), (ax[1], i2, s2, "current2", "tab:orange")):
        a.plot(t, raw, lw=0.4, color=c, alpha=0.35, label="raw (100 Hz)")
        a.plot(t, sm, lw=1.4, color="k", label=f"moving average {args.smooth:g} s")
        a.set_ylabel(f"{name} [A]")
        a.grid(alpha=0.3)
        a.legend(loc="upper center")
    ax[1].set_xlabel("time [s]")
    fig.suptitle(f"{args.collection}: raw and smoothed current")
    fig.tight_layout()
    figs.append(("smooth", fig))

    # 2. machining window
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.axvspan(ts, te, **span)
    ax.plot(t, tot, lw=1.2, color="k", label="current1 + current2 (smoothed)")
    ax.axhline(base, color="tab:blue", ls="--", lw=1, label=f"base (median) {base:.2f} A")
    ax.axhline(high, color="tab:red", ls="--", lw=1, label=f"high level {high:.2f} A")
    ax.axhspan(base - args.margin, base + args.margin, color="tab:blue", alpha=0.08)
    ax.plot([t[first], t[last]], [tot[first], tot[last]], "rv", ms=9, label="first / last high peak")
    for x, txt in ((ts, f"start {ts:.1f} s"), (te, f"end {te:.1f} s")):
        ax.axvline(x, color="tab:green", lw=1.5)
        ax.text(x, ax.get_ylim()[1], txt, ha="center", va="bottom", color="tab:green")
    ax.set(xlabel="time [s]", ylabel="current [A]")
    ax.set_title(f"machining window: {dur:.1f} s", pad=18)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper center", fontsize=9, ncol=2)
    fig.tight_layout()
    figs.append(("window", fig))

    # 3. integral, only over the machining window (Q = 0 at the window start)
    w = slice(start, end + 1)
    tw = t[w]
    qw1 = q1[w] - q1[start]
    qw2 = q2[w] - q2[start]
    qmach = qw1 + 2 * qw2  # L3 + L1 + L2, with the assumption I_L2 = I_L1
    fig, ax = plt.subplots(figsize=(12, 4.8))
    for q, name, c in ((qw1, "current1 (L3)", "tab:blue"), (qw2, "current2 (L1)", "tab:orange"),
                       (qmach, "machine: L3 + L1 + L2 (L2 = L1)", "k")):
        ax.plot(tw, q, lw=1.5, color=c, label=f"{name}: {q[-1]:.0f} A s")
    ax.set(xlabel="time [s]", ylabel="Q = ∫ I dt [A s]", xlim=(ts, te),
           title=f"integral of the current over the machining window only ({ts:.1f} → {te:.1f} s)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    ax2 = ax.secondary_yaxis("right", functions=(lambda q: q * args.voltage / 3600, lambda e: e * 3600 / args.voltage))
    ax2.set_ylabel(f"S = {args.voltage:g} V · Q [VAh]")
    fig.tight_layout()
    figs.append(("integral", fig))

    if args.out:
        for name, f in figs:
            f.savefig(f"{args.out}_{name}.png", dpi=150)
            print(f"saved {args.out}_{name}.png")
    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    main()
