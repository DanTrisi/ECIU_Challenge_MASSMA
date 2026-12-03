# Raspberry – Raspberry Pi side of the ECIU current-monitoring network

The Raspberry Pi (`mads-pi-gr3`, user `group4`, MADS **v3.0.0**, Linux aarch64)
runs:

| Process | Command | What it does |
|---|---|---|
| MADS **broker** | `mads broker` (from this folder) | hub of the network; serves `mads.ini` to every agent |
| **arduino** source | `mads source arduino.plugin` | reads the JSON lines of the Arduino on USB and publishes them on topic `ac_current` |

The PC connects to the broker over the Ethernet cable and runs the Rerun sink
(see the `PC` folder).

```
Arduino ──USB──► Raspberry Pi                      ──Ethernet──► PC
                 arduino.plugin ─► broker :9090-9092              current_sink (Rerun)
                 topic ac_current                                 (logger → MongoDB, next)
```

## Message on `ac_current`
The Arduino sends `{"millis":…, "current":…}` at **100 Hz**; the source
publishes one message per line, so `ac_current` also runs at 100 Hz. MADS adds
`timestamp` (`{"$date": "…"}`, Raspberry Pi clock), `timecode`, `hostname`,
`agent_id`. Example:

```json
{"millis": 123450, "current": 1.234, "agent_id": "",
 "hostname": "mads-pi-gr3", "timecode": 53512.6,
 "timestamp": {"$date": "2026-12-01T10:51:52.634+0100"}}
```

## Setup (once)
1. MADS v3.0.0 installed (`mads -v`). The PC must run the **same MAJOR.MINOR**
   (3.0): v2 and v3 agents refuse each other.
2. Install the Arduino source plugin (release v3.0.0 has a `linux-aarch64` build):
   ```bash
   sudo mads package -i arduino.plugin
   ```
3. Allow the user to open the serial port (then log out and in again):
   ```bash
   sudo usermod -aG dialout $USER
   ```
4. Plug in the Arduino and check its port (`/dev/ttyACM0` for a genuine Uno,
   `/dev/ttyUSB0` for a CH340 clone); put it in `[arduino] port` of `mads.ini`:
   ```bash
   ls /dev/ttyACM* /dev/ttyUSB*
   ```
5. Validate the settings file:
   ```bash
   mads ini --check mads.ini
   ```

## Run
In two SSH terminals, both **from this folder** (the broker reads `mads.ini`
from its working directory):

```bash
mads broker
```
```bash
mads source arduino.plugin
```

Check that messages flow (on the Pi or on the PC with `-s tcp://192.168.1.123:9092`):
```bash
mads echo ac_current
```

Later the two processes become systemd services with `mads service` (Linux
only: without `sudo` it prints the unit, with `sudo` it installs it).

## Notes
- The `arduino` source has **no `period`**: it runs free and waits for each
  line from the Arduino. A period would add a sleep after every line and the
  serial buffer would grow (increasing delay).
- Only one program at a time can open the serial port: close any
  `miniterm`/serial monitor before starting the source.
- Opening the port resets the Arduino (Uno): the first ~2 s give no data, and
  a first truncated line is reported as a parse error once.
- The `timestamp` comes from the Raspberry Pi clock: keep the Pi on the
  Internet (NTP) or the times in the plots/database are wrong.
- `mads.ini` keys renamed in v3 (old ones still work with a warning):
  `dont-block` → `dont_block`, `high_watermark` → `queue_size`.
