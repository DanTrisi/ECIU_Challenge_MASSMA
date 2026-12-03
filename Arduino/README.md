# Arduino – AC current measurement with JSON output

The Arduino measures AC current on **two channels**, each made of a YHDC
current transformer plugged into its own MikroElektronika **AC Current click**
powered at **3.3 V**:

| Channel | Sensor | Board | Arduino pin |
|---|---|---|---|
| 1 | **SCT013-030** (30 A / 1 V, class 1) | AC Current click 1 | **A0** |
| 2 | **SCT013-030** (30 A / 1 V, class 1) | AC Current click 2 | **A1** |

We take only each click's **analog output (AN pin)** and do the ADC on the
Arduino. It samples both channels at **100 Hz** and sends one JSON line per
sample over serial (**115200 baud**):

```
{"millis":123450,"current1":1.386,"voltage1":0.064,"current2":0.069,"voltage2":0.003}
```

| Field | Meaning |
|---|---|
| `millis` | time of the sample, ms since the board started |
| `current1`, `current2` | measured current (A RMS), 3 decimals (1 mA) |
| `voltage1`, `voltage2` | voltage on the AN pin of click 1 / click 2 (V) |

Both channels use the same sensor, so the sketch converts both with the same
calibrated `sensitivity` (0.04651 V/A, see *Calibration* below).

> [!WARNING]
> ## ⚠️ The real sampling rate is ~94.5 Hz, not 100 Hz
> With two channels each JSON line is **~85 bytes**: at 100 lines/s that is
> 8.5 kB/s, **~74 % of the 115200 baud link**, and a line is **longer than the
> 64-byte serial transmit buffer**. `Serial.print` therefore blocks until there
> is room in the buffer, some loops last **11–12 ms instead of 10 ms**, and the
> measured mean interval is **10.6 ms (~94.5 Hz)** (median still 10 ms;
> experiments of 02/12/2026, no gaps).
>
> - Always use **`millis`** (time of each sample) as the time base, never
>   "sample index × 10 ms".
> - To get a true 100 Hz: raise the baud rate (e.g. 230400 or 500000, in the
>   sketch **and** in `[arduino] baudrate` of `mads.ini`), shorten the
>   message (fewer decimals, drop `voltage1`/`voltage2`), or send one line every
>   N samples.

**Timing.** Each `loop()` takes `micros()` at the start, reads the ADC and
prints the line, then waits with `delayMicroseconds()` for the rest of the
10 ms period (`periodUs = 10000`). When the loop itself takes longer than
10 ms (serial blocking, see the warning above) there is no wait, and that
period is longer. `millis` is the time of each sample, so the real interval
between samples is always known.

In the project, the Arduino is connected by USB to the Raspberry Pi, where the
MADS `arduino.plugin` reads these lines and publishes them on the topic
`ac_current` (see the `Raspberry` folder).

> The time field is called `millis` on purpose: MADS adds its own `timestamp`
> (`{"$date": …}`) to every message **only if the message does not already
> have a `timestamp` key**. A `timestamp` from the Arduino would hide it.

## How it works

### The AC Current click front end (schematic v100)
```
SCT013 ──► R1/R2 divider ──► OP1B ×8.5 ──► R5·C3 average ──► OP1A buffer ──► R8 ──► AN
 1 V @ 30 A   ×0.494 @ 50 Hz   (single supply:   (τ = 1 s)          (×1)
                               half-wave rectifier)
```
1. **Divider** R1 = R2 = 100 kΩ (with C1 = 10 nF): ×0.494 at 50 Hz.
2. **OP1B** (MCP607) is a non-inverting amplifier, gain 1 + R4/R3 = 1 + 150k/20k = **8.5**.
   On a single supply it cannot go below 0 V, so it also acts as a
   **half-wave rectifier**.
3. **R5·C3** (100 kΩ · 10 µF, τ = 1 s) averages the rectified signal into a DC
   level. The mean of a half-wave sine is `peak / π`.
4. **OP1A** buffers it to the AN pin. (The on-board MCP3201 SPI ADC reads the
   same node; we don't use it.)

Result:

```
V_AN = I × (1/30) V/A × 0.494 × 8.5 × √2 / π ≈ 0.063 V per A RMS   (theory)
```

### Calibration
The real factor was measured on the machine: an **external load** was
measured at the same time by the click and by an **external clamp ammeter**,
and the ratio between the AN voltage and the ammeter reading gives the
calibrated `sensitivity = 0.04651` V/A used in the sketch (both channels,
same sensor model).

### On the Arduino
1. `analogRead(A0)` returns 0–1023.
2. Converted to volts with the **3.3 V external reference**: `value / 1024 × 3.3 V`.
3. `I = V / sensitivity`. There is no offset: 0 V = 0 A. The sketch uses the
   calibrated `sensitivity = 0.04651` (theory 0.063).
4. `millis`, the two currents and the two voltages are packed into a JSON
   document and printed as one line.

### Limits
- **Clipping:** OP1B's output saturates at the 3.3 V rail when its peak reaches 3.3 V,
  i.e. above **~16.7 A RMS** with the 30 A sensor (theory). Above that the
  reading is too low. For the full 30 A range the click would need the 5 V
  supply (PWR SEL), which moves the limit to ~25 A.
- **Response time:** the 1 s RC filter means a change in current takes ~3–5 s
  to settle. The signal on AN has a bandwidth of ~0.16 Hz, so at 100 Hz
  consecutive samples are strongly correlated (oversampled).
- **Resolution:** 3.3 V / 1024 = 3.2 mV per step ≈ **69 mA** with the
  calibrated sensitivity, below the sensor's class-1 accuracy
  (1% of 30 A = 300 mA).

## Hardware
- Arduino Uno
- 2 × YHDC SCT013-030 (**30 A / 1 V**): voltage-output version (check the label, the 100 A / 50 mA version has a current output and must
  not be used with this board as-is)
- 2 × MikroElektronika AC Current click, **PWR SEL jumper on 3V3** on both
- 400-point breadboard, jumper wires

## Wiring
See [wiring.svg](wiring.svg) / [wiring.png](wiring.png) (generated by
[docs/make_wiring.py](docs/make_wiring.py)).

Both clicks sit across the centre of the same 400-point breadboard: click 1 at
the top end (pins in rows 10–17, jack towards the top), click 2 at the other end
**rotated by 180°** (pins in rows 19–26, jack towards the bottom). The power rails
are **+ = 3.3 V** and **− = GND**; the left and right rails are bridged at the top.

| From | To |
|---|---|
| Arduino **3.3V** | left **+ rail** |
| Arduino **GND** | left **− rail** |
| left rails | right rails (bridge jumpers, + to +, − to −) |
| **+ rail** | Arduino **AREF** |
| click 1 **3V3** / **GND** | left **+** / **−** rail |
| click 2 **3V3** / **GND** | right **+** / **−** rail |
| click 1 **AN** | Arduino **A0** |
| click 2 **AN** | Arduino **A1** |
| SCT013-030 n. 1 jack | click 1 jack |
| SCT013-030 n. 2 jack | click 2 jack |

Clamp the CT around **one conductor only** (live *or* neutral): around a whole
cable the two currents cancel out and you read 0 A.

## Setup
1. Install **ArduinoJson** (Arduino IDE: *Tools → Manage Libraries*).
2. Open `Arduino/Arduino.ino` (the sketch file must have the same name as its
   folder), board **Arduino Uno**, upload.
3. **Only after uploading**, connect the 3.3V → AREF wire (see below).
4. *Tools → Serial Monitor*, **115200 baud** (close it before the Raspberry Pi
   or MADS opens the port: only one program at a time can use it).

## Notes
- **AREF safety:** connect 3.3 V to AREF only while a sketch with
  `analogReference(EXTERNAL)` is running. If a sketch uses the default
  reference, the internal 5 V is shorted to the external 3.3 V inside the chip
  and can damage it.
- Measure the real voltage of the 3.3V pin with a multimeter and put it in
  `voltageRef`.
- The theoretical sensitivity 0.063 is computed from the schematic; the calibrated
  value (0.04651) is the one to use. Repeat the calibration with a known load and a
  clamp ammeter if the hardware changes.
- With ArduinoJson **v7**, `StaticJsonDocument<200>` gives a deprecation warning but
  still compiles; to remove it, write `JsonDocument jsonDoc;`.
