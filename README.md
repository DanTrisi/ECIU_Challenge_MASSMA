# ECIU Challenge – low-cost current monitoring with MADS

MASSMA – ECIU Challenge, December 2026. Maroun Abou-Rizk, Johny Alhaddad,
Félix Barré, Syed Wajahat Hussain Shah, Daniele Trisotto.

The final aim of the challenge is to compare **waterjet cutting** and **CNC
milling from the solid** for the same part, the steering plate of a tricycle.
Our group machined the two fork holes on the waterjet machine (Machine de
découpe MECAJET-V2) and measured its current with clamp sensors:

```
2 × SCT013-030 → Arduino Uno ──USB──► Raspberry Pi (MADS broker) ──Ethernet──► PC (dashboard, MongoDB logger, analysis)
```

| Folder | Content |
|---|---|
| [Arduino/](Arduino/) | sketch `Arduino.ino` (2 channels, 100 Hz, JSON over serial), wiring diagram, calibration |
| [Raspberry/](Raspberry/) | `mads.ini` of the whole network (read by the broker on the Pi), setup of the Pi |
| [PC/](PC/) | runbook, network description, Python scripts (live plot, plots, spectrum, analysis) |
| [Presentation/](Presentation/) | slides (Marp Markdown → PDF), figures and photos |
| [Other/](Other/) | datasheets and pictures, exported data, notes on previous projects |

Start from [PC/RUNBOOK.md](PC/RUNBOOK.md) to run the chain, and from
[Presentation/slides.pdf](Presentation/slides.pdf) for an overview.

On the Raspberry Pi:
```bash
git clone https://github.com/DanTrisi/ECIU_Challenge.git ~/Desktop/group4/ECIU_Challenge
cd ~/Desktop/group4/ECIU_Challenge/Raspberry && mads broker
```

The history of the former repositories (`Arduino`, `Raspi_MADS_broker`,
`PC_MADS`) is kept in this repository.
