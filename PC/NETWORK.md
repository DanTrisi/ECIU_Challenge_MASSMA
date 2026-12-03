# ECIU current-monitoring network

How the three devices are connected, what runs on each of them, and every
message they exchange. Status: 01/12/2026, MADS **v3.0.0** on the Raspberry Pi
and on the PC. Message formats are taken from the MADS v3 sources
(`agent.cpp`, `broker.cpp`, `detail/wire_format.hpp`) and from a test run.

## 1. Network diagram

```mermaid
flowchart LR
  subgraph ARD["ARDUINO UNO"]
    direction TB
    SCT["2 × YHDC SCT013-030<br/>clamp, 30 A / 1 V"]
    CLK["AC Current click (3.3 V)<br/>divider, x8.5 amplifier,<br/>half-wave rectifier, RC tau = 1 s"]
    ADC["ADC 10 bit on A0<br/>AREF = 3.3 V"]
    SKT["Arduino.ino<br/>ADC at 100 Hz (micros schedule)<br/>JSON line: millis, current"]
    SCT -- "3.5 mm jack" --> CLK
    CLK -- "AN pin, DC level" --> ADC
    ADC --> SKT
  end

  subgraph PI["RASPBERRY PI mads-pi-gr3 - Linux aarch64 - MADS v3.0.0 - 192.168.1.123"]
    direction TB
    SRC["mads source arduino.plugin<br/>agent: arduino<br/>pub_topic: ac_current"]
    BRK["mads broker<br/>:9090 publish in (XSUB)<br/>:9091 subscribe out (XPUB)<br/>:9092 settings (ROUTER)<br/>+ ipc endpoints for local agents"]
    INI[("Raspberry/mads.ini<br/>settings of ALL agents")]
    INI -. "read at start" .-> BRK
    SRC -- "ac_current, agent_event (ipc)" --> BRK
  end

  subgraph PC["PC - Windows 11 - MADS v3.0.0 - 192.168.1.10"]
    direction TB
    SNK["current_sink (Python + mads_agent.py)<br/>scripts/current_sink.py<br/>sub_topic: ac_current"]
    VWR["Rerun viewer<br/>current, moving mean,<br/>mean since start"]
    LOG["logger (next step)<br/>mads filter mongodb.plugin"]
    DB[("MongoDB")]
    SNK -- "Rerun protocol, local" --> VWR
    LOG -.-> DB
  end

  SKT == "USB serial, 115200 baud<br/>/dev/ttyACM0" ==> SRC
  BRK == "ac_current (tcp :9091)" ==> SNK
  SNK -- "settings request (tcp :9092)<br/>agent_event (tcp :9090)" --> BRK
  BRK -. "ac_current (next step)" .-> LOG
  PC -. "same Ethernet cable: SSH :22,<br/>Internet sharing 192.168.137.x" .- PI
```

| Device | Role | Runs | Address |
|---|---|---|---|
| **Arduino Uno** | acquisition | `Arduino.ino`: reads the AC Current click on A0, converts to amps, prints JSON | USB serial `/dev/ttyACM0` on the Pi |
| **Raspberry Pi** `mads-pi-gr3` | hub | `mads broker` (settings from `Raspberry/mads.ini`), `mads source arduino.plugin` | `192.168.1.123` (fixed, MADS) + `192.168.137.x` (Internet, planned) |
| **PC** | visualization, storage | `scripts/current_sink.py` (standalone agent, `mads_agent.py`) + Rerun viewer; MongoDB logger next | `192.168.1.10` (MADS) + `192.168.137.1` (Internet sharing) |

Notes on the diagram:
- Every agent, also the ones on the PC, gets its settings **from the broker**:
  there is no `mads.ini` on the PC.
- On the Pi the source talks to the broker over **ipc** (MADS v3 default for
  agents on the broker's host); the PC uses **tcp**.
- MADS only uses **IPv4**. SSH also works over the IPv6 link-local address,
  MADS does not.

## 2. Messages, in the order they happen

### 2.1 Arduino → `arduino.plugin` (USB serial)
Plain text, one line every 10 ms (**100 Hz**, scheduled on `micros()`).
`Serial.println()` ends the line with `\r\n`.

```text
{"millis":123450,"current":1.234}\r\n
{"millis":123460,"current":1.236}\r\n
```

| Field | Type | Meaning |
|---|---|---|
| `millis` | integer | time of the sample, ms since the Arduino started (resets at every reboot, also when the Pi opens the port) |
| `current` | float, A RMS, 3 decimals | ADC reading of A0 converted to volts (3.3 V reference) and divided by the sensitivity |

`arduino.plugin` reads one line per loop, parses it as JSON and hands the object
to MADS. Lines starting with `#` are skipped. A line that is not valid JSON
(e.g. the first, truncated line after a reset) gives one parse error and is
dropped.

### 2.2 Agent → broker: settings handshake (tcp/ipc :9092, request/reply)
Each agent, when it starts, asks the broker for its settings. The messages are
ZeroMQ **multipart** messages: each line below is one frame.

```text
agent  → broker   frame 0  "v3.0.0"                    MADS version of the agent
                  frame 1  "settings"                  command
                  frame 2  "arduino"                   agent name = section to use

broker → agent    frame 0  "v3.0.0"                    MADS version of the broker
                  frame 1  {"agents":{"frontend_address":"tcp://localhost:9090", …},
                            "broker":{…},
                            "arduino":{"pub_topic":"ac_current","port":"/dev/ttyACM0",
                                       "baudrate":115200,"connection_timeout":5000,"silent":true},
                            "current_sink":{"sub_topic":["ac_current"],
                                            "plot_window":60,"mean_window":10,"output":""}}
```

- The broker sends the **whole `mads.ini`** converted to JSON; the agent keeps
  `[agents]` plus its own section.
- If the MAJOR.MINOR versions differ (e.g. a v2.5 agent and a v3.0 broker), the
  broker replies with the version frame only and the agent stops.
- Remote agents replace `localhost` in the `[agents]` addresses with the
  broker's host (`192.168.1.123`).

Then, on the same socket, three short round trips:

```text
agent  → broker   "v3.0.0" | "timecode"           broker → agent   "37912.040000"
agent  → broker   "v3.0.0" | "clock" | …          broker → agent   "v3.0.0" | t2 | t3   (µs since epoch)
agent  → broker   "v3.0.0" | <transport cmd>      broker → agent   {JSON: ipc endpoints offered}
```

| Exchange | Used for |
|---|---|
| `timecode` | broker timecode (s since midnight) → the agent's *Timecode offset* |
| `clock` | 4-timestamp exchange → the *Clock offset* printed at start (not applied to timestamps unless `[agents] clock_correction = true`) |
| transport | tells local agents the broker's ipc endpoints (→ ipc on the Pi, tcp on the PC) |

### 2.3 Agent startup event (topic `agent_event`)
About 500 ms after start, every agent publishes an event:

```text
frame 0  "agent_event"
frame 1  {"name":"current_sink","version":"v3.0.0","event":"startup",
          "timecode_offset":0.0,"settings_path":"tcp://192.168.1.123:9092",
          "settings":{"sub_topic":["ac_current"],"plot_window":60, …},
          "agent_id":"","hostname":"THINKPADANIELE","timecode":37912.04,
          "timestamp":{"$date":"2026-12-01T10:31:52.040+0100"}}
```
(larger than 256 bytes → frame 1 is **snappy-compressed** JSON, see §2.4)

| Field | Meaning |
|---|---|
| `name` | agent name (`-n`) |
| `version` | MADS version of the agent |
| `event` | `startup` or `shutdown` (also `marker`, `message` for other events) |
| `timecode_offset` | difference between broker and agent timecode [s] |
| `settings_path` | where the agent got its settings from |
| `settings` | the settings the agent is using |
| `agent_id`, `hostname`, `timestamp`, `timecode` | added by MADS, see §2.4 |

A matching `"event":"shutdown"` message is sent when the agent stops
(Ctrl-C). Nobody subscribes to `agent_event` in this network today; the
MongoDB logger will store it if subscribed.

### 2.4 Data: `arduino` → broker → `current_sink` (topic `ac_current`)
One message per Arduino line, i.e. **100 Hz**: the source runs free (no
`period`), so it publishes each line as soon as it arrives. Example from a
test run (fake source on the PC, so `hostname` is the PC):

```text
frame 0  "ac_current"
frame 1  4D 41 44 53 | 01 | 00 | 00 | 00 | <4 bytes>      12-byte MADS header
frame 2  {"agent_id":"","current":5.005,"hostname":"THINKPADANIELE",
          "millis":10,"timecode":42878.76,
          "timestamp":{"$date":"2026-12-01T11:54:38.780+0100"}}
```

Same message as printed by `mads echo ac_current`:

```text
ac_current  2026-12-01T11:54:38.781+0100  (~130 bytes)
{
  "agent_id": "",
  "current": 5.005,
  "hostname": "THINKPADANIELE",
  "millis": 10,
  "timecode": 42878.76,
  "timestamp": {
    "$date": "2026-12-01T11:54:38.780+0100"
  }
}
```

Measured on the PC with the fake 100 Hz source, a local v3 broker, the Rerun
sink and the MongoDB logger running together (26.65 s): **2666 documents
logged = 100.00 Hz**, no gap above 15 ms between consecutive `millis`, the sink
reporting 100.0 Hz. The 7–15 ms spread comes from the Windows timer of the fake
source; the Arduino schedules on `micros()` and is tighter.

**Frames**

| Frame | Content |
|---|---|
| 0 | topic, plain text. Subscribers filter on it (`sub_topic` matches by prefix) |
| 1 | MADS wire header, only for payloads **< 256 bytes** (not compressed): `"MADS"` magic, header version `01`, format `00` = JSON (`01` = MsgPack), compression `00` = none (`01` = snappy), flags `00` (blob / shared memory), 4-byte MADS version |
| 2 | the payload, JSON text |

Payloads of 256 bytes or more travel as **2 frames**: `[topic][snappy(JSON)]`,
without the header. Both forms are decoded by every MADS agent.

**Payload fields**

| Field | Added by | Meaning |
|---|---|---|
| `millis`, `current` | Arduino | see §2.1 |
| `agent_id` | MADS | value of `-i/--agent-id`, empty if not given |
| `hostname` | MADS | host of the **publisher** (`mads-pi-gr3` in the real network) |
| `timestamp` | MADS | `{"$date": ISO 8601 with time zone}`, publisher's clock, ms resolution. MongoDB Extended JSON, stored as a real date. Used as time axis in Rerun |
| `timecode` | MADS | seconds since local midnight, quantized to frames of 1/`timecode_fps` s (25 fps → 40 ms) |

MADS adds `agent_id`, `hostname`, `timestamp`, `timecode` **only if the
payload does not already contain them**: that is why the Arduino's time field
is called `millis` and not `timestamp`.

### 2.5 `current_sink` → Rerun viewer (not MADS)
The sink does not publish anything on MADS (its `pub_topic` defaults to
`current_sink` and is never used). For every message it logs three values to
the Rerun viewer with the Rerun SDK (binary Rerun protocol, local connection):

```text
time = timestamp of the message
/current/measured      Scalars(current)                       e.g. 5.03
/current/moving_mean   Scalars(mean over last mean_window s)  e.g. 4.87
/current/mean          Scalars(mean since the sink started)   e.g. 5.01
```

### 2.6 Reserved topic `control` (not used now)
Every agent also subscribes to `control`. A message such as

```text
frame 0  "control"
frame …  {"cmd":"info"}         or "restart", "shutdown"
```

is a broadcast command to all agents. Nobody publishes on `control` in this
network.

### 2.7 Not MADS, on the same Ethernet cable
| Traffic | Between | Port |
|---|---|---|
| SSH (terminal, VS Code Remote-SSH) | PC → Pi | 22 |
| Internet for the Pi (apt, pip, NTP clock) | Pi → PC (Windows Internet Connection Sharing) → Wi-Fi | – |
