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

<!-- _paginate: false -->

<style scoped>
section { background: #1e1e1e; color: #d4d4d4; font-family: Consolas, "Cascadia Mono", monospace; }
h2 { color: #4ec9b0; font-family: Consolas, monospace; }
h2::before { content: "> "; color: #6a9955; }
a { color: #569cd6; }
pre { background: #111 !important; border: 1px solid #333; border-radius: 8px; font-size: 21px; line-height: 1.45; }
pre, pre code { color: #d4d4d4; }
footer { color: #555; }
.prompt { color: #6a9955; }
</style>

## open_source --repo

<span class="prompt">// everything is on GitHub: code, settings, commands, these slides</span>

**[github.com/DanTrisi/ECIU_Challenge_MASSMA](https://github.com/DanTrisi/ECIU_Challenge_MASSMA)**

```bash
$ git clone https://github.com/DanTrisi/ECIU_Challenge_MASSMA.git
$ tree -L 1
├── Arduino/        # sketch: 2 clamp sensors → JSON lines on USB at 100 Hz
├── Raspberry/      # MADS broker settings (mads.ini) + arduino.plugin
├── PC/             # runbook (commands) + Python scripts: live plot, analysis
├── Presentation/   # these slides (Marp Markdown), figures and photos
└── README.md       # how to rebuild the whole chain step by step
```

---

<!-- header: "I · Context & objectives" -->

## Context and goals

![bg right:25% contain](pictures/Piece%20machined.jpeg)

**Final aim of the challenge**: compare **waterjet cutting** and **CNC milling from the solid** for the same part, the **steering plate** of a tricycle
- Our group: waterjet cutting of the **two holes for the forks** (exp 1) and of the **contour** (exp 2)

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
- The **high-pressure pump** has its own supply: measured by hand with a clamp multimeter (fairly constant current) → <span class="todo">20 A (assumed)</span>
  - our setup might not have been able to measure it because of high startup currents
- Two recordings analysed: **holes** (exp 1, ≈ 9 min) and **contour** (exp 2, ≈ 21 min)

---

## Process parameters

| Parameter | Holes (exp 1) | Contour (exp 2) |
|---|---|---|
| Process | abrasive waterjet cutting | abrasive waterjet cutting |
| Pump pressure | <span class="todo">PRESSURE bar</span> | <span class="todo">PRESSURE bar</span> |
| Feed velocity | <span class="todo">FEED mm/min</span> | <span class="todo">FEED mm/min</span> |
| Fluid | <span class="todo">FLUID mm/min</span> | <span class="todo">FLUID mm/min</span> |
---

## Sensors on the machine

![bg right:42% fit](pictures/connections.jpeg)

- 2 × clamp sensor **SCT013-030** (30 A) in the electrical cabinet of the machine
- **Sensor 1 (current1) on L3**, **sensor 2 (current2) on L1**; L2 not measured
- One conductor per clamp 
- **Non-invasive: no wire disconnected, clamps opened and closed around the conductors**

---

## Where the sensors are – machine wiring diagram

![w:1080](pictures/mecajet_schematic_sensors_top.png)

<span class="small">MECAJET-V2 1021, folio 100 (400 V 3-phase + N, 6 kW, 9 A/phase). The clamps are on the horizontal lines, before the branch to the axis drive: **L3 also feeds other circuits (→ Q4)**, L1 and L2 only the axis drive → current1 (L3) is the larger one.</span>

---

## High-pressure pump – wiring diagram

![w:1080](pictures/pump_schematic_clamp_top.png)

<span class="small">MECAJET-V2 1021, folio 101 "Répartiteur 400 V surpresseur": separate 400 V 3-phase supply **without neutral**, 37 kW, 75 A/phase, feeding the HP motor (Q12 → drive VAR1) and the air/oil cooling (Q13). Measured by hand with a clamp multimeter on one phase before the branches → <span class="todo">20 A (assumed)</span>.</span>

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

## Sensor and board

![h:430](pictures/sct013.jpg) &nbsp;&nbsp;&nbsp; ![h:430](pictures/ac_current_click.webp)

<span class="small">Left: YHDC SCT013-030 split-core clamp (30 A / 1 V, 3.5 mm jack). Right: MikroE AC Current click (MIKROE-2523), the board that turns the clamp signal into a DC level on the AN pin.</span>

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

<span class="small">Full sketch: [github.com/DanTrisi/ECIU_Challenge_MASSMA/Arduino](https://github.com/DanTrisi/ECIU_Challenge_MASSMA/tree/main/Arduino) · upload it with the **Arduino IDE** (library ArduinoJson, board Arduino Uno)</span>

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

- **100 lines per second**, one JSON string per line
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
2. *Remote-SSH: Connect to Host…* 
3. *Open Folder* → `~/Desktop/group4/ECIU_Challenge/Raspberry`
4. The VS Code terminal runs **on the Pi**; files are edited directly there

```bash
ssh group4@192.168.1.123                      # same thing from a plain terminal
git clone https://github.com/DanTrisi/ECIU_Challenge_MASSMA.git ~/Desktop/group4/ECIU_Challenge
```

<span class="small">One git repository, one folder per device (Arduino, Raspberry, PC): the Pi uses the Raspberry folder.
(a simpler option could be to copy just the `mads.ini` inside the raspberry proper folder)</span>

---

## Installing MADS

Same version everywhere: **MADS v3.0.0** (v2 and v3 agents refuse each other).

```bash
# Raspberry Pi
mads -v                                      # check the version 3.0.0
sudo mads package -i arduino.plugin          # serial source plugin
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
 (so the settings) from the broker (`-s tcp://192.168.1.123:9092`).

> To change the database in which we are saving the data (for example for different experiments) just change the name `eciu_current_2` in the mads.ini `[logger]` section in `mads.ini` inside the Raspberry
---

## Running the chain

To have a terminal inside the Raspberry the best option is use VS-code in ssh.

```bash
# Raspberry Pi – terminal 1 (from the repo folder: the broker reads ./mads.ini)
cd ~/Desktop/group4/ECIU_Challenge/Raspberry && git pull && mads broker
# Raspberry Pi – terminal 2
mads source arduino.plugin
```

```powershell
# PC – check that data arrives (can be stopped if everything works)
mads echo -s tcp://192.168.1.123:9092 ac_current
# PC – terminal A: logger to MongoDB
mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092
# PC – terminal B: live view (optional, just for real time visualization)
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

<!-- _class: lead -->
<!-- _header: "" -->

# Holes machining

Experiment 1 – the two holes for the forks

---

<!-- header: "IV · Data analysis – holes machining" -->

## Current time histories and Filtering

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

![w:900](assets/exp2_integral.png)

$Q = \int_{t_s}^{t_e} I\,dt$ **only over the machining window** (71.9 → 600.8 s, $Q = 0$ at $t_s$), trapezoidal rule on `millis`.
Constant $V$ → $E = V \cdot Q$: the voltage is applied at the end, phase by phase.

---

<!-- _class: lead -->
<!-- _header: "" -->

# Contour machining

Experiment 2 – the contour of the plate

---

<!-- header: "V · Data analysis – contour machining" -->

## Current time histories and Filtering

![h:430](assets/exp3_smooth.png)

Same filter: **centred moving average over 1 s** (100 samples).

---

## Isolating the machining window

![w:930](assets/exp3_window.png)

The window **starts at the beginning of the recording** and **ends after the final high peak** (0 → 1244.9&nbsp;s).
⚠️ Unfortunately the data of the first seconds of machining were not recorded because of a misunderstanding with the technician at the machine.

---

## Integral of the current

![w:900](assets/exp3_integral.png)

$Q = \int_{t_s}^{t_e} I\,dt$ **only over the machining window** (0 → 1244.9 s), trapezoidal rule on `millis`.
Constant $V$ → $E = V \cdot Q$: the voltage is applied at the end, phase by phase.

---

<!-- _class: lead -->
<!-- _header: "" -->

# Pump power

---

<!-- header: "VI · Pump power" -->

## Power of the high-pressure pump

- Separate supply (folio 101): **3-phase 400 V without neutral**, 37 kW, 75 A/phase
- Current measured by hand with a clamp multimeter, fairly constant → <span class="todo">20 A (assumed)</span>
- Assumption: **balanced** load, same current on the 3 phases

Without neutral only the line-to-line voltage $V_{LL} = 400$ V is available:

$$S_{pump} = \sqrt3 \cdot V_{LL} \cdot I = \sqrt3 \cdot 400\,\text{V} \cdot 20\,\text{A} = 3 \cdot 230\,\text{V} \cdot 20\,\text{A} \approx 13.9\ \text{kVA}$$

$$P_{pump} = \cos\varphi_{pump} \cdot S_{pump} \qquad E_{pump} = S_{pump} \cdot t \ \text{[VAh]}$$

<span class="small">400 V with $\sqrt3$ = 230 V × 3 phases; 400 V × 20 A alone would be wrong. $\cos\varphi_{pump}$ unknown (the motor is driven by a drive) → results in VAh.</span>

---

<!-- _class: lead -->
<!-- _header: "" -->

# Energy

---

<!-- header: "VII · Energy" -->

## Energy of the machine: formulas and assumptions

Unbalanced load → **phase by phase** (star, $V_{LN} = 230$ V):

$$P_{machine} = V_{LN}\,(I_{L1}\cos\varphi_1 + I_{L2}\cos\varphi_2 + I_{L3}\cos\varphi_3) \qquad E = \int P\,dt = V_{LN}\cos\varphi\,(Q_{L1}+Q_{L2}+Q_{L3})$$

<span class="small">$I_{L3}$ = current1, $I_{L1}$ = current2, $I_{L2}$ not measured.</span>

**Assumptions**
1. Constant voltage $V_{LN} = 230$ V on every phase
2. Same power factor $\cos\varphi$ on the 3 phases (unknown → results in **VAh**, $E = \cos\varphi \cdot S$)
3. **L2 not measured**: the unbalance comes from the extra loads on L3 (→ Q4); L1 and L2 feed only the axis drive → $I_{L2} = I_{L1}$

$$S_{total} = S_{machine} + S_{pump} = 230\,\text{V} \cdot (Q_{L1}+Q_{L2}+Q_{L3}) + 13.9\,\text{kVA} \cdot t$$

---

## Energy KPIs – whole process

KPI = *Key Performance Indicator*: a number that sums up the process and can be compared (here: with milling)

| | Holes (exp 1) | Contour (exp 2) | **Total process** |
|---|---|---|---|
| Machining window | 528.9 s | 1244.9 s | **1773.8 s ≈ 29.6 min** |
| $Q_{L3}$ / $Q_{L1}$ ($Q_{L2} = Q_{L1}$) | 744 / 37 A·s | 1729 / 62 A·s | 2473 / 98 A·s |
| $S_{machine} = 230\,\text{V} \cdot \Sigma Q$ | 52.3 VAh | 118.3 VAh | **170.6 VAh** |
| $S_{pump} = 13.9\,\text{kVA} \cdot t$ (<span class="todo">20 A (assumed)</span>) | 2.04 kVAh | 4.79 kVAh | **6.83 kVAh** |
| $S_{total}$ | 2.09 kVAh | 4.91 kVAh | **7.00 kVAh** (pump ≈ 98 %) |

<span class="small">Apparent energy (VAh); active energy $E = \cos\varphi \cdot S$ needs an assumed $\cos\varphi$.</span>

---

<!-- _class: lead -->
<!-- _header: "" -->

# Conclusion

---

<!-- header: "VIII · Conclusion" -->

## Key result

<style scoped>
.key { background: #e8f1fa; border-left: 10px solid #1f6fb2; padding: 18px 28px; font-size: 30px; margin: 10px 0 22px; }
</style>

<div class="key">

The power absorbed by the machine is **almost constant** and is dominated by the **high-pressure pump** (≈ 98 %).

→ The energy of a waterjet process can be estimated **reliably** as

$$E \approx P \cdot t_{machining} \qquad P \approx 13.9\ \text{kVA (pump)} + 0.35\ \text{kVA (machine)} \approx 14.2\ \text{kVA}$$

</div>

| | Machine (mean) | Pump | $14.2\ \text{kVA} \cdot t$ | From the integral |
|---|---|---|---|---|
| Holes (528.9 s) | 0.36 kVA | 13.9 kVA | 2.09 kVAh | 2.09 kVAh |
| Contour (1244.9 s) | 0.34 kVA | 13.9 kVA | 4.91 kVAh | 4.91 kVAh |

<span class="small">Apparent power and energy. Pump current <span class="todo">20 A (assumed)</span>, constant as read on the clamp multimeter: the estimate holds as long as this stays true.</span>

---

## Conclusions and next steps

**Works:** 2 channels at 100 Hz, Arduino → Pi → PC → MongoDB, live dashboard, replay

**Limits**
- 2 of 3 phases measured, no voltage or cos φ measurement
- The pump is measured by hand, not logged
- ADC step of ~69 mA


---

## Possible improvements

**Calibration of the sensors**
- Now: **static calibration with a single point** (one load, one clamp ammeter reading)
  → one factor, 0.04651 V/A, offset assumed zero
- Better: a **variable load** (e.g. a set of resistive loads or a load bank) and the
  clamp ammeter as reference → acquire **several points** over the range
- **Fit** the curve $I_{ref} = a \cdot V_{AN} + b$ (least squares) for each channel:
  gives gain, offset, linearity check and an uncertainty on the measured current

---

<!-- _class: lead -->
<!-- _header: "" -->

# Thank you

Questions?

<span class="small">Code, settings and slides: [github.com/DanTrisi/ECIU_Challenge_MASSMA](https://github.com/DanTrisi/ECIU_Challenge_MASSMA)</span>
