"""SINK agent: live plot of the AC current in Rerun.

Standalone MADS agent written with the Python wrapper `mads_agent.py` that
ships with MADS (it loads the MADS core library, so it always matches the
installed MADS version). Run it with the Python of the PC venv, which holds
rerun-sdk:

    .venv\\Scripts\\python.exe scripts\\current_sink.py -s tcp://192.168.1.123:9092

Stop with Ctrl-C.

One time-series plot, moving window of `plot_window` seconds:
  /current/measured     current of each message [A RMS]          (topic ac_current)
  /current/moving_mean  mean over the last `mean_window` seconds  [A]
  /current/mean         mean since the sink started               [A]

The time axis is the MADS `timestamp` of each message (set by the publisher,
i.e. the Raspberry Pi clock), not the Arduino `millis`.

Section [current_sink] in the BROKER's mads.ini (on the Raspberry Pi):
  sub_topic   = ["ac_current"]
  plot_window = 60        width of the time window shown in the plot [s]
  mean_window = 10        width of the moving average [s]
  output      = ""        "" -> spawn the viewer; "file.rrd" -> save to file instead
"""

import argparse
import os
import subprocess
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import rerun as rr
import rerun.blueprint as rrb

# mads_agent.py lives in $(mads -p)/python
sys.path.append(os.path.join(subprocess.check_output(["mads", "-p"], text=True).strip(), "python"))
from mads_agent import Agent, EventType, MessageType, mads_version  # noqa: E402

# RGB colours accepted by Rerun
BLUE, ORANGE, GREEN = [30, 110, 255], [255, 140, 0], [0, 170, 0]

# entity path -> (legend name, colour, line width)
SERIES = {
    "/current/measured": ("current", BLUE, 1.5),
    "/current/moving_mean": ("moving mean", ORANGE, 2.5),
    "/current/mean": ("mean since start", GREEN, 2.5),
}


def blueprint(plot_window, mean_window):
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


def message_time(d):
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


class CurrentPlot:
    """Running statistics of the current and logging to Rerun."""

    def __init__(self, mean_window):
        self.mean_window = mean_window
        self.window = deque()  # (time [s], current [A]) inside the moving window
        self.window_sum = 0.0
        self.n = 0  # messages since start
        self.sum = 0.0  # sum of the currents since start
        self.last_status = time.monotonic()
        self.n_status = 0

    def add(self, d):
        try:
            current = float(d["current"])
        except (KeyError, TypeError, ValueError):
            return  # message without a numeric "current" field
        t = message_time(d)
        # mean since start
        self.n += 1
        self.sum += current
        # moving mean over the last mean_window seconds (by message time)
        self.window.append((t, current))
        self.window_sum += current
        while self.window and t - self.window[0][0] > self.mean_window:
            self.window_sum -= self.window.popleft()[1]

        rr.set_time("time", timestamp=t)
        rr.log("/current/measured", rr.Scalars(current))
        rr.log("/current/moving_mean", rr.Scalars(self.window_sum / len(self.window)))
        rr.log("/current/mean", rr.Scalars(self.sum / self.n))

        now = time.monotonic()
        if now - self.last_status >= 10:  # status line every 10 s, with the received rate
            rate = (self.n - self.n_status) / (now - self.last_status)
            print(f"[current_sink] {self.n} messages, {rate:.1f} Hz, last {current:.3f} A, "
                  f"mean {self.sum / self.n:.3f} A", flush=True)
            self.last_status, self.n_status = now, self.n


def main():
    ap = argparse.ArgumentParser(description="MADS sink: AC current in Rerun")
    ap.add_argument("-n", "--name", default="current_sink", help="agent name = mads.ini section")
    ap.add_argument("-s", "--settings", default="tcp://localhost:9092", help="broker settings URI")
    args = ap.parse_args()

    agent = Agent(args.name, args.settings)
    agent.set_settings_timeout(5000)
    if agent.init() != 0:
        sys.exit(f"[current_sink] init failed: {agent.last_error()}")
    settings = agent.settings()
    p = settings.get(args.name, settings)  # own section (whole file or section only)

    plot = CurrentPlot(float(p.get("mean_window", 10)))
    bp = blueprint(float(p.get("plot_window", 60)), plot.mean_window)
    rr.init("ECIU current sink")
    output = p.get("output", "")
    if output:
        rr.save(output, default_blueprint=bp)
    else:
        exe = Path(sys.prefix) / ("Scripts/rerun.exe" if os.name == "nt" else "bin/rerun")
        rr.spawn(executable_path=str(exe) if exe.is_file() else None, default_blueprint=bp)
        # the viewer remembers the last layout per application id: force ours
        rr.send_blueprint(bp, make_active=True, make_default=True)
    for path, (name, color, width) in SERIES.items():
        rr.log(path, rr.SeriesLines(names=name, colors=color, widths=width), static=True)

    if agent.connect() != 0:
        sys.exit(f"[current_sink] connect failed: {agent.last_error()}")
    agent.register_event(EventType.STARTUP)
    agent.set_receive_timeout(500)  # ms, so that Ctrl-C is seen promptly
    print(f"[current_sink] MADS {mads_version()}, rerun-sdk {rr.__version__}, "
          f"subscribed to {agent.sub_topics()}, "
          f"{'saving to ' + output if output else 'viewer spawned'}", flush=True)

    try:
        while agent.running:
            if agent.receive() == MessageType.JSON:
                topic, data = agent.last_message()
                if topic != "control":
                    plot.add(data)
    except KeyboardInterrupt:
        pass
    finally:
        agent.register_event(EventType.SHUTDOWN)
        agent.disconnect()
        print(f"[current_sink] stopped after {plot.n} messages", flush=True)


if __name__ == "__main__":
    main()
