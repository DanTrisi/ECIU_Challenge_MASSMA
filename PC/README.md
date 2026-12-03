# PC – visualization side of the ECIU current-monitoring network

The PC (Windows 11, MADS **v3.0.0**) is connected with an Ethernet cable to the
Raspberry Pi, which runs the MADS broker and the Arduino source (see the `Raspberry`
folder). On the PC:

| Agent | Command (from this folder) | What it does |
|---|---|---|
| `current_sink` | `.venv\Scripts\python.exe scripts\current_sink.py -s tcp://192.168.1.123:9092` | live plot of the current in Rerun |
| `logger` (next) | `mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092` | stores the messages in MongoDB |

There is **no local `mads.ini`**: every agent gets its section from the broker
(`Raspberry/mads.ini`, sections `[current_sink]`, `[logger]`).

The agents in `scripts/` are **standalone Python programs** built on
`mads_agent.py`, the Python wrapper that ships with MADS in `$(mads -p)\python`.
It loads the installed MADS core library, so it always matches the MADS
version. (`mads python` is not used: after the upgrade to v3 it is still the
v2.5 binary and crashes, see problem 38 in the MADS notes.)

## The plot
One time-series view with a moving window of `plot_window` seconds:

| Series | Meaning |
|---|---|
| current (blue) | `current` of each `ac_current` message [A RMS] |
| moving mean (orange) | mean over the last `mean_window` seconds |
| mean since start (green) | mean of all messages since the sink started |

The time axis is the MADS `timestamp` of each message (Raspberry Pi clock).
`plot_window` and `mean_window` are set in `[current_sink]` of the broker's
`mads.ini`; the visible range can also be changed live in the Rerun viewer
(select the plot → *Visible time range*).

## Setup (once)
1. MADS **v3.0.0** (`mads -v`): the same MAJOR.MINOR as the Raspberry Pi, v2
   and v3 agents refuse each other.
2. Python venv with the Rerun SDK, in this folder:
   ```powershell
   py -3.14 -m venv .venv
   .venv\Scripts\python.exe -m pip install rerun-sdk==0.35.0
   ```

## Run
From this folder:
```powershell
.venv\Scripts\python.exe scripts\current_sink.py -s tcp://192.168.1.123:9092
```
The Rerun viewer opens by itself; stop the sink with Ctrl-C. With
`output = "file.rrd"` in `[current_sink]`, the data goes to a file instead.
Options: `-n NAME` (agent name = ini section, default `current_sink`),
`-s URI` (broker settings address, default `tcp://localhost:9092`).

## Store the current in MongoDB
MongoDB runs on the PC as a Windows service. Install the logger plugin once
(PowerShell as administrator): `mads package -i mongodb.plugin`. Then:
```powershell
mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092
```
Every `ac_current` message becomes one document in database `eciu_current`,
collection `ac_current`:
```text
{ _id, timestamp: ISODate(...),              <- reception time
  message: { current, millis,
             hostname, timecode, timestamp: ISODate(...), agent_id } }
```
Query the last values:
```powershell
mongosh eciu_current --eval "db.ac_current.find({}, {'message.current':1, 'message.timestamp':1}).sort({_id:-1}).limit(5)"
```

## Test without the Raspberry Pi and the Arduino
`scripts/fake_current_source.py` publishes fake Arduino messages (sine wave
2–8 A, period 20 s) on `ac_current`, using the `[arduino]` section. Run a local
broker with the project's settings and the two agents, each in its own
terminal, from this folder:

```powershell
Set-Location ..\Raspberry; mads broker
```
```powershell
.venv\Scripts\python.exe scripts\current_sink.py
```
```powershell
.venv\Scripts\python.exe scripts\fake_current_source.py
```
Without `-s` the agents ask the broker on `localhost:9092`. If port 9092 is
already taken on the PC (`Get-NetTCPConnection -LocalPort 9092`), use a copy of
`mads.ini` with other ports and pass `-s tcp://localhost:<port>`.

## Network
The Raspberry Pi has the fixed address `192.168.1.123`. The PC needs an
address in the same subnet on the Ethernet adapter, for example `192.168.1.10`,
added **next to** the `192.168.137.1` of Windows Internet Connection Sharing
(which gives the Pi Internet access). In PowerShell **as administrator**:

```powershell
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.1.10 -PrefixLength 24
```

Check with `Test-NetConnection 192.168.1.123 -Port 9092`. MADS uses IPv4 only,
so the link-local IPv6 address used for SSH is not enough.
