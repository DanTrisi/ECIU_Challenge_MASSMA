"""SOURCE (test only): publishes fake Arduino messages on `ac_current`.

Lets you test the PC side (current_sink, logger) without the Raspberry Pi and
the Arduino. Same fields as the real Arduino sketch.

Run (from the PC folder):
    mads python -n arduino -m fake_current_source -p 100

It reuses the [arduino] section of mads.ini (pub_topic = "ac_current").
The current is a slow sine wave (period 20 s) between ~2 and ~8 A plus noise.
"""

import json
import math
import random
import time

mads.agent_type = "source"

SENSITIVITY = 0.0945  # AN volts per amp, as in the Arduino sketch
V_REF = 3.3


def setup():
    mads.state["t0"] = time.time()


def get_output():
    t = time.time() - mads.state["t0"]
    current = max(0.0, 5.0 + 3.0 * math.sin(2 * math.pi * t / 20.0) + random.gauss(0, 0.1))
    voltage = current * SENSITIVITY
    return json.dumps(
        {
            "millis": int(t * 1000),
            "sensorValue": round(voltage / V_REF * 1024),
            "voltage": voltage,
            "current": current,
        }
    )
