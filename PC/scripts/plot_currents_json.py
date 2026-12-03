"""Plot the time history of current1 and current2 from a MongoDB JSON export.

Input: a JSON array exported from the `ac_current` collection (Compass "Export
Data" or `mongoexport --jsonArray`), documents like
    {"timestamp": {"$date": ...}, "message": {"millis": ..., "current1": ...,
     "current2": ..., "voltage1": ..., "voltage2": ..., "timestamp": {"$date": ...}}}

Time axis: Arduino `millis` (precise sample spacing), shown in seconds from the
first sample; the title gives the wall-clock start/end from `message.timestamp`.
If `millis` restarts (Arduino reset), the MADS timestamp is used instead.

Run from the PC folder:
    .venv\\Scripts\\python.exe scripts\\plot_currents_json.py "C:\\Users\\DANIELE\\Documents\\holes operations.json"
Options: --save file.png (default: <json name>.png next to the JSON), --no-show
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def iso_to_dt(value):
    """{'$date': '...Z'}, an ISO string or a pymongo datetime (naive UTC) -> aware datetime."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = value["$date"] if isinstance(value, dict) else value
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def main():
    ap = argparse.ArgumentParser(description="Plot current1/current2 time history from a JSON export or MongoDB")
    ap.add_argument("json_file", nargs="?", help="JSON array exported from MongoDB")
    ap.add_argument("--db", default="", help="read from MongoDB instead: database name")
    ap.add_argument("--collection", default="ac_current", help="collection (with --db)")
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--save", default="", help="output image (default: next to the JSON / <collection>.png)")
    ap.add_argument("--no-show", action="store_true", help="only save, do not open a window")
    args = ap.parse_args()

    if args.db:
        from pymongo import MongoClient
        path = Path(f"{args.db}.{args.collection}.json")  # only used for the title / default name
        docs = list(MongoClient(args.uri)[args.db][args.collection].find({}, {"_id": 0, "message": 1}))
    elif args.json_file:
        path = Path(args.json_file)
        docs = json.loads(path.read_text(encoding="utf-8"))
    else:
        raise SystemExit("give a JSON file or --db DB [--collection C]")
    rows = [d["message"] for d in docs if "message" in d and "current1" in d["message"]]
    if not rows:
        raise SystemExit("no documents with message.current1")

    millis = np.array([r["millis"] for r in rows], float)
    i1 = np.array([r["current1"] for r in rows], float)
    i2 = np.array([r.get("current2", np.nan) for r in rows], float)
    stamps = [iso_to_dt(r["timestamp"]) for r in rows]

    # order by MADS timestamp (an export is not guaranteed to be sorted)
    order = np.argsort([s.timestamp() for s in stamps])
    millis, i1, i2 = millis[order], i1[order], i2[order]
    stamps = [stamps[k] for k in order]

    if np.all(np.diff(millis) >= 0):
        t = (millis - millis[0]) / 1000.0
        t_label = "time from start [s] (Arduino millis)"
        dt = np.diff(millis)
    else:  # Arduino reset inside the file
        t0 = stamps[0].timestamp()
        t = np.array([s.timestamp() - t0 for s in stamps])
        t_label = "time from start [s] (MADS timestamp, millis restarted)"
        dt = np.diff(t) * 1000.0
    fs = 1000.0 / np.median(dt)

    print(f"{len(rows)} samples, {t[-1]:.1f} s, median dt {np.median(dt):.1f} ms (~{fs:.0f} Hz), "
          f"gaps > 1.5 dt: {(dt > 1.5 * np.median(dt)).sum()}")
    for name, x in (("current1", i1), ("current2", i2)):
        print(f"{name}: mean {np.nanmean(x):.3f} A, min {np.nanmin(x):.3f}, max {np.nanmax(x):.3f} A")

    start = stamps[0].astimezone().strftime("%Y-%m-%d %H:%M:%S")
    end = stamps[-1].astimezone().strftime("%H:%M:%S")
    fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for a, x, name, color in ((ax[0], i1, "current1", "tab:blue"), (ax[1], i2, "current2", "tab:orange")):
        a.plot(t, x, lw=0.6, color=color)
        a.set_ylabel(f"{name} [A]")
        a.set_title(f"{name}: mean {np.nanmean(x):.3f} A, max {np.nanmax(x):.3f} A")
        a.grid(alpha=0.3)
    ax[1].set_xlabel(t_label)
    fig.suptitle(f"{path.stem} – {start} → {end} (local time), {len(rows)} samples at ~{fs:.0f} Hz")
    fig.tight_layout()

    out = Path(args.save) if args.save else path.with_suffix(".png")
    fig.savefig(out, dpi=150)
    print(f"saved {out}")
    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    main()
