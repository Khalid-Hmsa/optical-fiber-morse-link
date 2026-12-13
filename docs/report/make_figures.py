"""Draws the report figures into docs/report/figures/."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
import schemdraw
import schemdraw.elements as elm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = ["Segoe UI", "Segoe UI Symbol", "Cambria Math"]
plt.rcParams["font.size"] = 10

BLUE = "#156082"
DARK = "#0F4761"
LIGHT = "#DCE6F1"
PALE = "#F2F6FA"
RED = "#C0392B"
TEAL = "#2A9D8F"
AQUA = "#7FD3CF"
GREY = "#5F6B76"


def box(ax, x, y, w, h, title, sub="", fc="white", ec=BLUE, tc=DARK, fs=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.8",
                                fc=fc, ec=ec, lw=1.4))
    if sub:
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", color=tc, fontsize=fs,
                fontweight="semibold")
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", color=GREY, fontsize=fs - 1.6,
                linespacing=1.15)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", color=tc, fontsize=fs,
                fontweight="semibold")


def arrow(ax, x1, y1, x2, y2, c=DARK, lw=1.5, text=None, tdy=1.2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, mutation_scale=12, shrinkA=0, shrinkB=0))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + tdy, text, ha="center", va="bottom", fontsize=7.2, color=GREY)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)

# ------------------------------------------------------------------ 1. block diagram


def block_diagram():
    fig, ax = plt.subplots(figsize=(13, 6.4))
    ax.set_xlim(0, 130)
    ax.set_ylim(0, 64)
    ax.axis("off")

    # zones
    ax.add_patch(Rectangle((0, 34), 108, 29, fc=PALE, ec="none"))
    ax.add_patch(Rectangle((0, 1), 108, 29, fc=PALE, ec="none"))
    ax.add_patch(Rectangle((110, 1), 20, 62, fc="#E8F6F5", ec="none"))
    ax.text(1.5, 60.5, "TRANSMITTER", color=RED, fontsize=11, fontweight="bold", va="center")
    ax.text(1.5, 27.5, "RECEIVER", color=TEAL, fontsize=11, fontweight="bold", va="center")
    ax.text(120, 60.5, "CHANNEL", color=TEAL, fontsize=11, fontweight="bold", va="center", ha="center")

    # TX MCU outline
    ax.add_patch(FancyBboxPatch((25, 36.5), 58.6, 21.5, boxstyle="round,pad=0.2,rounding_size=1",
                                fc="none", ec=GREY, lw=1, ls="--"))
    ax.text(54.8, 56.6, "Arduino Uno (ATmega328P)", ha="center", color=GREY, fontsize=8.5, style="italic")

    box(ax, 2, 46, 18, 9, "Push button", "Morse key\n(dots and dashes)")
    box(ax, 2, 37, 18, 7.5, "PC control panel", "text / file / camera")
    box(ax, 27, 39, 17, 14, "Source byte", "Morse  -> 1xxxxxxx\nASCII  -> 0xxxxxxx")
    box(ax, 47, 39, 17, 14, "Hamming (7,4)\nencoder", "1 byte -> 2 x 4 bits\n-> 2 x 7-bit codewords")
    box(ax, 67, 39, 16, 14, "Framing +\nOOK", "start bit + 14 bits\n+ 3 idle bits, 100 bit/s")
    box(ax, 87, 41, 15, 10, "KY-008 laser", "650 nm, on-off")
    arrow(ax, 20, 50.5, 27, 47.5, text=None)
    arrow(ax, 20, 40.8, 27, 43)
    arrow(ax, 44, 46, 47, 46)
    arrow(ax, 64, 46, 67, 46)
    arrow(ax, 83.6, 46, 87, 46)
    arrow(ax, 102, 46, 112, 46, c=RED, lw=2.2, text="light")

    # channel
    box(ax, 112, 41, 16, 10, "SC adapter", "aqua, multimode", fc="white", ec=TEAL)
    ax.add_patch(FancyBboxPatch((114.5, 16), 11, 22, boxstyle="round,pad=0.2,rounding_size=1.5",
                                fc=AQUA, ec=TEAL, lw=1.4))
    ax.text(120, 31, "OM3", ha="center", va="center", fontsize=11, fontweight="bold", color=DARK)
    ax.text(120, 24.5, "50/125 µm\ngraded-index\nmultimode\n1 m patch\ncord", ha="center", va="center",
            fontsize=7.8, color=DARK, linespacing=1.2)
    box(ax, 112, 3, 16, 10, "SC adapter", "aqua, multimode", fc="white", ec=TEAL)
    arrow(ax, 120, 41, 120, 38.3, c=RED, lw=2.2)
    arrow(ax, 120, 15.7, 120, 13, c=RED, lw=2.2)

    # RX MCU outline
    ax.add_patch(FancyBboxPatch((44.5, 2.5), 46.3, 21.5, boxstyle="round,pad=0.2,rounding_size=1",
                                fc="none", ec=GREY, lw=1, ls="--"))
    ax.text(68.2, 22.6, "Custom ATmega328P receiver board", ha="center", color=GREY, fontsize=8.5,
            style="italic")
    arrow(ax, 112, 8, 109, 8, c=RED, lw=2.2)
    box(ax, 93.5, 3, 15.5, 14, "3DU33", "silicon NPN\nphototransistor\n+ load resistor R_L")
    box(ax, 77, 5, 14, 14, "ADC + timing", "1.1 V reference\nthreshold, 3 samples\nper bit")
    box(ax, 61, 5, 14, 14, "Hamming (7,4)\ndecoder", "syndrome\n-> fix 1 bit\nper codeword")
    box(ax, 46, 5, 13, 14, "Byte decoder", "Morse -> letter\nASCII -> character")
    box(ax, 23, 13, 17, 8.5, "16x2 LCD", "pattern, letter,\nbits fixed, text")
    box(ax, 23, 2.5, 17, 8.5, "PC control panel", "via CP2102\nUSB-serial")
    arrow(ax, 93.5, 10, 91, 10)
    arrow(ax, 77, 12, 75, 12)
    arrow(ax, 61, 12, 59, 12)
    arrow(ax, 46, 13.5, 40, 16.5)
    arrow(ax, 46, 9.5, 40, 7)
    save(fig, "fig_block_diagram.png")

# ------------------------------------------------------------------ 2. fiber structure + acceptance cone


def fiber_structure():
    fig = plt.figure(figsize=(12, 4.2))
    a1 = fig.add_axes([0.0, 0.0, 0.28, 1.0])
    a1.set_aspect("equal")
    a1.axis("off")
    for r, fc, lbl in [(200, "#2FB5AD", "jacket\n(aqua = OM3)"), (125, "#E8E8E8", "coating 250 µm"),
                       (62.5, "#CFE3F3", "cladding 125 µm"), (25, "#F6B5B5", "core 50 µm")]:
        a1.add_patch(Circle((0, 0), r, fc=fc, ec=GREY, lw=0.8))
    a1.set_xlim(-210, 210)
    a1.set_ylim(-260, 230)
    a1.annotate("core 50 µm", xy=(0, 0), xytext=(-200, -238), fontsize=8.5, color=DARK,
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    a1.annotate("cladding 125 µm", xy=(45, -30), xytext=(-20, -238), fontsize=8.5, color=DARK,
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    a1.text(0, 212, "Cross-section (not to scale)", ha="center", fontsize=9, color=GREY, style="italic")

    a2 = fig.add_axes([0.31, 0.08, 0.69, 0.86])
    a2.axis("off")
    a2.set_xlim(-28, 100)
    a2.set_ylim(-14, 14)
    a2.add_patch(Rectangle((0, -10), 100, 20, fc="#CFE3F3", ec=GREY, lw=0.8))
    # graded index: shade the core darker in the middle
    for i in range(30):
        y = 5 * (1 - i / 30)
        a2.add_patch(Rectangle((0, -y), 100, 2 * y, fc=(0.96, 0.45 + 0.012 * i, 0.45 + 0.012 * i, 0.10), ec="none"))
    a2.plot([0, 100], [5, 5], color=GREY, lw=0.6, ls="--")
    a2.plot([0, 100], [-5, -5], color=GREY, lw=0.6, ls="--")
    x = np.linspace(0, 100, 600)
    a2.plot(x, 3.8 * np.sin(2 * np.pi * x / 34), color=RED, lw=1.6)
    a2.plot(x, 2.0 * np.sin(2 * np.pi * x / 34 + 1.3), color="#E67E22", lw=1.3)
    a2.plot(x, 0 * x, color="#8E1B10", lw=1.2)
    # acceptance cone
    th = np.deg2rad(11.5)
    L = 24
    a2.add_patch(Polygon([[0, 0], [-L, L * np.tan(th)], [-L, -L * np.tan(th)]], closed=True,
                         fc=(0.75, 0.22, 0.17, 0.12), ec=RED, lw=1, ls="--"))
    a2.annotate("", xy=(0, 2.5), xytext=(-L, 2.5 + L * np.tan(th) * 0.95),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.4))
    a2.text(-L + 1, -8.6, "acceptance cone\nθa = sin⁻¹(NA) ≈ 11.5°", fontsize=8.5, color=RED)
    a2.text(50, 11.3, "cladding  n₂", ha="center", fontsize=9, color=DARK)
    a2.text(50, -13.2, "core: refractive index highest at the centre (graded index), n₁ ≈ 1.48", ha="center",
            fontsize=8.5, color=DARK)
    a2.text(101, 0, " 50 µm\n core", va="center", fontsize=8, color=GREY)
    save(fig, "fig_fiber.png")

# ------------------------------------------------------------------ 3. circuits


def tx_circuit():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=11, font="Segoe UI", lw=1.3)
        uno = elm.Ic(pins=[elm.IcPin(name="D8", side="right", slot="3/3"),
                           elm.IcPin(name="D2", side="right", slot="1/3"),
                           elm.IcPin(name="GND", side="bottom", slot="1/1"),
                           elm.IcPin(name="", side="left", slot="1/1", anchorname="USB")],
                     size=(4.4, 4), label="Arduino Uno\n(transmitter)", lblsize=12).anchor("center")
        d += uno
        d += elm.Line().right(3).at(uno.D8).label("signal", loc="top")
        laser = elm.Ic(pins=[elm.IcPin(name="S", side="left", slot="2/3", anchorname="S"),
                             elm.IcPin(name="−", side="left", slot="1/3", anchorname="M")],
                       size=(3.6, 2.2), label="   KY-008\n   650 nm laser", lblsize=11).anchor("S")
        d += laser
        d += elm.Line().left(0.8).at(laser.M)
        d += elm.Ground()
        d += elm.Line().right(1.6).at(uno.D2)
        d += elm.Button().down().label("push button\n(Morse key)", loc="bottom", ofst=0.3)
        d += elm.Ground()
        d += elm.Line().down(0.6).at(uno.GND)
        d += elm.Ground()
        d += elm.Line().left(2.2).at(uno.USB).label("USB", loc="top")
        d += elm.Dot(open=True).label("to PC", loc="left")
        d.save(os.path.join(OUT, "fig_tx_circuit.png"), dpi=220)


def rx_circuit():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=11, font="Segoe UI", lw=1.3)
        d += elm.Vdd().label("+5 V")
        q = elm.NpnPhoto().anchor("collector").label("3DU33\nphoto-\ntransistor", loc="right", ofst=(0.2, 0))
        d += q
        d += elm.Line().down(0.6).at(q.emitter)
        d += (node := elm.Dot())
        d += elm.Resistor().down().label("R_L  220 kΩ\n(1 MΩ for\nweak light)", loc="bottom")
        d += elm.Ground()
        d += elm.Line().right(2.2).at(node.center)
        mcu = elm.Ic(pins=[elm.IcPin(name="A0", side="left", slot="4/4", anchorname="A0"),
                           elm.IcPin(name="D2-D7", side="right", slot="4/4", anchorname="LCD"),
                           elm.IcPin(name="RX / TX", side="right", slot="2/4", anchorname="SER"),
                           elm.IcPin(name="RESET", side="right", slot="1/4", anchorname="RST")],
                     size=(3.6, 4.2), label="ATmega328P\n16 MHz\n(receiver board)", lblsize=11).anchor("A0")
        d += mcu
        d += elm.Line().right(3.2).at(mcu.LCD).label("RS, E, D4-D7", loc="top")
        d += elm.Ic(pins=[elm.IcPin(name="", side="left", slot="1/1", anchorname="IN")],
                    size=(2.6, 1.2), label="16x2 LCD").anchor("IN")
        d += elm.Line().right(3.2).at(mcu.SER).label("TXD / RXD", loc="top")
        cp = elm.Ic(pins=[elm.IcPin(name="", side="left", slot="2/2", anchorname="IN"),
                          elm.IcPin(name="DTR", side="left", slot="1/2", anchorname="DTR")],
                    size=(2.6, 1.6), label="   CP2102\n   USB-serial").anchor("IN")
        d += cp
        d += elm.Line().left(0.5).at(cp.DTR)
        d += elm.Capacitor().down().label("100 nF", loc="bottom")
        d += elm.Line().tox(mcu.RST)
        d += elm.Line().to(mcu.RST)
        d.save(os.path.join(OUT, "fig_rx_circuit.png"), dpi=220)
# ------------------------------------------------------------------ 4. frame timing


def frame_timing():
    bits = [1] + [0, 1, 0, 0, 1, 0, 1] + [0, 0, 0, 1, 1, 1, 1] + [0, 0, 0]
    fig, ax = plt.subplots(figsize=(12, 3.3))
    ax.axis("off")
    ax.set_xlim(-2.5, 20)
    ax.set_ylim(-2.6, 2.2)
    xs, ys = [-1.5, 0], [0, 0]
    for k, b in enumerate(bits):
        xs += [k, k + 1]
        ys += [b, b]
    xs.append(19.5)
    ys.append(0)
    ax.plot(xs, ys, drawstyle="steps-post", color=RED, lw=2)
    for k in range(19):
        ax.plot([k, k], [-0.15, 1.25], color="#D0D7DE", lw=0.6, zorder=0)
    for k, b in enumerate(bits):
        ax.text(k + 0.5, 1.35, str(b), ha="center", fontsize=10, color=DARK, fontweight="semibold")

    def span(a, b, label, color):
        ax.add_patch(Rectangle((a, -1.15), b - a, 0.7, fc=color, ec="white"))
        ax.text((a + b) / 2, -0.8, label, ha="center", va="center", fontsize=9, color="white", fontweight="semibold")
    span(0, 1, "start", GREY)
    span(1, 8, "codeword 1  (high half 0100)", BLUE)
    span(8, 15, "codeword 2  (low half 0001)", DARK)
    span(15, 18, "idle (dark)", "#9AA5B1")
    ax.text(-1.5, 1.0, "laser ON", fontsize=8.5, color=GREY, ha="left")
    ax.text(-1.5, 0.12, "OFF", fontsize=8.5, color=GREY, ha="left")
    ax.annotate("", xy=(1, -1.7), xytext=(0, -1.7), arrowprops=dict(arrowstyle="<->", color=GREY, lw=1))
    ax.text(0.5, -2.2, "1 bit = 10 ms", ha="center", fontsize=8.5, color=GREY)
    ax.annotate("", xy=(18, -1.7), xytext=(1.6, -1.7), arrowprops=dict(arrowstyle="<->", color=GREY, lw=1))
    ax.text(10, -2.2, "one character = 18 bit times = 180 ms   (typed letter 'A' = 0x41 = 0100 0001)",
            ha="center", fontsize=8.5, color=GREY)
    save(fig, "fig_frame.png")

# ------------------------------------------------------------------ 5. Hamming example flow


def hamming_flow():
    fig, ax = plt.subplots(figsize=(12, 4.4))
    ax.axis("off")
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 44)

    def cells(x, y, s, colors, w=3.2, h=4.4, fs=11):
        for i, ch in enumerate(s):
            ax.add_patch(Rectangle((x + i * w, y), w, h, fc=colors[i], ec="white", lw=1.2))
            ax.text(x + i * w + w / 2, y + h / 2, ch, ha="center", va="center", fontsize=fs,
                    color="white" if colors[i] != "white" else DARK, fontweight="semibold")

    D, P, E = BLUE, "#8DB3D3", RED
    ax.text(2, 39.5, "Transmitter", fontsize=11, color=RED, fontweight="bold")
    ax.text(2, 33.5, "'A' = 0x41", fontsize=11, color=DARK)
    cells(20, 31.5, "01000001", [D] * 8)
    ax.text(20, 37.2, "8 data bits", fontsize=8.5, color=GREY)
    arrow(ax, 47, 33.7, 53, 33.7)
    ax.text(55, 37.2, "d1 d2 d3 d4 | c5 c6 c7", fontsize=8.5, color=GREY)
    cells(55, 31.5, "0100101", [D] * 4 + [P] * 3)
    cells(80, 31.5, "0001111", [D] * 4 + [P] * 3)
    ax.text(104, 33.7, "14 bits on\nthe fiber", fontsize=8.5, color=GREY, va="center")

    ax.text(2, 21.5, "Fiber", fontsize=11, color=TEAL, fontweight="bold")
    ax.text(20, 21.5, "noise flips one bit (r2):", fontsize=10, color=DARK, va="center")
    cells(55, 19.3, "0000101", [D, E, D, D, P, P, P])
    cells(80, 19.3, "0001111", [D] * 4 + [P] * 3)

    ax.text(2, 9.5, "Receiver", fontsize=11, color=TEAL, fontweight="bold")
    ax.text(20, 11.6, "syndrome:  S1 = r2⊕r3⊕r4⊕r5 = 1", fontsize=9.5, color=DARK)
    ax.text(20, 8.3, "                 S2 = r1⊕r3⊕r4⊕r6 = 0", fontsize=9.5, color=DARK)
    ax.text(20, 5.0, "                 S3 = r1⊕r2⊕r4⊕r7 = 1", fontsize=9.5, color=DARK)
    ax.text(55, 9.5, "S = 101  ->  table says bit 2 is wrong  ->  flip it back", fontsize=10, color=DARK,
            va="center")
    cells(55, 1.2, "0100", [D] * 4)
    cells(80, 1.2, "0001", [D] * 4)
    ax.text(95, 3.4, "->  0x41 = 'A'  ✓", fontsize=11, color=TEAL, fontweight="semibold", va="center")
    for y in (28.2, 16.6):
        ax.plot([2, 118], [y, y], color="#D0D7DE", lw=0.8)
    save(fig, "fig_hamming.png")

# ------------------------------------------------------------------ 6. Morse byte


def morse_byte():
    fig, ax = plt.subplots(figsize=(11, 2.4))
    ax.axis("off")
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 22)
    rows = [("typed 'A'  (ASCII 0x41)", "01000001", [GREY] + [BLUE] * 7, "0 = ASCII"),
            ("keyed  .-  (Morse A, 0x85)", "10000101", [RED] + ["#B9C3CC"] * 4 + [DARK] + [BLUE] * 2, "1 = Morse")]
    for r, (lbl, s, cols, flag) in enumerate(rows):
        y = 12 - r * 10
        ax.text(1, y + 2.2, lbl, fontsize=10.5, color=DARK, va="center")
        for i, ch in enumerate(s):
            ax.add_patch(Rectangle((38 + i * 5, y), 5, 4.4, fc=cols[i], ec="white"))
            ax.text(40.5 + i * 5, y + 2.2, ch, ha="center", va="center", color="white", fontsize=11,
                    fontweight="semibold")
        ax.text(81, y + 2.2, "top bit: " + flag, fontsize=9.5, color=GREY, va="center")
    ax.text(48, 0.3, "padding", fontsize=8.5, color=GREY, ha="center")
    ax.text(65.5, 0.3, "marker", fontsize=8.5, color=GREY, ha="center")
    ax.text(73, 0.3, ". -", fontsize=8.5, color=GREY, ha="center")
    save(fig, "fig_morse_byte.png")

# ------------------------------------------------------------------ 7. camera -> OCR -> link


def ocr_pipeline():
    fig, ax = plt.subplots(figsize=(13, 4.0))
    ax.set_xlim(0, 130)
    ax.set_ylim(2, 46)
    ax.axis("off")
    ax.add_patch(Rectangle((19, 17), 80, 28, fc=PALE, ec="none"))
    ax.text(59, 42.6, "RapidOCR  (PP-OCR models in ONNX format, run by onnxruntime on the laptop CPU)",
            ha="center", color=GREY, fontsize=8.8, style="italic")
    box(ax, 1, 20, 15.5, 16, "Laptop camera", "OpenCV\n640 x 480 colour\nframe (BGR)")
    box(ax, 21, 20, 17, 16, "1. Text detection", "DBNet: probability\nmap of 'text' pixels\n-> boxes around lines")
    box(ax, 41.5, 20, 17, 16, "2. Crop + rotate", "each box is cut out\nand straightened\nto a fixed height")
    box(ax, 62, 20, 17, 16, "3. Direction", "classifier: is the\nline upside down?\n(0° / 180°)")
    box(ax, 82, 20, 15.5, 16, "4. Recognition", "CRNN/SVTR network\n+ CTC decoding\n-> characters")
    box(ax, 102, 20, 13.5, 16, "Check / edit", "user corrects\nmisread letters")
    box(ax, 119, 20, 10.5, 16, "Send", "same path\nas a .txt\nfile")
    for x1, x2 in [(16.5, 21), (38, 41.5), (58.5, 62), (79, 82), (97.5, 102), (115.5, 119)]:
        arrow(ax, x1, 28, x2, 28)
    ax.text(120, 18.2, "ASCII bytes -> Hamming (7,4)\n-> laser -> fiber -> receiver",
            ha="center", va="top", fontsize=8.2, color=RED, linespacing=1.25)
    ax.text(59, 11, "Capture freezes one frame; the four OCR steps run in a background thread "
            "(about 2 s on this laptop, 4 s the first time while the models load).",
            ha="center", fontsize=9, color=DARK)
    ax.text(59, 6, "Output: a list of text lines with a confidence score each, top to bottom.",
            ha="center", fontsize=9, color=GREY)
    save(fig, "fig_ocr_pipeline.png")


if __name__ == "__main__":
    ocr_pipeline()
    block_diagram()
    fiber_structure()
    tx_circuit()
    rx_circuit()
    frame_timing()
    hamming_flow()
    morse_byte()
    print("figures written to", OUT)
