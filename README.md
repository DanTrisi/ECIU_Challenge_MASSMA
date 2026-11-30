# PC – visualization side of the ECIU current-monitoring network

The PC (Windows 11, MADS **v3.0.0**) is connected with an Ethernet cable to the
Raspberry Pi, which runs the MADS broker and the Arduino source (see the `RASP`
repository). On the PC:

| Agent | Command | What it does |
|---|---|---|
| `current_sink` | `mads python -n current_sink -m current_sink -s tcp://192.168.1.123:9092` | live plot of the current in Rerun |
| `logger` (next) | `mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092` | stores the messages in MongoDB |

There is **no local `mads.ini`**: every agent gets its section from the broker
(`RASP/mads.ini`, sections `[current_sink]`, `[logger]`).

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
2. Python venv with the Rerun SDK, in this folder (the sink loads it from
   `rerun_venv = ".venv"`, relative to the working directory):
   ```powershell
   py -3.14 -m venv .venv
   .venv\Scripts\python.exe -m pip install rerun-sdk==0.35.0
   ```
   Use the same Python minor version as `mads python` (it prints it at start:
   `[current_sink] rerun-sdk …, Python 3.14.x`), because numpy wheels are
   version-specific.

## Run
From this folder:
```powershell
mads python -n current_sink -m current_sink -s tcp://192.168.1.123:9092
```
The Rerun viewer opens by itself. With `output = "file.rrd"` in
`[current_sink]`, the data goes to a file instead.

## Test without the Raspberry Pi and the Arduino
`scripts/fake_current_source.py` publishes fake Arduino messages (sine wave
2–8 A, period 20 s) on `ac_current`. Run a local broker with the project's
settings and the two agents, each in its own terminal:

```powershell
cd ..\RASP; mads broker
```
```powershell
mads python -n current_sink -m current_sink
```
```powershell
mads python -n arduino -m fake_current_source -p 100
```
(Without `-s`, agents ask the broker on `localhost`.)

## Network
The Raspberry Pi has the fixed address `192.168.1.123`. The PC needs an
address in the same subnet on the Ethernet adapter, for example `192.168.1.10`,
added **next to** the `192.168.137.1` of Windows Internet Connection Sharing
(which gives the Pi Internet access). In PowerShell **as administrator**:

```powershell
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.1.10 -PrefixLength 24
```

Check with `ping 192.168.1.123`. MADS uses IPv4 only (no IPv6 support in the
sources), so the link-local IPv6 address used for SSH is not enough.

## Notes
- `rr.flush()` must not be called inside `mads python` (it hangs).
- `mads python` puts a venv at the **end** of `sys.path`; the sink puts its
  `rerun_venv` **first**, so the venv's rerun/numpy win over other copies.
- On Windows the Director runs every command after `<workdir>\.venv\Scripts\activate.bat`
  if it exists: keep the venv in this folder.
