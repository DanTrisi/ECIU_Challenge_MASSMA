# Arduino – AC current measurement with JSON output

The Arduino measures AC current with a **YHDC SCT013-020** current transformer
(20 A / 1 V, class 1) plugged into a MikroElektronika **AC Current click**
powered at **3.3 V**. We take only the click's **analog output (AN pin)** and do
the ADC on the Arduino. It samples at **100 Hz** and sends one JSON line per
sample over serial (**115200 baud**):

```
{"millis":123450,"current":1.234}
```

| Field     | Meaning                                                |
|-----------|--------------------------------------------------------|
| `millis`  | time of the sample, ms since the board started         |
| `current` | measured current (A RMS), 3 decimals (1 mA)            |

**Timing.** Each `loop()` takes `micros()` at the start, reads the ADC and
prints the line, then waits with `delayMicroseconds()` for the rest of the
10 ms period (`periodUs = 10000`). The rate is therefore ~100 Hz: the few µs
not counted in each loop accumulate slowly, which is acceptable here (plus the
±0.5 % accuracy of the Uno's 16 MHz resonator). `millis` is the time of each
sample, so the real interval between samples is always known. Each line
is ~35 bytes: 3.5 kB/s, about 30 % of the 115200 baud link, and it fits the
64-byte serial transmit buffer, so printing never blocks the loop.

In the project, the Arduino is connected by USB to the Raspberry Pi, where the
MADS `arduino.plugin` reads these lines and publishes them on the topic
`ac_current` (see the `RASP` repository).

> The time field is called `millis` on purpose: MADS adds its own `timestamp`
> (`{"$date": …}`) to every message **only if the message does not already
> have a `timestamp` key**. A `timestamp` from the Arduino would hide it.

## How it works

### The AC Current click front end (schematic v100)
```
SCT013 ──► R1/R2 divider ──► OP1B ×8.5 ──► R5·C3 average ──► OP1A buffer ──► R8 ──► AN
 1 V @ 20 A   ×0.494 @ 50 Hz   (single supply:   (τ = 1 s)          (×1)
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
V_AN = I × 0.05 V/A × 0.494 × 8.5 × √2 / π ≈ 0.0945 V per A RMS
```

### On the Arduino
1. `analogRead(A0)` returns 0–1023.
2. Converted to volts with the **3.3 V external reference**: `value / 1024 × 3.3 V`.
3. `I = V / sensitivity`. There is no offset: 0 V = 0 A. The sketch uses the
   calibrated `sensitivity = 0.081818` (theory 0.0945).
4. `millis` and `current` are packed into a JSON document and printed as one line.

### Limits
- **Clipping:** OP1B's output saturates at the 3.3 V rail when its peak reaches 3.3 V,
  i.e. above **~11 A RMS** (AN ≈ 1.05 V). Above that the reading is too low.
  For the full 20 A range the click would need the 5 V supply (PWR SEL), which
  moves the limit to ~16.8 A.
- **Response time:** the 1 s RC filter means a change in current takes ~3–5 s
  to settle. The signal on AN has a bandwidth of ~0.16 Hz, so at 100 Hz
  consecutive samples are strongly correlated (oversampled).
- **Resolution:** 3.3 V / 1024 = 3.2 mV per step ≈ **34 mA**, well below the
  sensor's class-1 accuracy (1% of 20 A = 200 mA).

## Hardware
- Arduino Uno
- YHDC SCT013-020 (**20 A / 1 V** version: check the label, the 100 A / 50 mA
  version has a current output and must not be used with this board as-is)
- MikroElektronika AC Current click, **PWR SEL jumper on 3V3**
- Small breadboard, jumper wires

## Wiring
See [wiring.svg](wiring.svg).

The click sits across the centre of a 400-point breadboard. The left power
rails are used as **+ = 3.3 V** and **− = GND**.

| From                         | To                         |
|------------------------------|----------------------------|
| Arduino **3.3V**             | breadboard **+ rail**      |
| Arduino **GND**              | breadboard **− rail**      |
| click **3V3**                | **+ rail**                 |
| click **GND**                | **− rail**                 |
| **+ rail**                   | Arduino **AREF**           |
| click **AN**                 | Arduino **A0**             |
| SCT013 3.5 mm jack           | click jack                 |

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
- The theoretical sensitivity 0.0945 is computed from the schematic; component tolerances
  make it a few % off. Check once against a known load or a clamp multimeter.
- With ArduinoJson **v7**, `StaticJsonDocument<200>` gives a deprecation warning but
  still compiles; to remove it, write `JsonDocument jsonDoc;`.
