"""Draw the network diagram of the slides (Arduino -> Raspberry Pi -> PC).

Run from the PC folder:
    .venv\\Scripts\\python.exe ..\\Presentation\\make_network.py ..\\Presentation\\assets\\network.svg
then the PNG (2x) with headless Edge, see Presentation/README.md.
"""

import sys

W, H = 1280, 600
BLUE, GREEN, ORANGE, GREY, DARK = "#1f6fb2", "#2e8b57", "#d9822b", "#f3f5f8", "#222"
out = []


def box(x, y, w, h, fill, stroke, rx=12, sw=2):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def text(x, y, s, size=18, weight="normal", color=DARK, anchor="middle", mono=False):
    fam = "Consolas, monospace" if mono else "Segoe UI, Arial, sans-serif"
    out.append(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}">{s}</text>')


def node(x, y, w, h, lines, stroke, mono_first=True):
    box(x, y, w, h, "white", stroke, rx=8)
    n = len(lines)
    for i, s in enumerate(lines):
        cy = y + h / 2 + (i - (n - 1) / 2) * 22 + 6
        text(x + w / 2, cy, s, 17 if i else 18, "bold" if i == 0 else "normal", mono=(mono_first and i == 0))


def arrow(x1, y1, x2, y2, color, label="", lx=None, ly=None, width=3, dashed=False):
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#a{color[1:]})"/>')
    if label:
        for i, s in enumerate(label.split("|")):
            text(lx if lx is not None else (x1 + x2) / 2, (ly if ly is not None else (y1 + y2) / 2 - 10) + i * 20, s, 15, color=color)


# devices
box(20, 70, 300, 470, GREY, ORANGE, sw=3)
text(170, 105, "ARDUINO UNO", 22, "bold", ORANGE)
box(440, 70, 380, 470, GREY, GREEN, sw=3)
text(630, 105, "RASPBERRY PI 4", 22, "bold", GREEN)
text(630, 130, "mads-pi-gr3 · 192.168.1.123", 16, color=GREEN)
box(940, 70, 320, 470, GREY, BLUE, sw=3)
text(1100, 105, "PC (Windows)", 22, "bold", BLUE)
text(1100, 130, "192.168.1.10", 16, color=BLUE)

# Arduino side
node(40, 150, 260, 70, ["SCT013-030 (30 A)", "→ AC Current click 1 → A0"], ORANGE, False)
node(40, 240, 260, 70, ["SCT013-030 (30 A)", "→ AC Current click 2 → A1"], ORANGE, False)
node(40, 380, 260, 90, ["Arduino.ino", "100 Hz sampling", "1 JSON line per sample"], ORANGE)
out.append(f'<polyline points="300,185 314,185 314,400 306,400" fill="none" stroke="{ORANGE}" stroke-width="2" marker-end="url(#a{ORANGE[1:]})"/>')
arrow(170, 310, 170, 376, ORANGE, "AREF 3.3 V · 10-bit ADC", 170, 345, width=2)

# Pi side
node(470, 380, 320, 90, ["mads source arduino.plugin", "reads /dev/ttyACM0", "publishes topic ac_current"], GREEN)
node(470, 160, 320, 130, ["mads broker", "settings from mads.ini"], GREEN)
arrow(630, 376, 630, 296, GREEN)

# PC side
node(960, 160, 280, 70, ["mads dashboard", "live view of all topics"], BLUE)
node(960, 270, 280, 80, ["mads filter mongodb.plugin", "-n logger", "subscribes ac_current"], BLUE)
node(960, 410, 280, 90, ["MongoDB :27017", "db eciu_current_2", "1 collection per topic"], BLUE, False)
arrow(1100, 350, 1100, 406, BLUE, width=2)

# links between devices
arrow(300, 425, 466, 425, ORANGE, "USB serial|115200 baud", 383, 395, width=4)
arrow(790, 195, 956, 195, BLUE, "Ethernet · tcp", 873, 180, width=4)
arrow(790, 255, 956, 300, BLUE, "", width=4)
text(640, 575, "every agent reads its section of mads.ini from the broker (:9092): tcp://192.168.1.123:9092", 16,
     color="#555")
text(640, 40, "Data path: sensor → Arduino → Raspberry Pi (MADS broker) → PC (dashboard + MongoDB logger)", 22,
     "bold")

markers = "".join(
    f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
    f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in (BLUE, GREEN, ORANGE))
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<defs>{markers}</defs><rect width="{W}" height="{H}" fill="white"/>' + "".join(out) + "</svg>")
open(sys.argv[1] if len(sys.argv) > 1 else "network.svg", "w", encoding="utf-8").write(svg)
