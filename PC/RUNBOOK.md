# Runbook

## 1. Static IP (once, after every reset of the Ethernet adapter)

**PC – PowerShell as administrator**
```powershell
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.1.10 -PrefixLength 24
Test-NetConnection 192.168.1.123 -Port 9092 -InformationLevel Quiet
```

**Raspberry Pi – SSH** (only if `192.168.1.123` is missing; `<conn>` from the first command)
```bash
nmcli -t -f NAME,DEVICE con show
sudo nmcli con mod "<conn>" ipv4.method manual ipv4.addresses 192.168.1.123/24
sudo nmcli con up "<conn>"
```

## 2. Real network

**Raspberry Pi – SSH, terminal 1: broker**
```bash
cd ~/Desktop/group4/ECIU_Challenge/Raspberry && git pull && mads broker
```

**Raspberry Pi – SSH, terminal 2: Arduino source**
```bash
mads source arduino.plugin
```

**PC – check**
```powershell
mads echo -s tcp://192.168.1.123:9092 ac_current
```

**PC – terminal A: logger (MongoDB)**
```powershell
mads filter mongodb.plugin -n logger -s tcp://192.168.1.123:9092
```

**PC – terminal B: Rerun sink** (folder `PC`)
```powershell
mads dashboard -s tcp://192.168.1.123:9092
```

## 3. Fake local network: replay from MongoDB (PC only)

Close VS Code first (it can hold port 9092).

**PC – all in one window** (folder `PC`, uses `director.toml`)
```powershell
mads director
```

**Or by hand, one terminal each:**

**PC – terminal 1: broker** (folder `Raspberry`)
```powershell
mads broker
```

**PC – terminal 2: Rerun sink** (folder `PC`)
```powershell
.venv\Scripts\python.exe scripts\current_sink.py
```

**PC – terminal 3: replay**
```powershell
mads source replay.plugin
```

## 4. Stop
`Ctrl+C` in every terminal (broker: `Q`), in reverse order.
