"""SOURCE agent (test only): publishes fake Arduino messages on `ac_current`.

Lets you test the PC side (current_sink, logger) without the Raspberry Pi and
the Arduino. Same fields as the real Arduino sketch ({"millis", "current"}),
one message every 10 ms (100 Hz).
Standalone MADS agent written with `mads_agent.py` (ships with MADS):

    .venv\\Scripts\\python.exe scripts\\fake_current_source.py

It reuses the [arduino] section of mads.ini (pub_topic = "ac_current").
The current is a slow sine wave (period 20 s) between ~2 and ~8 A plus noise.
Stop with Ctrl-C.
"""

import argparse
import math
import os
import random
import subprocess
import sys
import time

sys.path.append(os.path.join(subprocess.check_output(["mads", "-p"], text=True).strip(), "python"))
from mads_agent import Agent, EventType  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="MADS test source: fake AC current")
    ap.add_argument("-n", "--name", default="arduino", help="agent name = mads.ini section")
    ap.add_argument("-s", "--settings", default="tcp://localhost:9092", help="broker settings URI")
    ap.add_argument("-p", "--period", type=float, default=10, help="period [ms] (default 10 = 100 Hz)")
    args = ap.parse_args()

    agent = Agent(args.name, args.settings)
    agent.set_settings_timeout(5000)
    if agent.init() != 0 or agent.connect() != 0:
        sys.exit(f"[fake_current_source] {agent.last_error()}")
    agent.register_event(EventType.STARTUP)
    print(f"[fake_current_source] publishing on {agent.pub_topic()} every {args.period:g} ms", flush=True)

    period = args.period / 1000
    t0 = time.monotonic()
    next_t = t0
    try:
        while agent.running:
            t = time.monotonic() - t0
            current = max(0.0, 5.0 + 3.0 * math.sin(2 * math.pi * t / 20.0) + random.gauss(0, 0.1))
            # same fields as the Arduino: time of the sample and current
            agent.publish({"millis": int(t * 1000), "current": round(current, 3)})
            # absolute schedule (next += period): no accumulated delay
            next_t += period
            time.sleep(max(0.0, next_t - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        agent.register_event(EventType.SHUTDOWN)
        agent.disconnect()


if __name__ == "__main__":
    main()
