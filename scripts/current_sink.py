"""SINK: live plot of the AC current in Rerun.

Run (from the PC folder, the one that contains .venv and scripts/):
    mads python -n current_sink -m current_sink -s tcp://192.168.1.123:9092

One time-series plot, moving window of `plot_window` seconds:
  /current/measured     current of each message [A RMS]          (topic ac_current)
  /current/moving_mean  mean over the last `mean_window` seconds  [A]
  /current/mean         mean since the sink started               [A]

The time axis is the MADS `timestamp` of each message (set by the publisher,
i.e. the Raspberry Pi clock), not the Arduino `millis`.

Section [current_sink] in the BROKER's mads.ini (on the Raspberry Pi):
  sub_topic   = ["ac_current"]
  rerun_venv  = ".venv"   venv holding rerun-sdk (same version as the viewer),
                          relative to the cwd
  plot_window = 60        width of the time window shown in the plot [s]
  mean_window = 10        width of the moving average [s]
  output      = ""        "" -> spawn the viewer; "file.rrd" -> save to file instead

Why rerun_venv instead of the agent's own `venv` key: `mads python` adds a venv
at the END of sys.path, so packages of its own interpreter win over the venv
ones. Here the venv's site-packages (and the folders its .pth files add, e.g.
site-packages\\rerun_sdk) go FIRST, before importing rerun.
Do not call rr.flush() here: inside `mads python` it hangs.
"""

import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

mads.agent_type = "sink"

rr = None  # rerun module, imported in setup() after fixing sys.path

# RGB colours accepted by Rerun
BLUE, ORANGE, GREEN = [30, 110, 255], [255, 140, 0], [0, 170, 0]

# entity path -> (legend name, colour, line width)
SERIES = {
    "/current/measured": ("current", BLUE, 1.5),
    "/current/moving_mean": ("moving mean", ORANGE, 2.5),
    "/current/mean": ("mean since start", GREEN, 2.5),
}


def _import_rerun(venv):
    """Import rerun from `venv`, putting its site-packages first in sys.path."""
    import site

    root = Path(venv).resolve()
    candidates = [root / "Lib" / "site-packages"]  # Windows layout
    candidates += sorted(root.glob("lib/python3*/site-packages"))  # Linux/macOS
    site_dir = next((c for c in candidates if c.is_dir()), None)
    if site_dir is None:
        raise FileNotFoundError(f"rerun_venv: no site-packages in {root} (cwd {Path.cwd()})")
    # addsitedir also runs the .pth files; then move what it added to the FRONT
    before = list(sys.path)
    site.addsitedir(str(site_dir))
    added = [p for p in sys.path if p not in before]
    sys.path[:] = added + before
    import rerun

    exe = root / ("Scripts/rerun.exe" if sys.platform == "win32" else "bin/rerun")
    return rerun, exe


def _blueprint(plot_window, mean_window):
    import rerun.blueprint as rrb

    moving = rrb.TimeRange(
        start=rrb.TimeRangeBoundary.cursor_relative(seconds=-plot_window),
        end=rrb.TimeRangeBoundary.cursor_relative(seconds=0.0),
    )
    plot = rrb.TimeSeriesView(
        name=f"AC current [A RMS] (moving mean over {mean_window:g} s)",
        origin="/current",
        time_ranges=rrb.VisibleTimeRange("time", start=moving.start, end=moving.end),
        axis_x=rrb.TimeAxis(view_range=moving),
        plot_legend=rrb.PlotLegend(corner="LeftTop"),
    )
    return rrb.Blueprint(plot, collapse_panels=True)


def _message_time(d):
    """MADS timestamp of the message in seconds since the epoch.

    MADS writes it as {"$date": "2026-12-01T10:51:52.634+0100"}. Falls back to
    the PC clock if the field is missing or not parsable.
    """
    try:
        text = d["timestamp"]["$date"]
        try:
            return datetime.fromisoformat(text).timestamp()
        except ValueError:
            return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()
    except (KeyError, TypeError, ValueError):
        return time.time()


# MADS function called once, after mads.params is filled
def setup():
    global rr
    p = mads.params
    rr, viewer = _import_rerun(p.get("rerun_venv", ".venv"))

    s = mads.state
    s["mean_window"] = float(p.get("mean_window", 10))
    s["window"] = deque()  # (time [s], current [A]) inside the moving window
    s["window_sum"] = 0.0
    s["n"] = 0  # messages since start
    s["sum"] = 0.0  # sum of the currents since start
    blueprint = _blueprint(float(p.get("plot_window", 60)), s["mean_window"])

    rr.init("ECIU current sink")
    output = p.get("output", "")
    if output:
        rr.save(output, default_blueprint=blueprint)
    else:
        exe = str(viewer) if viewer.is_file() else None  # else `rerun` on PATH
        rr.spawn(executable_path=exe, default_blueprint=blueprint)
        # the viewer remembers the last layout per application id and prefers
        # it to default_blueprint: force ours to be the active one
        rr.send_blueprint(blueprint, make_active=True, make_default=True)
    # names and colours of the plotted series, once
    for path, (name, color, width) in SERIES.items():
        rr.log(path, rr.SeriesLines(names=name, colors=color, widths=width), static=True)
    print(
        f"[current_sink] rerun-sdk {rr.__version__}, Python {sys.version.split()[0]}, "
        f"{'saving to ' + output if output else 'viewer spawned'}",
        flush=True,
    )


# MADS function called for every message received on sub_topic
def deal_with_data():
    if rr is None:
        return
    d = mads.data
    try:
        current = float(d["current"])
    except (KeyError, TypeError, ValueError):
        return  # message without a numeric "current" field
    t = _message_time(d)

    s = mads.state
    # mean since start
    s["n"] += 1
    s["sum"] += current
    # moving mean over the last mean_window seconds (by message time)
    win = s["window"]
    win.append((t, current))
    s["window_sum"] += current
    while win and t - win[0][0] > s["mean_window"]:
        s["window_sum"] -= win.popleft()[1]

    rr.set_time("time", timestamp=t)
    rr.log("/current/measured", rr.Scalars(current))
    rr.log("/current/moving_mean", rr.Scalars(s["window_sum"] / len(win)))
    rr.log("/current/mean", rr.Scalars(s["sum"] / s["n"]))

    if s["n"] % 600 == 0:  # status line about once a minute at 10 Hz (no rr.flush(): it hangs)
        print(
            f"[current_sink] {s['n']} messages, last {current:.2f} A, "
            f"mean {s['sum'] / s['n']:.2f} A",
            flush=True,
        )
