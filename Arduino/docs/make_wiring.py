"""Generate wiring.svg: Arduino Uno + 400-point breadboard + 2 AC Current clicks + 2 SCT013 CTs.

Click 1 (SCT013-030, 30 A / 1 V) -> A0, pins in rows 10-17, jack towards the top.
Click 2 (SCT013-030, 30 A / 1 V) -> A1, rotated 180 deg at the other end of the
breadboard, pins in rows 19-26, jack towards the bottom.
Both clicks: 3V3 from the + rail, GND from the - rail; left and right rails are
bridged at the top. AREF = 3.3 V from the + rail.

    python docs/make_wiring.py wiring.svg
"""
import sys

out = sys.argv[1] if len(sys.argv) > 1 else "wiring.svg"
W, H = 1280, 940
s = []
add = s.append

ORANGE = "#e8711a"   # 3.3 V net
BLACK = "#222222"    # GND
YELLOW = "#d69e00"   # click 1 AN -> A0
GREEN = "#1e9e5a"    # click 2 AN -> A1
GREY = "#555555"     # sensor cables / USB
FONT = "Segoe UI, Arial, sans-serif"


def path_d(points):
    return "M" + " L".join(f"{x},{y}" for x, y in points)


def draw_wire(d, ends, color, width=4):
    add(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{width+6}" stroke-linejoin="round" stroke-linecap="round"/>')
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y in ends:
        add(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{color}" stroke="#fff" stroke-width="1.5"/>')


def wire(points, color, width=4):
    draw_wire(path_d(points), (points[0], points[-1]), color, width)


def text(x, y, t, size=12, anchor="start", weight="normal", fill="#222", rotate=None):
    tr = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{weight}" fill="{fill}"{tr}>{t}</text>')


add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
text(40, 42, "Wiring – Arduino Uno + 2 × AC Current click (3.3 V) + 2 × SCT013-030 (30 A)", 22, weight="bold")

# ---------------------------------------------------------------- PC
add('<rect x="50" y="70" width="230" height="70" rx="8" fill="#f2f4f7" stroke="#8a94a6"/>')
text(165, 98, "Raspberry Pi (USB)", 14, "middle", "bold")
text(165, 118, "arduino.plugin · 115200 baud · JSON", 11, "middle")

# ---------------------------------------------------------------- Arduino Uno
ux, uy, uw, uh = 60, 230, 430, 300
add(f'<rect x="{ux}" y="{uy}" width="{uw}" height="{uh}" rx="12" fill="#00878f" stroke="#005f65" stroke-width="2"/>')
add('<rect x="38" y="268" width="56" height="58" rx="3" fill="#b8bec7" stroke="#6b7280"/>')   # USB-B
add('<rect x="38" y="440" width="62" height="52" rx="4" fill="#2b2b2b"/>')                     # DC jack
text(66, 302, "USB", 10, "middle", "bold", "#333")
add('<rect x="300" y="360" width="170" height="40" rx="3" fill="#1d1d1d"/>')
text(385, 385, "ATmega328P", 12, "middle", fill="#ddd")
text(130, 340, "ARDUINO", 20, weight="bold", fill="#fff")
text(130, 368, "UNO", 28, weight="bold", fill="#fff")

pin_pos = {}
top_pins = ["SCL", "SDA", "AREF", "GND", "13", "12", "~11", "~10", "~9", "8"] + \
           ["7", "~6", "~5", "4", "~3", "2", "TX1", "RX0"]
top_x = [170 + 14*i for i in range(10)] + [318 + 14*j for j in range(8)]
add('<rect x="163" y="236" width="140" height="14" fill="#111"/>')
add('<rect x="311" y="236" width="112" height="14" fill="#111"/>')
for name, x in zip(top_pins, top_x):
    add(f'<rect x="{x-3}" y="240" width="6" height="6" fill="#777"/>')
    hl = name == "AREF"
    text(x + 3, 256, name, 8.5, "start", "bold" if hl else "normal", "#ffe08a" if hl else "#e8f6f7", rotate=90)
    pin_pos["T" + name] = (x, 243)
text(330, 300, "DIGITAL (PWM ~)", 9, "middle", fill="#e8f6f7")

bot_pins = ["NC", "IOREF", "RESET", "3.3V", "5V", "GND", "GND2", "VIN"]
bot_x = [222 + 14*i for i in range(8)]
ana_pins = ["A0", "A1", "A2", "A3", "A4", "A5"]
ana_x = [350 + 14*i for i in range(6)]
add('<rect x="215" y="510" width="112" height="14" fill="#111"/>')
add('<rect x="343" y="510" width="84" height="14" fill="#111"/>')
for name, x in list(zip(bot_pins, bot_x)) + list(zip(ana_pins, ana_x)):
    add(f'<rect x="{x-3}" y="514" width="6" height="6" fill="#777"/>')
    label = "GND" if name == "GND2" else name
    hl = name in ("3.3V", "GND", "A0", "A1")
    text(x + 3, 504, label, 8.5, "start", "bold" if hl else "normal", "#ffe08a" if hl else "#e8f6f7", rotate=-90)
    pin_pos["B" + name] = (x, 517)
text(271, 436, "POWER", 9, "middle", fill="#e8f6f7")
text(385, 436, "ANALOG IN", 9, "middle", fill="#e8f6f7")

# ---------------------------------------------------------------- Breadboard (400 points, 30 rows, 2 rails per side)
P = 20  # 0.1 inch in px
cols = {"a": 720, "b": 740, "c": 760, "d": 780, "e": 800,
        "f": 860, "g": 880, "h": 900, "i": 920, "j": 940}
RAIL_L_PLUS, RAIL_L_MINUS = 660, 680
RAIL_R_MINUS, RAIL_R_PLUS = 980, 1000
def row_y(r): return 150 + P*(r - 1)
def hole(c, r): return (cols[c], row_y(r))
rail_rows = [r for g in range(5) for r in range(1 + 6*g, 6 + 6*g)]   # groups of 5
def rail_hole(x, r): return (x, row_y(r) + 10)

add('<rect x="636" y="118" width="388" height="650" rx="8" fill="#f4f4f1" stroke="#c9c9c0" stroke-width="2"/>')
add('<rect x="824" y="122" width="12" height="642" fill="#e2e2da"/>')     # centre channel
for x, color in ((RAIL_L_PLUS - 12, "#d93025"), (RAIL_L_MINUS + 12, "#1a73e8"),
                 (RAIL_R_MINUS - 12, "#1a73e8"), (RAIL_R_PLUS + 12, "#d93025")):
    add(f'<line x1="{x}" y1="132" x2="{x}" y2="752" stroke="{color}" stroke-width="2"/>')
for x, sign, color in ((RAIL_L_PLUS, "+", "#d93025"), (RAIL_L_MINUS, "−", "#1a73e8"),
                       (RAIL_R_MINUS, "−", "#1a73e8"), (RAIL_R_PLUS, "+", "#d93025")):
    text(x, 136, sign, 13, "middle", "bold", color)
    text(x, 764, sign, 13, "middle", "bold", color)
    for r in rail_rows:
        add(f'<rect x="{x-3}" y="{row_y(r)+7}" width="6" height="6" fill="#8f8f86"/>')
for r in range(1, 31):
    for c, x in cols.items():
        add(f'<rect x="{x-3}" y="{row_y(r)-3}" width="6" height="6" fill="#8f8f86"/>')
    text(958, row_y(r) + 3, str(r), 8, "middle", fill="#9a9a90")
text(625, 790, "+ rails = 3.3 V", 11, "end", "bold", "#d93025")
text(625, 806, "− rails = GND", 11, "end", "bold", "#1a73e8")


def click(pin_row0, rotated, label, used):
    """Draw an AC Current click. rotated=False: jack up, left header in col b.
    rotated=True: 180 deg, jack down, left header in col i (order reversed)."""
    left_hdr = ["AN", "RST", "CS", "SCK", "MISO", "MOSI", "3V3", "GND"]
    right_hdr = ["PWM", "INT", "RX", "TX", "SCL", "SDA", "5V", "GND"]
    top_pin = row_y(pin_row0)
    if not rotated:
        pcb_y = top_pin - 188
        jack_y, title_y = pcb_y - 18, pcb_y + 70
    else:
        pcb_y = top_pin - 12
        jack_y, title_y = pcb_y + 340 - 44, pcb_y + 270
    add(f'<rect x="731" y="{pcb_y}" width="198" height="340" rx="6" fill="#1f8f3a" stroke="#14632a" stroke-width="2"/>')
    add(f'<rect x="796" y="{jack_y}" width="68" height="62" rx="3" fill="#1b1b1b"/>')
    jy = jack_y + 6 if not rotated else jack_y + 56
    add(f'<circle cx="830" cy="{jy}" r="5" fill="#555"/>')
    text(830, title_y, label, 12, "middle", "bold", "#fff")
    cy = pcb_y + (94 if not rotated else 160)
    add(f'<rect x="798" y="{cy}" width="64" height="26" rx="2" fill="#151515"/>')
    text(830, cy + 17, "MCP607", 9, "middle", fill="#ccc")
    add(f'<rect x="798" y="{cy+38}" width="64" height="26" rx="2" fill="#151515"/>')
    text(830, cy + 55, "MCP3201", 9, "middle", fill="#ccc")
    sy = pcb_y + (266 if not rotated else 50)
    text(830, sy, "PWR SEL", 9, "middle", "bold", "#fff")
    for x in (812, 830, 848):
        add(f'<rect x="{x-5}" y="{sy+10}" width="10" height="10" fill="#d9b44a"/>')
    add(f'<rect x="804" y="{sy+6}" width="34" height="18" rx="2" fill="#111" opacity="0.85"/>')
    text(808, sy + 40, "3V3", 9, "middle", "bold", "#ffe08a")
    text(850, sy + 40, "5V", 9, "middle", fill="#cde")
    for k in range(8):
        r = pin_row0 + k
        if not rotated:
            lname, rname = left_hdr[k], right_hdr[k]
        else:
            lname, rname = right_hdr[7 - k], left_hdr[7 - k]   # col b gets the right header, reversed
        for c in ("b", "i"):
            x, y = hole(c, r)
            add(f'<rect x="{x-4}" y="{y-4}" width="8" height="8" fill="#e0b84f" stroke="#8a6d1f"/>')
        text(750, row_y(r) + 4, lname, 9.5, "start", "bold" if (not rotated and lname in used) else "normal",
             "#ffe08a" if (not rotated and lname in used) else "#cfe9d5")
        text(910, row_y(r) + 4, rname, 9.5, "end", "bold" if (rotated and rname in used) else "normal",
             "#ffe08a" if (rotated and rname in used) else "#cfe9d5")


click(10, False, "AC Current click 1", ("AN", "3V3", "GND"))
click(19, True, "AC Current click 2", ("AN", "3V3", "GND"))

# ---------------------------------------------------------------- Conductors under test + clamps
def clamp(cy, name, spec, to):
    add(f'<rect x="1138" y="{cy-29}" width="64" height="58" rx="10" fill="#2b6cb0" stroke="#1d4f86" stroke-width="2"/>')
    add(f'<rect x="1156" y="{cy-13}" width="28" height="26" rx="4" fill="#f4f7fb"/>')
    add(f'<line x1="1170" y1="{cy-13}" x2="1170" y2="{cy+13}" stroke="#6b6b6b" stroke-width="7"/>')
    text(1214, cy - 6, name, 11, "start", "bold", "#1d4f86")
    text(1214, cy + 9, spec, 10, "start", fill="#1d4f86")
    text(1214, cy + 24, to, 10, "start", fill="#1d4f86")

add('<line x1="1170" y1="170" x2="1170" y2="470" stroke="#6b6b6b" stroke-width="7" stroke-linecap="round"/>')
text(1170, 160, "conductor 1", 11, "middle", "bold", "#444")
clamp(305, "SCT013-030", "30 A / 1 V", "→ click 1 → A0")
add('<line x1="1170" y1="580" x2="1170" y2="880" stroke="#6b6b6b" stroke-width="7" stroke-linecap="round"/>')
text(1170, 570, "conductor 2", 11, "middle", "bold", "#444")
clamp(719, "SCT013-030", "30 A / 1 V", "→ click 2 → A1")

# ---------------------------------------------------------------- Wires
# rail bridges at the top: left + -> right +, left - -> right -
wire([rail_hole(RAIL_L_PLUS, 1), (RAIL_L_PLUS, 104), (RAIL_R_PLUS, 104), rail_hole(RAIL_R_PLUS, 1)], ORANGE, 3)
wire([rail_hole(RAIL_L_MINUS, 1), (RAIL_L_MINUS, 112), (RAIL_R_MINUS, 112), rail_hole(RAIL_R_MINUS, 1)], BLACK, 3)

# USB: Uno -> Raspberry Pi
wire([(66, 268), (66, 140)], GREY, 5)
text(74, 165, "USB", 10, fill="#444")

# Arduino 3.3V -> left + rail (row 22), GND -> left - rail (row 21)
wire([pin_pos["B3.3V"], (264, 600), (RAIL_L_PLUS, 600), rail_hole(RAIL_L_PLUS, 22)], ORANGE)
text(450, 594, "3.3V → + rail", 11, "middle", "bold", ORANGE)
wire([pin_pos["BGND"], (292, 575), (RAIL_L_MINUS, 575), rail_hole(RAIL_L_MINUS, 21)], BLACK)
text(450, 569, "GND → − rail", 11, "middle", "bold", BLACK)

# click 1 AN (row 10, hole a) -> A0
wire([pin_pos["BA0"], (350, 550), (600, 550), (600, row_y(10)), hole("a", 10)], YELLOW)
text(594, row_y(10) - 8, "click 1 AN → A0", 11, "end", "bold", "#9a7000")

# + rail (row 2) -> AREF
wire([rail_hole(RAIL_L_PLUS, 2), (198, 180), pin_pos["TAREF"]], ORANGE)
text(430, 172, "+ rail (3.3 V) → AREF", 11, "middle", "bold", ORANGE)

# click 1: 3V3 (row 16) -> left + rail (arch over the - rail), GND (row 17) -> left - rail
x0, y0 = hole("a", 16); x1, y1 = rail_hole(RAIL_L_PLUS, 16)
draw_wire(f"M{x0},{y0} C{x0-14},{y0-30} {x1+8},{y1-34} {x1},{y1}", ((x0, y0), (x1, y1)), ORANGE, 3)
x0, y0 = hole("a", 17); x1, y1 = rail_hole(RAIL_L_MINUS, 17)
draw_wire(f"M{x0},{y0} L{x1},{y1}", ((x0, y0), (x1, y1)), BLACK, 3)

# click 2 (rotated): GND row 19 col i -> hole j -> right - rail; 3V3 row 20 -> right + rail (arch)
x0, y0 = hole("j", 19); x1, y1 = rail_hole(RAIL_R_MINUS, 19)
draw_wire(f"M{x0},{y0} L{x1},{y1}", ((x0, y0), (x1, y1)), BLACK, 3)
x0, y0 = hole("j", 20); x1, y1 = rail_hole(RAIL_R_PLUS, 20)
draw_wire(f"M{x0},{y0} C{x0+14},{y0+30} {x1-8},{y1+34} {x1},{y1}", ((x0, y0), (x1, y1)), ORANGE, 3)

# click 2 AN (row 26, hole j) -> A1, around the right side and under the breadboard
wire([hole("j", 26), (1045, row_y(26)), (1045, 870), (364, 870), pin_pos["BA1"]], GREEN)
text(700, 862, "click 2 AN → A1", 11, "middle", "bold", GREEN)

# sensor cables (drawn last: they pass over other wires)
wire([(1138, 305), (1070, 305), (1070, 80), (830, 80), (830, 124)], GREY, 5)
text(950, 72, "SCT013-030 → 3.5 mm jack (click 1)", 10, "middle", fill="#444")
wire([(830, 852), (830, 905), (1100, 905), (1100, 719), (1138, 719)], GREY, 5)
text(965, 922, "SCT013-030 → 3.5 mm jack (click 2)", 10, "middle", fill="#444")

add("</svg>")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(s))
print("written", out)
