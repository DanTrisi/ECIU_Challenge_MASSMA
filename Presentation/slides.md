---
marp: true
theme: default
size: 16:9
paginate: true
title: ECIU Challenge – Low-cost current monitoring with MADS
footer: "ECIU Challenge · MASSMA · 2026"
style: |
  section { font-family: "Segoe UI", Arial, sans-serif; font-size: 26px; padding: 50px 60px; }
  h1 { color: #1f6fb2; font-size: 40px; }
  h2 { color: #1f6fb2; font-size: 34px; margin-bottom: 10px; }
  header { color: #888; font-size: 18px; }
  footer { color: #aaa; font-size: 16px; }
  pre { font-size: 17px; line-height: 1.3; }
  code { font-family: Consolas, monospace; }
  table { font-size: 21px; }
  .small { font-size: 20px; color: #555; }
  .todo { color: #d00000; font-weight: bold; }
  section.lead { text-align: center; justify-content: center; }
  section.lead h1 { font-size: 52px; }
---

<!-- _class: lead -->
<!-- _paginate: false -->

# Low-cost current monitoring of a machine tool with MADS

Arduino · Raspberry Pi · MADS v3 · MongoDB

Maroun Abou-Rizk · Johny Alhaddad · Félix Barré · Syed Wajahat Hussain Shah · Daniele Trisotto

MASSMA – ECIU Challenge · December 2026

---

<!-- header: "I · Context & objectives" -->

## Context and goals

![bg right:25% contain](pictures/Piece%20machined.jpeg)

**Final aim of the challenge**: compare **waterjet cutting** and **CNC milling from the solid** for the same part, the **steering plate** of a tricycle
- Our group: machining of the **two holes for the forks**

**Goals**
1. Measure the current of the machine with clamp sensors
2. **100 Hz** acquisition on an Arduino
3. Real-time distribution with **MADS v3** (broker on a Raspberry Pi)
4. Storage in **MongoDB**, analysis and **energy KPIs**
5. Document every step so that **the measurement can be easily reproduced**

---

## Measured machine and experiment

![bg right:36% fit](pictures/mecajet.png)

- **Machine de découpe MECAJET-V2** (waterjet cutting): 3-phase supply of the machine (axis movements, controls, screen)
- The **high-pressure pump** has its own supply: measured by hand with a clamp multimeter (fairly constant current) → <span class="todo">CURRENT_PUMP</span>
  - our setup might not have been able to measure it
- **Experiment 2**: 02/12/2026, 11:08 → 11:19 (10 min)
  - 58 158 samples at 100 Hz, no gaps

---

## Sensors on the machine

![bg right:42% fit](pictures/connections.jpeg)

- 2 × clamp sensor **SCT013-030** (30 A) in the electrical cabinet of the machine
- On **2 of the 3 phases** of the machine supply, at the output of the main switch
- One conductor per clamp (around a whole cable the currents cancel out)
- Non-invasive: no wire disconnected, clamps opened and closed around the conductors

---

<!-- header: "II · Acquisition – Arduino" -->

## Hardware

![bg right:52% fit](assets/wiring.png)

- Arduino Uno R3
- 2 × MikroE **AC Current click**
- 2 × YHDC **SCT013-030** (30 A / 1 V) → **A0**, **A1**
- **3.3 V** on AREF (external reference)
- USB to the Raspberry Pi 4

**Calibration**: an external load measured at the same time by the click and by
an **external clamp ammeter** → calibration factor
**0.04651 V/A**, used in the Arduino code

---

## Arduino code

<style scoped>pre { font-size: 14px; } section { padding-top: 35px; }</style>

```cpp
const float sensitivity = 0.04651;             // V per A, from our calibration
const unsigned long periodUs = 10000;          // 10 ms -> 100 Hz

void setup() {
  analogReference(EXTERNAL);                   // 3.3 V on AREF
  analogRead(sensorPin0);                      // discard first reading
  Serial.begin(115200);                        // same as MADS arduino.plugin
}

void loop() {
  unsigned long start = micros();
  unsigned long t = millis();                  // time of the sample
  int s1 = analogRead(A0), s2 = analogRead(A1);
  float v1 = s1 / 1024.0 * 3.3, v2 = s2 / 1024.0 * 3.3;   // volts on AN
  StaticJsonDocument<64> doc;
  doc["millis"]   = t;                         // NOT "timestamp": reserved by MADS
  doc["current1"] = serialized(String(v1 / sensitivity, 3));
  doc["voltage1"] = serialized(String(v1, 3));
  doc["current2"] = serialized(String(v2 / sensitivity, 3));
  doc["voltage2"] = serialized(String(v2, 3));
  serializeJson(doc, Serial); Serial.println();          // one JSON line
  unsigned long elapsed = micros() - start;
  if (elapsed < periodUs) delayMicroseconds(periodUs - elapsed);
}
```

<span class="small">Full sketch: [github.com/DanTrisi/ECIU_Challenge/Arduino](https://github.com/DanTrisi/ECIU_Challenge/tree/main/Arduino) · upload it with the **Arduino IDE** (library ArduinoJson, board Arduino Uno)</span>

---

## Message Arduino → Raspberry Pi (USB serial)

```text
{"millis":251100,"current1":1.594,"voltage1":0.074,"current2":0.069,"voltage2":0.003}\r\n
```

| Field | Meaning |
|---|---|
| `millis` | ms since the Arduino started (time of the sample) |
| `current1`, `current2` | current [A RMS], channel 1 (A0) / channel 2 (A1) |
| `voltage1`, `voltage2` | voltage on the AN pin of each click [V] |

- **100 lines per second**, one JSON document per line
- `millis` gives the exact time of every sample

---

<!-- header: "III · Network & MADS" -->

## Network

![bg right:30% fit](pictures/connections2.jpeg)

![w:820](assets/network.png)

<span class="small">Right: Raspberry Pi (white case), Ethernet cable to the PC, Arduino with the two clicks on the breadboard.</span>

---

## Ethernet link with fixed IP addresses

Direct Ethernet cable PC ↔ Raspberry Pi, no router.

> ⚠️ **Both Ethernet ports must have a static IP address** on the same subnet:
> **PC 192.168.1.10**, **Raspberry Pi 192.168.1.123** (mask 255.255.255.0).
> Without it the PC cannot reach the broker. On the PC the address can be lost
> when the adapter is reset: check it before every test.

<span class="small">The Pi keeps its Wi-Fi for Internet (packages, NTP). SD card prepared with Raspberry Pi Imager: hostname `mads-pi-gr3`, user `group4`, SSH enabled.</span>

---

## Working on the Pi from VS Code (Remote-SSH)

No keyboard or screen on the Pi: everything from the PC.

1. VS Code extension **Remote - SSH**
2. `F1` → *Remote-SSH: Connect to Host…* → `group4@192.168.1.123`
3. *Open Folder* → `~/Desktop/group4/ECIU_Challenge/Raspberry`
4. The VS Code terminal runs **on the Pi**; files are edited directly there

```bash
ssh group4@192.168.1.123                      # same thing from a plain terminal
git clone https://github.com/DanTrisi/ECIU_Challenge.git ~/Desktop/group4/ECIU_Challenge
```

<span class="small">One git repository, one folder per device (Arduino, Raspberry, PC): the Pi uses the Raspberry folder.</span>

---

## Installing MADS

Same version everywhere: **MADS v3.0.0** (v2 and v3 agents refuse each other).

```bash
# Raspberry Pi
mads -v                                      # 3.0.0
sudo mads package -i arduino.plugin          # serial source plugin
sudo usermod -aG dialout $USER               # access to the serial port (log in again)
ls /dev/ttyACM* /dev/ttyUSB*                 # Arduino port -> [arduino] port in mads.ini
mads ini --check mads.ini                    # validate the settings file
```

```powershell
# PC – PowerShell as administrator
mads -v                                      # 3.0.0
mads package -i mongodb.plugin               # logger (+ replay.plugin)
```

<span class="small">MongoDB Community Server installed on the PC as a Windows service (127.0.0.1:27017).</span>

---

## Configuration – `mads.ini` on the broker

```ini
[arduino]
pub_topic = "ac_current"
port = "/dev/ttyACM0"
baudrate = 115200          # = Serial.begin() in the sketch
# no `period`: free run, one message per Arduino line

[logger]
mongo_uri = "mongodb://localhost:27017"   # resolved on the PC
mongo_db = "eciu_current_2"
sub_topic = ["ac_current"]
```

The file exists **only on the Pi**: every agent, also on the PC, receives its
section from the broker (`-s tcp://192.168.1.123:9092`).

---

## Running the chain

```bash
# Raspberry Pi – terminal 1 (from the repo folder: the broker reads ./mads.ini)
cd ~/Desktop/group4/ECIU_Challenge/Raspberry && git pull && mads broker
# Raspberry Pi – terminal 2
mads source arduino.plugin
```

```powershell
# PC – check that data arrives
mads echo -s tcp://192.168.1.123:9092 ac_current
# PC – terminal A: logger to MongoDB
mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092
# PC – terminal B: live view
mads dashboard -s tcp://192.168.1.123:9092
```

Stop: `Ctrl+C` in every terminal (broker: `Q`), in reverse order.

---

## Message between MADS agents (topic `ac_current`)

```text
frame 0   "ac_current"                                   topic
frame 1   MADS header (12 B, starts with "MADS")         payload type: JSON, not compressed
frame 2   {"agent_id":"","current1":1.594,"current2":0.069,"hostname":"mads-pi-gr3",
           "millis":251100,"timecode":40195.04,
           "timestamp":{"$date":"2026-12-02T10:09:55.079Z"},
           "voltage1":0.074,"voltage2":0.003}
```

Added by MADS **only if missing**:

| Field | Meaning |
|---|---|
| `timestamp` | publisher clock (Raspberry Pi), UTC |
| `timecode` | time code at 25 fps |
| `hostname`, `agent_id` | who published the message |

→ this is why the Arduino sends `millis` and not `timestamp`

---

## MongoDB logger – stored document

```js
{
  _id: ObjectId('6b0fee75d28edf7f0c02b708'),
  timestamp: ISODate('2026-12-02T10:09:57.087Z'),      // received by the logger (PC)
  message: {
    current1: 1.594, voltage1: 0.074,
    current2: 0.069, voltage2: 0.003,
    millis: 251100,
    hostname: 'mads-pi-gr3', agent_id: '', timecode: 40195.04,
    timestamp: ISODate('2026-12-02T10:09:55.079Z')     // published by the Pi
  }
}
```

- One document per message, one collection per topic (`ac_current`), 360 000 documents per hour
- The two timestamps differ by **~2 s** → PC and Pi clocks are not synchronised (NTP needed)

```powershell
mongodump --db eciu_current_2 --archive=eciu_current_2.gz --gzip      # share the data
```

---

<!-- header: "IV · Data analysis – experiment 2" -->

## From the database to the dataset

- Three recordings in one database → separated by time gaps and `millis` restarts
- **`exp2_1108`**: 58 158 samples, 615 s, no gaps
- Time base from `millis`

```python
from pymongo import MongoClient
db = MongoClient()["eciu_current_2"]
docs = db.exp2_1108.find({}, {"_id": 0, "message": 1}).sort("message.timestamp", 1)
```

```powershell
# PC folder – raw plots, smoothing + window + integral, spectrum of experiment 2
.venv\Scripts\python.exe scripts\plot_currents_json.py --db eciu_current_2 --collection exp2_1108
.venv\Scripts\python.exe scripts\analyse_exp.py --db eciu_current_2 --collection exp2_1108
.venv\Scripts\python.exe scripts\spectrum.py --db eciu_current_2 --collection exp2_1108 --field current1
```

---

## Current time histories

![h:470](assets/exp2_currents.png)

<span class="small">Base load ~1.4 A; two events at ~75 s and ~595 s up to 2.6 A (channel 2 up to 1.2 A).</span>

---

## Smoothing

![h:430](assets/exp2_smooth.png)

**Centred moving average over 1 s** (100 samples): removes the ADC steps
(±1 step = 69 mA) and keeps the shape of the events.

---

## Isolating the machining window

![w:1050](assets/exp2_window.png)

On the smoothed total current (current1 + current2): **base** = median,
**high level** = base + 50 % of (max − base) → first and last **high peak**,
then walk back / forward until the signal is again within ±0.1 A of the base.

---

## Integral of the current

![w:1000](assets/exp2_integral.png)

$Q = \int I\,dt$ (trapezoidal rule, time from `millis`). With a constant
voltage $V$: $E = V \cdot Q$, so the voltage can be applied at the end
(phase by phase, see the next slides).

---

## Spectrum

![bg right:50% 92%](assets/exp2_spectrum.png)

Channel 1, whole experiment

- Mean (DC) 1.387 A, std 0.124 A
- Energy concentrated **below ~1 Hz** (the click averages the signal, τ = 1 s)
- Floor set by the ADC quantisation
- ✍ comment on the peaks

---

<!-- header: "V · Results & conclusions" -->

## Three-phase energy: formulas and assumptions

Unbalanced load → **phase by phase** (star, $V_{LN} = 230$ V, $V_{LL} = 400$ V):

$$P_{machine} = V_{LN}\,(I_1\cos\varphi_1 + I_2\cos\varphi_2 + I_3\cos\varphi_3) \qquad E = \int P\,dt = V_{LN}\cos\varphi\,(Q_1+Q_2+Q_3)$$

**Assumptions**
1. Constant voltage $V_{LN} = 230$ V on every phase
2. Same power factor $\cos\varphi$ on the 3 phases (unknown → results in **VAh**, $E = \cos\varphi \cdot S$)
3. **Phase 3 not measured**: the unbalance comes from single-phase loads (controls, screen) on phase 1, so phase 3 carries only the 3-phase part → $I_3 = I_2$
4. Pump: balanced 3-phase, constant current → $P_{pump} = \sqrt3 \cdot 400\,\text{V} \cdot$ <span class="todo">CURRENT_PUMP</span> $\cdot \cos\varphi_{pump}$, $E_{pump} = P_{pump} \cdot t$

$$E_{total} = E_{machine} + E_{pump}$$

---

## Energy KPIs – two fork holes (experiment 2)

KPI = *Key Performance Indicator*: a number that sums up the process and can be compared (here: with milling)

| | Whole recording | Machining window |
|---|---|---|
| Duration | 615 s | **529 s** (71.9 → 600.8 s) |
| $Q_1$ / $Q_2$ | 854 / 41 A·s | 744 / 37 A·s |
| $Q_3$ ($= Q_2$, assumption) | 41 A·s | 37 A·s |
| $S_{machine} = 230\,\text{V} \cdot \Sigma Q$ | 59.8 VAh | **52.3 VAh** |
| $E_{pump}$ | <span class="todo">CURRENT_PUMP</span> | <span class="todo">CURRENT_PUMP</span> |
| $E_{total}$ for the 2 holes | ✍ | ✍ |

<span class="small">Other KPIs: mean power in the window, energy per hole, share of the idle (base) load.</span>

---

## Comparison with previous projects

| | Previous years | This project |
|---|---|---|
| Sampling | 1 Hz or less, irregular | 100 Hz, scheduled on `micros()` |
| Conversion | DFRobot formula (×0.707 / 2) | calibration with a load and a clamp ammeter |
| Channels | 1 | 2 phases of 3 + pump by hand |
| MADS | v2 | v3: broker, plugins, logger, replay |
| Reproducibility | partial | code, commands and settings in one git repository |

---

## Conclusions and next steps

**Works:** 2 channels at 100 Hz, Arduino → Pi → PC → MongoDB, live dashboard, replay

**Limits**
- 2 of 3 phases measured, no voltage or cos φ measurement
- The pump is measured by hand, not logged
- The click gives a half-wave mean, not a true RMS
- ADC step of ~69 mA

**Next steps**
- True-RMS / the click's MCP3201 ADC, voltage measurement
- NTP on PC and Pi, markers for the start/end of each test

---

<!-- _class: lead -->
<!-- _header: "" -->

# Thank you

Questions?

<span class="small">Code, settings and data: [github.com/DanTrisi/ECIU_Challenge](https://github.com/DanTrisi/ECIU_Challenge)</span>
