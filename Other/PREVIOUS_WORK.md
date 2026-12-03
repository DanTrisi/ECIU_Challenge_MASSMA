# Previous ECIU / Smart Manufacturing projects – what they did and what we learn

Summary of 9 documents read on 02/12/2026 (originals in `Downloads`; two of the
files, "Arduino data collection and processing 2024 (1)" and "(2)", are identical)
and of 3 GitHub repositories of the Smart-ICA lab (section 1b).

## 1. Documents

| # | Document | Who / when | Machine | Hardware | Outcome |
|---|---|---|---|---|---|
| A | Poster "Mesure et stockage des données de puissance, vibrations et bruit d'une machine CNC…" | F. Cardenas-Acosta, 4AE-IS, ICA/MFJA (internship, Renault Ampere) | CNC lathe-mill HURON AX-200 | SCT013 + custom box/PCB with an external ADC board (blue breakout, I2C) + Arduino + Raspberry Pi 4 + MADS (Arduino plugin → broker → logger → MongoDB → Python) | Full chain validated; sensor current vs machine current plotted over a cycle (0–55 A, spindle 0–2700 rpm); current grows with speed (1700–2700 rpm: ~7→23 A); dry/lubricated and wear levels compared on 4 inserts (Keyence VHX microscope). **No clear link current ↔ insert wear.** |
| B | Report "Multi-agent systems for Smart Manufacturing" | G. di Francesco, 5GM 2025-26 (advisor A. C. Araujo), INSA + Trento | 5-axis CNC (MFJA) | Arduino Uno R3 + SCT-013-**030** (30 A/1 V) + "AC interface module" (the AC Current click) + LCD 16x2 + Raspberry Pi 4 + MADS (C++ source plugin) + MongoDB + **Grafana** | Energy KPI from the machine CSV (Δt = 4 ms, column `f7\s11` = power): **118.77 Wh** (negatives → 0) / 117.23 Wh (negatives kept, "regeneration"). JSON stream: P = 230 V × Irms (no cos φ), Grafana "Group by + Last" to dedupe, then same integration. "Close" to the machine value. |
| C | Slides "Multi-Agent System for Smart Machining" (group 1) | Moulic, Kamal, di Francesco, Passeri, De Donno, Payet, 28/01/2026 | same 5-axis CNC | same as B | Same content as B. Grafana: Irms mean **1.31 A**, max **17.4 A** (12:10–12:32), energy panel **217 Wh** (P = Irms·230, "E = P·0.0000044 h"). Machining: contouring D20, depth 15 mm, lateral 1 mm, Vc 180 m/min, fz 0.12; finishing 0.2 mm; holes D12, 90 mm/min. |
| D | Slides "Energy data in Water Jet" | Pezzotti, Lim, Belhadj-Ali, Wang, 5A-SM, 02/02/2026 (client Pad'Occ) | water-jet cutter | SCT-013 (slide says "up to 100 A") + AC Current click + LCD + Raspberry Pi + MADS (**Python** source) + MongoDB | Compare energy CNC vs water jet for the same part. Mean power **203.83 W** over ~3700 s (power ~200–230 W, energy ~720 kJ). |
| E | Slides "Arduino data collection and processing" (3D printer) | 2024–25 | Ultimaker 3 | SCT + AC Current click + Arduino + Raspberry Pi | **Code = our original starting code** (ACS712 formula, 0.185 V/A, 2.5 V offset). Result: constant **−13.51 A** = (0 − 2.5)/0.185 → AN at 0 V; they suspected code/wiring/too-small current. Python logger on COM3 writing a JSON file; MongoDB `$project`/`$group` by date+phase; KPI theory (SMART), target −5 % energy/print. |
| F | Slides "Smart Manufacturing – Arduino Introduction" | A. Reysset (teacher) | – | SCT-013-030, AC Current click, Arduino, Raspberry Pi | Theory: monitoring goals, 3-phase power `P = 3·Vph,eff·Iph,eff·cos φ`, √2 peak/RMS, cos φ; AC Current click scheme; Arduino timing (`analogRead` ~100 µs, use `micros()` and check elapsed time); "absolute or relative measure?" (drift detection). |
| G | Slides "Energy Efficiency class" | Faudou, Vaienti, Carretta (Prof. Araujo) | Umill 5-axis | SCT-013-030 directly on A0 with a bias divider (no click), LCD, LED, piezo | True-RMS code over 1000 samples, bias 511, sensitivity 0.0333 V/A, P = 230·I, LED above 20 A. **Never measured on the machine**; "expected" plot is simulated (random 50–200 W). KPI ideas: cycle time, MRR, tool wear, quality, utilization, energy. |
| H | Slides "Study of data capture equipment … KPIs" | Maridet, Priou, Ricci | CNC | SCT013 + AC Current click, accelerometer MMA8451, microphone | Current: **"values evolve incoherently"**, hypothesis: AC/DC conversion not handled. Accelerometer for vibration/predictive maintenance; microphone in dB: `20·log10(V/0.00631)`. |
| I | Slides "Analyse de la consommation électrique avec Arduino et pince ampèremétrique" | Berhamel, Vialettes, Loubatières, 29/01/2025 | Ultimaker 3 + 5-axis centre | 30 A/1 V clamp + AC Current click on **A2**, 5 V supply (+ a DFRobot Gravity AC current board in the photo) | 3D printer: motors are DC, only mains input measurable, cables sheathed together → impossible. 5-axis at 10 000 rpm, 400 V 3-ph: ~1.6 A → **0.05 V → only noise**. KPI: P = V·I, kWh, cost (€/kWh), hourly plots (simulated). "Project not completed". |

## 1b. Smart-ICA GitHub repositories (read 02/12/2026)

### J – `Smart-ICA/Stage_Joao_2025` (internship, INSA / ICA)
- **Sensor:** DFRobot **Gravity Analog AC Current Sensor SEN0211** (its own conditioning
  board, not the AC Current click), 3 channels; ADXL345 accelerometer; DFR0034 sound.
- **Current sketch V1.1:** 115200 baud, every 160 ms (`micros()` schedule), JSON
  `{"millis":…, "data":{"I1","I2","I3"}}`, factor `5/1024/2.8 × 30` (SEN0211 gain 2.8,
  30 A range), one single `analogRead` per channel (no RMS).
- **Sketch V1.2:** **1 Mbaud, 2 kHz** sampling (500 µs period; ~1.06 kHz when converting
  to A), compact JSON `{"t":millis,"d":{"s":spindle A,"m":machine A,"n":sound}}`,
  factor `5/1024 × 20/2.8`, serial commands `p` (period µs), `k` (kHz), `d`, `t`
  (threshold), `x` pause, `r` raw, `?` help, banner line starting with `#`.
- **Vibration sketch V1.2:** ADXL345 at 1600 Hz (I²C 400 kHz), exponential high-pass
  (1 Hz) to remove gravity, exponential RMS (τ = 0.6 s) of the 3-axis magnitude,
  **decimated ×16 → 100 Hz** output `{"t","d":{"ax","ay","az","vib","l"}}`.
- **MADS:** Python agents with `mads python -s tcp://mads-broker.local:9092`:
  `source_arduino.py` (auto-detects `/dev/serial/by-id`, exclusive open, waits 1.2 s for
  the reset, skips lines not starting with `{`, adds `"processed": false`, exits on
  disconnect), sinks: terminal (pyfiglet), Matplotlib live plot, Flask web page
  (250 ms refresh), NodeMCU multi-sensor plot.
- **MongoDB analysis (`Plot_Data_Test.py`):** database `mads_test` on
  `mads-broker.local:27017`, data collection `arduino_01` (`message.data.Current_1/2`),
  test windows taken from the **`metadata` collection** with `message.event` =
  `"marker in"` / `"marker out"` and `message.info.{user, operation, trial_number}`
  (e.g. user Léandre, "Turning Power (AX200)", trial 4) → plots relative to the start.

### M – `Smart-ICA/Stage_Maryem_2025` (PFE, ICA + Renault Ampere; with A. C. Araujo, P. Bosetti)
- **Two Arduino Uno WiFi at 1 Mbaud:** Uno 1 accelerometer MMA7660FC (x/y/z in g) +
  sound on the machine; Uno 2 **"DFRobot Gravity SCT-013-020"** spindle current on A3 +
  ambient sound on A0, **500 Hz** (`micros()` schedule with catch-up), NDJSON
  `{"millis","I_A","P_W","sound_level"}`, factor `5/1024/2.8 × 20`, sound EMA (α 0.2).
- **Power:** `P = √3 · U · I · cos φ` with U = 250 V, cos φ = 0.85 (comment admits it is
  only an estimate; true active power needs V and I). In the sketch the literal `√3`
  character is used in C++ → does not compile as written.
- **C++ MADS plugins:**
  - `buffered_sp` source (extends Bosetti's "buffered" template): reads NDJSON from one
    or several serial ports, maps JSON paths to channels (`map_paths`, `map_to`,
    `map_ports`), rebuilds time from `ts_key = "millis"`, and **publishes batches**
    `{"data":[[t_sec_since_midnight, ch0, ch1, …], …]}` of `capacity` rows → far fewer
    MongoDB documents. `tz_offset` (default 2 h) hard-coded.
  - `accel_fft` / `sound_fft` filters: sliding window (`fs` 500, `win_size` 256,
    band `f_min`–`f_max`), naive DFT, threshold + `confirm_windows` alarm. (Typo
    `double _fs{2000.0);` in `accel_fft.cpp`.)
  - GUI sinks for the FFT alarms (Python scripts launched from C++), `web_dashboard`
    (HTTP server on 8088, refresh 500 ms), `overpower_email` (power threshold → Gmail
    API OAuth2 email, full-screen GUI alarm with beep, JSONL history, anti-spam interval).
- **Analysis scripts:** `plot_current_from_mongo.py` reads `mads_test.currents_full`,
  concatenates the batches, plots current and power for 90 s; FFT of acceleration and
  sound; operations on an aluminium cylinder: rough facing, finishing facing, drilling,
  radius.

### L – `Smart-ICA/Stage_Leandre_2024_GoogleSheet` (L. Reynard, Univ. Savoie Mont-Blanc)
- C++ **`gsheet` source plugin**: runs a Python script (`gspread`, Google service
  account) that reads a **Google Forms response sheet** ("Questionnaire CN – Réponses
  pour récupération de données") and publishes each new row on topic `gsheet`.
- Polling every `poll_interval_minutes`, de-duplication by the form timestamp column
  (`Horodateur`, format `%d/%m/%Y %H:%M:%S`), last timestamp saved to
  `last_timestamp.txt` across restarts.
- Purpose: let operators **annotate tests** (machine, operation, trial…) and store them
  in MongoDB next to the sensor data.

### What these repos add to the picture
- The lab's reference current chain is the **DFRobot SEN0211** board (gain 2.8), whose
  formula `ADC·5/1024/2.8 × range` was later copied onto the **AC Current click**
  (B, C, I), where it does not apply.
- Higher rates are possible with **1 Mbaud** and compact keys (2 kHz in J).
- **Batching** (M) solves the "one document per sample" load we will have at 100 Hz
  (360 000 documents/h).
- **Test context**: MADS `metadata` markers (`marker in/out` + user/operation/trial, J)
  and operator forms (L) → each recording can be cut into named tests.
- Alarms (overpower e-mail, FFT thresholds) and web dashboards already exist as MADS
  plugins (M), but for MADS v2 (protocol P8): they would need `mads plugin --update`
  and a rebuild for v3.

## 1c. Machine documentation (`Downloads\machine data`, read 02/12/2026)

### MECAJET-V2 1021 water-jet cutter (Mécanumeric, Marssac-sur-Tarn) – the D project's machine
- *Notice MECAJET-V2 5 axes* (104 p., manual) and electrical schematic *MECAJET 1021
  N°21007 Indice B* (95 folios, SEE Electrical, 09/08/2021; the "(1)" copy is identical).
- **Two separate supplies, two cabinets:**

  | | Machine cabinet (folio 100) | HP pump cabinet "surpresseur" (folio 101) |
  |---|---|---|
  | Supply | 400 V 50 Hz 3-ph **+ N** + PE | 400 V 50 Hz 3-ph + PE |
  | Power | **6 kW** | **37 kW** |
  | Current | **9 A/phase** | **75 A/phase** (manual table: 58 A max absorbed) |
  | Protection | Q1 25 A switch, F1 8 A aM fuses to the axis drives | Q11 100 A switch, Q12 GV3P80 set to 75 A, 25 mm² |
  | Loads | 5 servo drives (OMRON X, Y1/Y2, Z, B; HIWIN torque motor C), CNC, screen, 24 V/5 V supplies on L3 + N, safety | **HP pump motor M2 via a Yaskawa GA700 VFD** (CIPR-GA70C4089…, folio 102); air/oil cooler motor M1 (Q13 1.2 A) |

- Cutting head KMT, BFT high-pressure unit, nozzles 0.10–0.30 mm, chiller, abrasive tank.
- The GA700 drive has analog monitor outputs (FM/AM) that are not wired in this
  schematic: a possible clean source of motor current/power (needs parameter setup by
  the owner).
- **Consequence for D's 200–260 W (~1 A):** the HP pump at work draws tens of A per
  phase. ~1 A at ~230 W matches the **machine cabinet at idle** (CNC, screen, 24 V
  supplies on L3/N, drives without load), or a clamp around a whole multi-core cable.
  Their data do not describe the pump.

### HURON (model V_03_786) – `huron2-001.pdf`
- 28 scanned pages, **PLC I/O only** (Siemens ET200S 8DI/8DO modules, pages 5109–5233):
  tool magazine, axis A/C clamp, coolant flow, hydraulic pressure, chiller, safety. No
  power ratings, no spindle drive data in this extract.

## 2. Recurring choices and errors (useful for our report)

1. **Wrong conversion formula for the AC Current click.** B, C and I use the
   DFRobot "Gravity AC current sensor" sample: average 5 reads → ×0.707 ("peak → RMS")
   → /1024·Vref → **/2 ("gain ×2")** → ×range (30 A). The click has **gain 8.5, a
   divider ×0.494 and a half-wave rectifier + RC average** (schematic v100, see our
   `Arduino/README.md`), so its AN output is the **rectified mean**, not a peak, and
   the "/2" is not its gain. Their overall factor is ≈ 10.6 A/V; the schematic gives
   1/0.063 = 15.9 A/V for a 30 A/1 V sensor. Their calibration therefore relies on
   luck/comparison, not on the circuit.
2. **ACS712 code reused for a CT** (E): the 2.5 V offset gives −13.5 A at 0 A
   (exactly what we fixed in the first step).
3. **AC handled as DC / negatives clamped** (G clamps `adjusted < 0` to 0 before
   squaring → half-wave RMS; H "incoherent values"); E/I "too small current".
4. **Range mismatch**: 30 A / 100 A clamps on loads of 0.3–2 A per phase →
   signal at the ADC noise floor (I: 0.05 V). Our SCT013-020 + 3.3 V reference is
   better matched, and turns through the clamp can raise small currents.
5. **Power = 230 V × Irms**, single phase, no cos φ, no voltage measure (B, C, G, I).
   For a 3-phase machine the real power is `3·Vph·Iph·cos φ` (F) or `√3·VLL·I·cos φ`;
   one clamp on one phase only gives a trend.
6. **Slow and irregular sampling**: `delay(1000)` (G, I), 1000 × `delay(1)` (D),
   5 reads + `delay` (B). Our 100 Hz on `micros()` + MADS free-run is a clear step up.
7. **Timestamps**: E used the PC clock in Python; B needed Grafana "Group by + Last"
   to remove duplicates; C's JSON shows `message.data{AI1..AI5, Irms_A, S_VA, Vrms_V}`,
   `millis`, `hostname: mads-pi-gr2` (official arduino_plugin sketch format), ~140 ms
   between documents.
8. **Energy integration**: B rectangle sum `E[Wh] = Σ P·Δt / 3600`; D trapezoidal
   (`np.trapezoid`, cumulative in O(n²)); C "E = P·0.0000044 h" (unclear Δt).
   Note the inconsistency C 217 Wh vs B 118.77 Wh for the same campaign.
9. **Validation** against machine data: A (machine current), B (CNC CSV at 4 ms). Ours
   has none yet → a reference (clamp meter, machine export, or a resistive load P/V)
   is needed.

## 3. Teacher's slide (F) vs the schematic
- First low-pass: F says fc = 1/(2πRC) = **159 Hz** (R1·C1, ignoring R2) and "@50 Hz 95 %
  magnitude, 17° lag"; with R2 the divider is ×0.494 at 50 Hz (our calculation).
- Output filter: F writes **RC = 10 s**; R5·C3 = 100 kΩ·10 µF = **1 s**.
- Slide 8 states a gain **G = 2.048** ("1 V → 0.71 V eff → 1.45 V out"), slide 9 shows
  **G = 1 + R4/R3 = 8.5**. The second matches the components.
- F also shows the click output as a clipped half-wave between 0 V and the +5 V rail.
- F: `analogRead()` ~100 µs, use `micros()` for fixed-time loops (what we do).

## 4. Ideas to reuse / beat
- KPIs from E, G, I: energy per phase and per part [Wh], total energy, mean/peak
  power, idle vs cutting time, downtime, cost [€], hourly profile, SMART targets
  (e.g. −5 %/month).
- Phase segmentation (D "transient and steady phases", E "phase" field).
- Grafana on MongoDB as dashboard (B, C) vs our Rerun live view.
- Multi-sensor (A, H): vibration (MMA8451), sound (dB), current, synchronized via MADS.
- Our advantages: correct front-end model, 100 Hz deterministic sampling, MADS v3,
  `millis` + MADS timestamp, replay, spectral analysis.
