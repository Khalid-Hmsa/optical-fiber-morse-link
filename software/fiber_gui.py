"""
Optical Fiber Link - control panel for the transmitter (Uno) and the receiver board.

    python fiber_gui.py          real boards (pip install pyserial)
    python fiber_gui.py --demo   no hardware: both boards are simulated

It only talks to the firmware over serial, exactly like the serial monitor does:
    TX: text lines, /on, /off, /err 0|1|2, /nl        RX: /align, /th <n>, /clear
"""

import os
import queue
import random
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import serial
    import serial.tools.list_ports
except ImportError:                       # demo mode still works without pyserial
    serial = None

BAUD = 57600
CHAR_TIME = 0.18                          # 18 bit times of 10 ms per character
CHUNK = 60                                # the transmitter's line buffer holds 63 characters

# ----------------------------------------------------------------------------- look

BG = "#0d1117"
CARD = "#161b22"
FIELD = "#0f141a"
BORDER = "#2a313c"
TEXT = "#e6edf3"
MUTED = "#8b949e"
RED = "#ff5a5f"           # laser
TEAL = "#2dd4bf"          # fiber / receiver
AMBER = "#f2b84b"
GREEN = "#3fb950"

F_TITLE = ("Segoe UI Semibold", 17)
F_H = ("Segoe UI Semibold", 12)
F_SEC = ("Segoe UI Semibold", 9)
F_BODY = ("Segoe UI", 10)
F_SMALL = ("Segoe UI", 9)
F_BTN = ("Segoe UI Semibold", 10)
F_MONO = ("Consolas", 10)
F_BIG = ("Consolas", 26, "bold")

BUTTON_KINDS = {               # background, hover, text
    "normal": ("#262d38", "#313a47", TEXT),
    "red": ("#5c1f22", "#7a2a2e", "#ffd6d7"),
    "teal": ("#134e48", "#1a675f", "#ccfbf1"),
    "selected": (TEAL, "#5eead4", "#04201d"),
    "selred": (RED, "#ff7d81", "#2a0506"),
    "disabled": ("#1b2028", "#1b2028", "#4b535d"),
}


class FlatButton(tk.Label):
    def __init__(self, master, text, command, kind="normal", **kw):
        super().__init__(master, text=text, font=F_BTN, padx=14, pady=6, cursor="hand2", **kw)
        self.command = command
        self.enabled = True
        self.kind = kind
        self._paint(False)
        self.bind("<Enter>", lambda e: self._paint(True))
        self.bind("<Leave>", lambda e: self._paint(False))
        self.bind("<Button-1>", self._click)

    def _paint(self, hover):
        bg, hv, fg = BUTTON_KINDS[self.kind if self.enabled else "disabled"]
        self.configure(bg=hv if hover and self.enabled else bg, fg=fg)

    def _click(self, _):
        if self.enabled and self.command:
            self.command()

    def set_kind(self, kind):
        self.kind = kind
        self._paint(False)

    def set_enabled(self, on):
        self.enabled = on
        self.configure(cursor="hand2" if on else "arrow")
        self._paint(False)


class Toggle(tk.Canvas):
    """iOS-style switch."""

    def __init__(self, master, command, color=TEAL):
        super().__init__(master, width=46, height=24, bg=CARD, highlightthickness=0, cursor="hand2")
        self.on = False
        self.color = color
        self.command = command
        self.bind("<Button-1>", lambda e: self.set(not self.on, notify=True))
        self._draw()

    def _draw(self):
        self.delete("all")
        c = self.color if self.on else "#3a424e"
        self.create_oval(2, 2, 22, 22, fill=c, outline=c)
        self.create_oval(24, 2, 44, 22, fill=c, outline=c)
        self.create_rectangle(12, 2, 34, 22, fill=c, outline=c)
        x = 25 if self.on else 3
        self.create_oval(x, 3, x + 18, 21, fill="#ffffff", outline="")

    def set(self, on, notify=False):
        self.on = on
        self._draw()
        if notify:
            self.command(on)


class CameraWindow(tk.Toplevel):
    """Laptop camera -> Capture -> OCR (RapidOCR) -> check/edit the text -> Send over the link.

    pip install opencv-python rapidocr     (https://github.com/RapidAI/RapidOCR)
    """
    _ocr = None                                  # loaded once, the first load takes a few seconds

    def __init__(self, app):
        super().__init__(app, bg=CARD, padx=14, pady=12)
        self.app = app
        self.title("Read text from camera")
        self.cam = None
        self.frame = None
        self.frozen = False
        self.view = tk.Label(self, bg=FIELD, width=80, height=20, fg=MUTED, font=F_BODY,
                             text="opening camera...")
        self.view.pack()
        row = tk.Frame(self, bg=CARD)
        row.pack(fill="x", pady=8)
        self.b_cap = FlatButton(row, "Capture", self.capture, "red")
        self.b_cap.pack(side="left")
        self.b_retake = FlatButton(row, "Retake", self.retake)
        self.b_retake.pack(side="left", padx=8)
        self.b_retake.set_enabled(False)
        self.status = tk.Label(row, text="", font=F_SMALL, bg=CARD, fg=MUTED)
        self.status.pack(side="left", padx=6)
        self.b_send = FlatButton(row, "Send", self.send, "red")
        self.b_send.pack(side="right")
        self.b_send.set_enabled(False)
        tk.Label(self, text="TEXT FOUND (you can edit it before sending)", font=F_SEC, bg=CARD,
                 fg=MUTED).pack(anchor="w", pady=(4, 4))
        self.text = textbox(self, 5, F_MONO)
        self.text.configure(state="normal")
        self.text.pack(fill="x")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(50, self._open)

    def _open(self):
        try:
            import cv2
            from PIL import Image, ImageTk          # noqa: F401  (checked here, used below)
        except ImportError:
            self.view.configure(text="Missing packages:\npip install opencv-python pillow rapidocr")
            self.b_cap.set_enabled(False)
            return
        self.cv2 = cv2
        self.cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cam.isOpened():
            self.view.configure(text="No camera found (or another program is using it).")
            self.b_cap.set_enabled(False)
            return
        self._tick()

    def _tick(self):
        if self.cam is None:
            return
        if not self.frozen:
            ok, frame = self.cam.read()
            if ok:
                self.frame = frame
                self._show(frame)
        self.after(30, self._tick)

    def _show(self, frame):
        from PIL import Image, ImageTk
        rgb = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb)
        im.thumbnail((640, 480))
        self.photo = ImageTk.PhotoImage(im)
        self.view.configure(image=self.photo, width=im.width, height=im.height, text="")

    def capture(self):
        if self.frame is None:
            return
        self.frozen = True
        shot = self.frame.copy()
        self.b_cap.set_enabled(False)
        self.b_retake.set_enabled(False)
        self.status.configure(text="reading text...", fg=AMBER)
        threading.Thread(target=self._read, args=(shot,), daemon=True).start()

    def _read(self, img):
        try:
            if CameraWindow._ocr is None:
                from rapidocr import RapidOCR
                CameraWindow._ocr = RapidOCR()
            res = CameraWindow._ocr(img)
            lines = list(res.txts or [])
            err = None
        except Exception as e:                   # missing package, bad image...
            lines, err = [], str(e)
        self.app.ui.put(lambda: self._got(lines, err))

    def _got(self, lines, err):
        if not self.winfo_exists():
            return
        self.b_retake.set_enabled(True)
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "\n".join(lines))
        if err:
            self.status.configure(text="OCR failed: " + err, fg=RED)
        elif not lines:
            self.status.configure(text="no text found - try again closer / with more light", fg=AMBER)
        else:
            self.status.configure(text="found %d line(s)" % len(lines), fg=GREEN)
        self.b_send.set_enabled(bool(lines))

    def retake(self):
        self.frozen = False
        self.b_cap.set_enabled(True)
        self.b_send.set_enabled(False)
        self.status.configure(text="", fg=MUTED)

    def send(self):
        text = self.text.get("1.0", "end").strip()
        if not text:
            return
        if not self.app.tx.ready or self.app.sending:
            self.status.configure(text="transmitter not connected (or busy)", fg=RED)
            return
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        self.app._start_job(lines, "camera text")
        self.close()

    def close(self):
        if self.cam is not None:
            self.cam.release()
            self.cam = None
        self.app.cam_win = None
        self.destroy()


def card(master, title, accent):
    outer = tk.Frame(master, bg=BORDER)
    inner = tk.Frame(outer, bg=CARD, padx=16, pady=12)
    inner.pack(fill="both", expand=True, padx=1, pady=1)
    head = tk.Frame(inner, bg=CARD)
    head.pack(fill="x")
    tk.Frame(head, bg=accent, width=5, height=22).pack(side="left", padx=(0, 10))
    tk.Label(head, text=title, font=F_H, bg=CARD, fg=TEXT).pack(side="left")
    return outer, inner, head


def section(master, title):
    tk.Label(master, text=title.upper(), font=F_SEC, bg=CARD, fg=MUTED).pack(anchor="w", pady=(12, 4))
    f = tk.Frame(master, bg=CARD)
    f.pack(fill="x")
    return f


def textbox(master, height, font=F_MONO, fg=TEXT):
    t = tk.Text(master, height=height, bg=FIELD, fg=fg, insertbackground=TEXT, relief="flat",
                font=font, wrap="word", highlightthickness=1, highlightbackground=BORDER,
                highlightcolor=BORDER, padx=8, pady=6)
    t.configure(state="disabled")
    return t


def append(t, s, tag=None, limit=None):
    t.configure(state="normal")
    t.insert("end", s, tag)
    if limit and int(t.index("end-1c").split(".")[0]) > limit:
        t.delete("1.0", "%d.0" % (int(t.index("end-1c").split(".")[0]) - limit))
    t.see("end")
    t.configure(state="disabled")

# ----------------------------------------------------------------------------- coding helpers (same as the firmware)


def hamming_encode(nibble):
    d1, d2, d3, d4 = (nibble >> 3) & 1, (nibble >> 2) & 1, (nibble >> 1) & 1, nibble & 1
    return [d1, d2, d3, d4, d2 ^ d3 ^ d4, d1 ^ d3 ^ d4, d1 ^ d2 ^ d4]


def hamming_decode(r):
    r = list(r)
    s1 = r[1] ^ r[2] ^ r[3] ^ r[4]
    s2 = r[0] ^ r[2] ^ r[3] ^ r[5]
    s3 = r[0] ^ r[1] ^ r[3] ^ r[6]
    pos = [0, 7, 6, 1, 5, 2, 3, 4][(s1 << 2) | (s2 << 1) | s3]
    if pos:
        r[pos - 1] ^= 1
    return (r[0] << 3) | (r[1] << 2) | (r[2] << 1) | r[3], pos != 0


MORSE = {".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F", "--.": "G",
         "....": "H", "..": "I", ".---": "J", "-.-": "K", ".-..": "L", "--": "M", "-.": "N",
         "---": "O", ".--.": "P", "--.-": "Q", ".-.": "R", "...": "S", "-": "T", "..-": "U",
         "...-": "V", ".--": "W", "-..-": "X", "-.--": "Y", "--..": "Z", "-----": "0",
         ".----": "1", "..---": "2", "...--": "3", "....-": "4", ".....": "5", "-....": "6",
         "--...": "7", "---..": "8", "----.": "9"}


def pack_morse(code):
    v = 1
    for s in code:
        v = (v << 1) | (s == "-")
    return 0x80 | v


def morse_of_byte(b):
    v = b & 0x7F
    if v <= 1:
        return ""
    n = v.bit_length() - 1
    return "".join("-" if (v >> (n - 1 - i)) & 1 else "." for i in range(n))


def bits(v, n):
    return format(v, "0%db" % n)

# ----------------------------------------------------------------------------- serial links


class SerialLink:
    def __init__(self):
        self.q = queue.Queue()
        self.ser = None
        self.alive = False

    def open(self, port):
        self.ser = serial.Serial(port, BAUD, timeout=0.05)
        self.alive = True
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while self.alive:
            try:
                data = self.ser.read(256)
            except Exception:
                self.q.put(None)
                break
            if data:
                self.q.put(data.decode("ascii", "replace"))

    def write(self, text):
        if self.ser:
            self.ser.write(text.encode("ascii", "replace"))

    def close(self):
        self.alive = False
        try:
            self.ser.close()
        except Exception:
            pass
        self.ser = None


class FakeBoard:
    """Base of the simulated boards used by --demo."""

    def __init__(self):
        self.q = queue.Queue()
        self.buf = ""
        self.cmds = queue.Queue()
        threading.Thread(target=self._worker, daemon=True).start()

    def open(self, port):
        time.sleep(0.3)
        self.boot()

    def close(self):
        pass

    def emit(self, s):
        self.q.put(s)

    def write(self, text):
        self.buf += text
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            self.cmds.put(line.strip("\r"))

    def _worker(self):
        while True:
            self.handle(self.cmds.get())


class FakeRX(FakeBoard):
    def __init__(self):
        super().__init__()
        self.tx = None
        self.th = 6
        self.aligning = False

    def boot(self):
        self.emit("RECEIVER ready.\r\nCommands: /align  /th <n>  /clear\r\nThreshold is %d\r\n" % self.th)

    def write(self, text):
        if self.aligning:              # any input stops alignment, like the firmware
            self.aligning = False
            return
        super().write(text)

    def handle(self, line):
        if line == "/align":
            self.aligning = True
            self.emit("ALIGN: live light reading. Press Enter to stop.\r\n")
            peak = 0
            while self.aligning:
                v = max(0, int(random.gauss(14, 2))) if self.tx.laser else random.choice([0, 0, 0, 1])
                peak = max(peak, v)
                self.emit("Light: %d   peak: %d   (%d mV)\r\n" % (v, peak, v * 1100 // (1023 * 8)))
                time.sleep(0.25)
            self.emit("ALIGN stopped. Peak was %d. Suggested threshold (half the peak): /th %d\r\n" % (peak, peak // 2))
        elif line.startswith("/th "):
            self.th = int(line[4:])
            self.emit("Threshold set to %d\r\n" % self.th)
        elif line == "/clear":
            self.emit("Cleared\r\n")
        elif line:
            self.emit("Commands: /align  /th <n>  /clear\r\nThreshold is %d\r\n" % self.th)

    def receive(self, code14):
        hi, f1 = hamming_decode(code14[:7])
        lo, f2 = hamming_decode(code14[7:])
        c = (hi << 4) | lo
        fixes = f1 + f2
        if c & 0x80:
            m = morse_of_byte(c)
            if (c & 0x7F) == 1:
                s = "Received Morse: (word space)"
            else:
                s = "Received Morse: %s  = %s" % (m, MORSE.get(m, "?"))
        elif 32 <= c <= 126:
            s = "Received: '%s'" % chr(c)
        else:
            s = "Received: byte 0x%X" % c
        if fixes:
            s += "   (Hamming fixed %d bit%s)" % (fixes, "" if fixes == 1 else "s")
        self.emit(s + "\r\n")


class FakeTX(FakeBoard):
    def __init__(self, rx, speed=1.0):
        super().__init__()
        self.rx = rx
        rx.tx = self
        self.laser = False
        self.err = 0
        self.speed = speed
        self.morse = ""

    def boot(self):
        self.emit("TRANSMITTER ready. Key Morse on the button, or type text and press Enter.\r\n"
                  "Commands: /on  /off  /err 0|1|2\r\n")

    def send(self, b):
        code = hamming_encode(b >> 4) + hamming_encode(b & 0x0F)
        for half in (0, 7):
            for k in random.sample(range(7), self.err):
                code[half + k] ^= 1
        time.sleep(CHAR_TIME * self.speed)
        self.rx.receive(code)

    def handle(self, line):
        if line == "/on":
            self.laser = True
            self.emit("Laser ON (type /off to stop)\r\n")
        elif line == "/off":
            self.laser = False
            self.emit("Laser OFF\r\n")
        elif re.fullmatch(r"/err [012]", line):
            self.err = int(line[5])
            self.emit("Error injection: %d bit(s) flipped in every 7-bit codeword\r\n" % self.err)
        elif line == "/nl":
            self.send(10)
            self.emit("Sent: new line\r\n")
        elif line.startswith("~"):                      # simulated button
            self.key(line[1:])
        elif line.startswith("/"):
            self.emit("Commands: /on  /off  /err 0|1|2  /nl   - anything else is sent as text\r\n")
        elif line:
            self.emit("Sending: %s\r\n" % line)
            for ch in line:
                if ord(ch) < 0x80:
                    self.send(ord(ch))
            self.emit("Done\r\n")

    def key(self, what):
        if what in (".", "-"):
            self.morse += what
            self.emit(what)
        elif what in ("end", "space") and self.morse:
            code, self.morse = self.morse, ""
            if len(code) > 6:
                self.emit("   too long (max 6), nothing sent\r\n")
            else:
                self.emit("   (%s)   sent as Morse\r\n" % MORSE.get(code, "?"))
                self.send(pack_morse(code))
        if what == "space":
            self.emit("(word space)   sent as Morse\r\n")
            self.send(0x81)

# ----------------------------------------------------------------------------- one board in the GUI


class Board:
    """Connection state + line splitting for one board."""

    def __init__(self, app, name, fake=None):
        self.app = app
        self.name = name
        self.fake = fake
        self.link = None
        self.partial = ""
        self.ready = False
        self.pending = []
        self.on_line = None
        self.on_partial = None
        self.on_state = None

    @property
    def connected(self):
        return self.link is not None

    def connect(self, port):
        self.link = self.fake if self.fake else SerialLink()
        self.ready = False
        self.partial = ""
        try:
            self.link.open(port)
        except Exception as e:
            self.link = None
            messagebox.showerror("Could not open " + port, str(e))
            return
        self.app.after(3000, self._mark_ready)          # opening the port resets the board
        self.on_state("connecting")

    def _mark_ready(self):
        if self.connected and not self.ready:
            self.ready = True
            for t in self.pending:
                self.link.write(t)
            self.pending = []
            self.on_state("ready")

    def disconnect(self):
        if self.link and not self.fake:
            self.link.close()
        self.link = None
        self.ready = False
        self.on_state("off")

    def send(self, line):
        if not self.connected:
            return False
        if not self.ready:
            self.pending.append(line + "\n")
        else:
            self.link.write(line + "\n")
        self.app.log(self, "> " + line if line else "> (Enter)", "out")
        return True

    def poll(self):
        if not self.link:
            return
        try:
            while True:
                chunk = self.link.q.get_nowait()
                if chunk is None:
                    self.disconnect()
                    self.app.log(self, "! port closed", "err")
                    return
                self.partial += chunk
                while "\n" in self.partial:
                    line, self.partial = self.partial.split("\n", 1)
                    line = line.rstrip("\r")
                    if "ready" in line and not self.ready:
                        self.app.after(200, self._mark_ready)
                    self.app.log(self, line)
                    self.on_line(line)
                self.on_partial(self.partial)
        except queue.Empty:
            pass

# ----------------------------------------------------------------------------- the app


class App(tk.Tk):
    def __init__(self, demo=False):
        try:                                     # sharp text on scaled Windows displays
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        super().__init__()
        self.demo = demo
        self.title("Optical Fiber Link - Control Panel" + ("  (DEMO: simulated boards)" if demo else ""))
        self.configure(bg=BG)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+20+10" % (min(sw - 40, 1800), min(sh - 90, 1150)))
        self.minsize(int(sw * 0.6), int(sh * 0.6))
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.ui = queue.Queue()                 # callables from worker threads

        if demo:
            rx = FakeRX()
            tx = FakeTX(rx)
            self.rx = Board(self, "RX", rx)
            self.tx = Board(self, "TX", tx)
        else:
            self.rx = Board(self, "RX")
            self.tx = Board(self, "TX")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=FIELD, background="#262d38", foreground=TEXT,
                        arrowcolor=TEXT, bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD)
        style.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)])
        self.option_add("*TCombobox*Listbox.background", FIELD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        style.configure("Laser.Horizontal.TProgressbar", troughcolor=FIELD, background=RED,
                        bordercolor=BORDER, lightcolor=RED, darkcolor=RED)

        self._header()
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        body.columnconfigure(0, weight=1, uniform="c")
        body.columnconfigure(1, weight=1, uniform="c")
        body.rowconfigure(0, weight=1)
        self._build_tx(body)
        self._build_rx(body)

        self.tx.on_line, self.tx.on_partial, self.tx.on_state = self.tx_line, self.tx_partial, self.tx_state
        self.rx.on_line, self.rx.on_partial, self.rx.on_state = self.rx_line, lambda p: None, self.rx_state
        self.tx_state("off")
        self.rx_state("off")
        self.refresh_ports()
        self.after(30, self._poll)

    # ------------------------------------------------------------------ layout

    def _header(self):
        h = tk.Frame(self, bg=BG)
        h.pack(fill="x", padx=18, pady=(14, 12))
        logo = tk.Canvas(h, width=150, height=40, bg=BG, highlightthickness=0)
        logo.pack(side="left", padx=(0, 12))
        logo.create_oval(6, 12, 22, 28, fill=RED, outline="")
        logo.create_line(22, 20, 128, 20, fill=RED, width=3)
        for x in range(40, 120, 16):
            logo.create_line(x, 14, x + 8, 26, fill="#ff9a9d", width=2)
        logo.create_rectangle(128, 10, 144, 30, fill=TEAL, outline="")
        t = tk.Frame(h, bg=BG)
        t.pack(side="left")
        tk.Label(t, text="Optical Fiber Link", font=F_TITLE, bg=BG, fg=TEXT).pack(anchor="w")
        tk.Label(t, text="650 nm laser  ·  OM3 multimode fiber  ·  on-off keying at 100 bit/s  ·  Hamming (7,4) channel code",
                 font=F_SMALL, bg=BG, fg=MUTED).pack(anchor="w")
        FlatButton(h, "Refresh ports", self.refresh_ports).pack(side="right")
        if self.demo:
            tk.Label(h, text="DEMO MODE", font=F_SEC, bg=AMBER, fg="#2b1d00", padx=8, pady=3).pack(side="right", padx=10)

    def _conn_row(self, parent, board):
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", pady=(10, 0))
        var = tk.StringVar()
        combo = ttk.Combobox(row, textvariable=var, state="readonly", width=34, font=F_SMALL)
        combo.pack(side="left")
        btn = FlatButton(row, "Connect", lambda: self.toggle_connect(board))
        btn.pack(side="left", padx=8)
        dot = tk.Canvas(row, width=12, height=12, bg=CARD, highlightthickness=0)
        dot.pack(side="left", padx=(6, 4))
        status = tk.Label(row, text="", font=F_SMALL, bg=CARD, fg=MUTED)
        status.pack(side="left")
        board.ui = dict(var=var, combo=combo, btn=btn, dot=dot, status=status)

    def _build_tx(self, body):
        outer, c, head = card(body, "Transmitter  ·  Arduino Uno + KY-008 laser", RED)
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.laser_lbl = tk.Label(head, text="LASER OFF", font=F_SEC, bg="#262d38", fg=MUTED, padx=8, pady=2)
        self.laser_lbl.pack(side="right")
        self._conn_row(c, self.tx)

        s = section(c, "Laser (steady, for alignment)")
        self.b_on = FlatButton(s, "Laser ON", lambda: self.tx.send("/on"), "red")
        self.b_on.pack(side="left")
        self.b_off = FlatButton(s, "Laser OFF", lambda: self.tx.send("/off"))
        self.b_off.pack(side="left", padx=8)

        s = section(c, "Error injection - bits flipped in every 7-bit codeword")
        self.err_btns = []
        for n, label in enumerate(["0  (clean)", "1  (Hamming fixes it)", "2  (too many)"]):
            b = FlatButton(s, label, lambda n=n: self.tx.send("/err %d" % n))
            b.pack(side="left", padx=(0, 6))
            self.err_btns.append(b)
        self._show_err(0)

        s = section(c, "Send text")
        self.entry = tk.Entry(s, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat", font=F_BODY,
                              highlightthickness=1, highlightbackground=BORDER, highlightcolor=RED)
        self.entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry.bind("<Return>", lambda e: self.send_typed())
        self.b_send = FlatButton(s, "Send", self.send_typed, "red")
        self.b_send.pack(side="left", padx=(8, 0))

        s = section(c, "Send text from the laptop camera")
        FlatButton(s, "Open camera", self.open_camera).pack(side="left")
        tk.Label(s, text="capture a photo of printed text, check it, then send", font=F_SMALL,
                 bg=CARD, fg=MUTED).pack(side="left", padx=10)
        self.cam_win = None

        s = section(c, "Send a text file")
        self.b_browse = FlatButton(s, "Browse...", self.browse)
        self.b_browse.pack(side="left")
        self.file_lbl = tk.Label(s, text="no file chosen", font=F_SMALL, bg=CARD, fg=MUTED, anchor="w")
        self.file_lbl.pack(side="left", padx=10, fill="x", expand=True)
        self.b_cancel = FlatButton(s, "Stop", self.cancel_send)
        self.b_cancel.pack(side="right")
        self.b_sendfile = FlatButton(s, "Send file", self.send_file, "red")
        self.b_sendfile.pack(side="right", padx=6)
        p = tk.Frame(c, bg=CARD)
        p.pack(fill="x", pady=(8, 0))
        self.progress = ttk.Progressbar(p, style="Laser.Horizontal.TProgressbar", maximum=1, value=0)
        self.progress.pack(fill="x")
        self.prog_lbl = tk.Label(c, text="", font=F_SMALL, bg=CARD, fg=MUTED, anchor="w")
        self.prog_lbl.pack(fill="x", pady=(3, 0))

        # Morse key
        m = tk.Frame(c, bg=CARD)
        m.pack(fill="x", pady=(12, 4))
        tk.Label(m, text="MORSE KEY (PUSH BUTTON)", font=F_SEC, bg=CARD, fg=MUTED).pack(side="left")
        self.morse_toggle = Toggle(m, self.set_morse_mode, RED)
        self.morse_toggle.pack(side="right")
        tk.Label(m, text="Morse mode", font=F_SMALL, bg=CARD, fg=TEXT).pack(side="right", padx=8)
        self.morse_panel = tk.Frame(c, bg=CARD)
        mp = self.morse_panel
        tk.Label(mp, text="Short press = dot   ·   long press = dash   ·   hold 2 s = word space   ·   stop for 1.5 s = letter is sent",
                 font=F_SMALL, bg=CARD, fg=MUTED).pack(anchor="w")
        row = tk.Frame(mp, bg=CARD)
        row.pack(fill="x", pady=6)
        box = tk.Frame(row, bg=FIELD, highlightthickness=1, highlightbackground=BORDER)
        box.pack(side="left")
        self.key_live = tk.Label(box, text=" ", font=F_BIG, bg=FIELD, fg=RED, width=8)
        self.key_live.pack(padx=10, pady=4)
        self.key_hint = tk.Label(box, text="press the button", font=F_SMALL, bg=FIELD, fg=MUTED)
        self.key_hint.pack(pady=(0, 6))
        self.key_feed = textbox(row, 5, F_MONO)
        self.key_feed.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.key_feed.tag_configure("dim", foreground=MUTED)
        self.key_feed.tag_configure("hi", foreground=RED)
        r2 = tk.Frame(mp, bg=CARD)
        r2.pack(fill="x")
        tk.Label(r2, text="Keyed so far:", font=F_SMALL, bg=CARD, fg=MUTED).pack(side="left")
        self.keyed = tk.Label(r2, text="", font=("Consolas", 13, "bold"), bg=CARD, fg=TEXT)
        self.keyed.pack(side="left", padx=8)
        if self.demo:
            d = tk.Frame(mp, bg=CARD)
            d.pack(fill="x", pady=(6, 0))
            tk.Label(d, text="Demo button:", font=F_SMALL, bg=CARD, fg=AMBER).pack(side="left")
            for lbl, cmd in [("dot", "~."), ("dash", "~-"), ("end letter", "~end"), ("word space", "~space")]:
                FlatButton(d, lbl, lambda cmd=cmd: self.tx.send(cmd)).pack(side="left", padx=3)

        self.tx_log_anchor = tk.Frame(c, bg=CARD)
        self.tx_log_anchor.pack(fill="both", expand=True)
        tk.Label(self.tx_log_anchor, text="TRANSMITTER SERIAL", font=F_SEC, bg=CARD, fg=MUTED).pack(anchor="w", pady=(10, 4))
        self.tx_log = textbox(self.tx_log_anchor, 3, ("Consolas", 9), MUTED)
        self.tx_log.pack(fill="both", expand=True)
        for t in (self.tx_log,):
            t.tag_configure("out", foreground=RED)
            t.tag_configure("err", foreground=AMBER)
        self.sending = False
        self.cancel = threading.Event()
        self.ev_done = threading.Event()
        self.ev_nl = threading.Event()
        self.file_path = None

    def _build_rx(self, body):
        outer, c, head = card(body, "Receiver  ·  ATmega328P + 3DU33 phototransistor", TEAL)
        outer.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        self.rx_ready_lbl = tk.Label(head, text="", font=F_SEC, bg=CARD, fg=MUTED)
        self.rx_ready_lbl.pack(side="right")
        self._conn_row(c, self.rx)

        s = section(c, "Received message")
        self.msg = textbox(c, 6, ("Consolas", 13))
        self.msg.pack(fill="x")
        self.msg.tag_configure("morse", foreground=TEAL)
        self.msg.tag_configure("fixed", foreground=AMBER)
        r = tk.Frame(c, bg=CARD)
        r.pack(fill="x", pady=(6, 0))
        tk.Label(r, text="teal = sent as Morse    amber = Hamming corrected a bit", font=F_SMALL, bg=CARD, fg=MUTED).pack(side="left")
        FlatButton(r, "Clear", self.rx_clear).pack(side="right")
        FlatButton(r, "Save as .txt", self.rx_save).pack(side="right", padx=6)

        # last character
        s = section(c, "Last character - what came through the fiber")
        lc = tk.Frame(s, bg=FIELD, highlightthickness=1, highlightbackground=BORDER)
        lc.pack(fill="x")
        self.last_char = tk.Label(lc, text="–", font=("Consolas", 34, "bold"), bg=FIELD, fg=TEAL, width=3)
        self.last_char.pack(side="left", padx=(8, 4), pady=6)
        info = tk.Frame(lc, bg=FIELD)
        info.pack(side="left", fill="x", expand=True, pady=6)
        self.last_kind = tk.Label(info, text="nothing received yet", font=F_BODY, bg=FIELD, fg=TEXT, anchor="w")
        self.last_kind.pack(fill="x")
        self.last_bits = tk.Label(info, text="", font=F_MONO, bg=FIELD, fg=MUTED, anchor="w", justify="left")
        self.last_bits.pack(fill="x")
        self.last_fix = tk.Label(info, text="", font=F_SMALL, bg=FIELD, fg=AMBER, anchor="w")
        self.last_fix.pack(fill="x")

        # stats
        st = tk.Frame(c, bg=CARD)
        st.pack(fill="x", pady=(12, 0))
        self.stat = {}
        for i, (k, lbl) in enumerate([("chars", "characters"), ("morse", "Morse letters"),
                                      ("fixed", "bits corrected"), ("ber", "channel bit error rate")]):
            st.columnconfigure(i, weight=1, uniform="s")
            f = tk.Frame(st, bg=FIELD, highlightthickness=1, highlightbackground=BORDER)
            f.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            v = tk.Label(f, text="0", font=("Segoe UI Semibold", 18), bg=FIELD, fg=TEXT)
            v.pack(pady=(6, 0))
            tk.Label(f, text=lbl, font=F_SMALL, bg=FIELD, fg=MUTED).pack(pady=(0, 6))
            self.stat[k] = v
        self.n_chars = self.n_morse = self.n_fixed = 0

        # alignment
        s = section(c, "Alignment and threshold")
        self.b_align = FlatButton(s, "Start alignment", self.toggle_align, "teal")
        self.b_align.pack(side="left")
        self.align_lbl = tk.Label(s, text="light –   peak –", font=F_MONO, bg=CARD, fg=TEXT)
        self.align_lbl.pack(side="left", padx=12)
        self.bar = tk.Canvas(c, height=26, bg=FIELD, highlightthickness=1, highlightbackground=BORDER)
        self.bar.pack(fill="x", pady=(8, 0))
        self.bar.bind("<Configure>", lambda e: self._draw_bar())
        t = tk.Frame(c, bg=CARD)
        t.pack(fill="x", pady=(8, 0))
        tk.Label(t, text="Threshold", font=F_SMALL, bg=CARD, fg=MUTED).pack(side="left")
        self.th_var = tk.StringVar(value="")
        e = tk.Entry(t, textvariable=self.th_var, width=6, bg=FIELD, fg=TEXT, insertbackground=TEXT,
                     relief="flat", font=F_MONO, highlightthickness=1, highlightbackground=BORDER, highlightcolor=TEAL)
        e.pack(side="left", padx=8, ipady=4)
        e.bind("<Return>", lambda ev: self.set_th())
        FlatButton(t, "Set", self.set_th).pack(side="left")
        self.b_suggest = FlatButton(t, "Use suggested", self.use_suggested, "teal")
        self.b_suggest.pack(side="left", padx=8)
        self.b_suggest.set_enabled(False)
        self.th_now = tk.Label(t, text="", font=F_SMALL, bg=CARD, fg=MUTED)
        self.th_now.pack(side="left", padx=4)
        self.aligning = False
        self.suggested = None
        self.light = 0
        self.peak = 0
        self.threshold = None
        self._draw_bar()

        tk.Label(c, text="RECEIVER SERIAL", font=F_SEC, bg=CARD, fg=MUTED).pack(anchor="w", pady=(12, 4))
        self.rx_log = textbox(c, 3, ("Consolas", 9), MUTED)
        self.rx_log.pack(fill="both", expand=True)
        self.rx_log.tag_configure("out", foreground=TEAL)
        self.rx_log.tag_configure("err", foreground=AMBER)

    # ------------------------------------------------------------------ ports

    def refresh_ports(self):
        if self.demo:
            ports = [("DEMO-TX", "simulated transmitter"), ("DEMO-RX", "simulated receiver")]
            guess = {"TX": "DEMO-TX", "RX": "DEMO-RX"}
        else:
            ports, guess = [], {}
            if serial:
                for p in serial.tools.list_ports.comports():
                    ports.append((p.device, p.description))
                    if p.vid == 0x2341 or "Arduino" in (p.description or ""):
                        guess["TX"] = p.device
                    if p.vid == 0x10C4 or "CP210" in (p.description or ""):
                        guess["RX"] = p.device
        values = ["%s  -  %s" % p for p in ports]
        for b in (self.tx, self.rx):
            b.ui["combo"]["values"] = values
            if not b.connected:
                pick = [v for v in values if v.split()[0] == guess.get(b.name)]
                if pick:
                    b.ui["var"].set(pick[0])
                elif values and not b.ui["var"].get():
                    b.ui["var"].set(values[0])
        if not serial and not self.demo:
            messagebox.showwarning("pyserial missing", "Run:  pip install pyserial")

    def toggle_connect(self, board):
        if board.connected:
            board.disconnect()
            return
        port = board.ui["var"].get().split()[0] if board.ui["var"].get() else ""
        if not port:
            messagebox.showinfo("No port", "Plug the board in and press Refresh ports.")
            return
        other = self.rx if board is self.tx else self.tx
        if other.connected and other.ui["var"].get().split()[0] == port:
            messagebox.showwarning("Same port", "%s is already used by the %s." % (port, other.name))
            return
        board.connect(port)

    def _set_conn_ui(self, board, state):
        u = board.ui
        color = {"off": "#4b535d", "connecting": AMBER, "ready": GREEN}[state]
        u["dot"].delete("all")
        u["dot"].create_oval(1, 1, 11, 11, fill=color, outline="")
        u["status"].configure(text={"off": "not connected", "connecting": "resetting board...",
                                    "ready": "connected"}[state])
        u["btn"].configure(text="Disconnect" if state != "off" else "Connect")
        u["combo"].configure(state="disabled" if state != "off" else "readonly")

    def tx_state(self, state):
        self._set_conn_ui(self.tx, state)
        on = state == "ready"
        for b in [self.b_on, self.b_off, self.b_send, self.b_sendfile] + self.err_btns:
            b.set_enabled(on and not self.sending)
        self.b_cancel.set_enabled(self.sending)
        if state == "off":
            self._show_laser(False)

    def rx_state(self, state):
        self._set_conn_ui(self.rx, state)
        self.b_align.set_enabled(state == "ready")
        if state == "off":
            self._align_ui(False)

    # ------------------------------------------------------------------ polling / logging

    def _poll(self):
        self.tx.poll()
        self.rx.poll()
        try:
            while True:
                self.ui.get_nowait()()
        except queue.Empty:
            pass
        self.after(30, self._poll)

    def log(self, board, line, tag=None):
        t = self.tx_log if board is self.tx else self.rx_log
        append(t, line + "\n", tag, limit=400)

    # ------------------------------------------------------------------ transmitter

    def _show_laser(self, on):
        self.laser_lbl.configure(text="LASER ON" if on else "LASER OFF",
                                 bg=RED if on else "#262d38", fg="#2a0506" if on else MUTED)
        self.b_on.set_kind("selred" if on else "red")

    def _show_err(self, n):
        for i, b in enumerate(self.err_btns):
            b.set_kind(("selred" if n == 2 else "selected") if i == n else "normal")

    def tx_line(self, line):
        if line.startswith("Laser ON"):
            self._show_laser(True)
        elif line.startswith("Laser OFF"):
            self._show_laser(False)
        elif line.startswith("Error injection:"):
            self._show_err(int(line.split(":")[1].split()[0]))
        elif line == "Done":
            self.ev_done.set()
        elif line.startswith("Sent: new line"):
            self.ev_nl.set()
        else:
            m = re.match(r"^([.-]*)\s+\((.)\)\s+sent as Morse", line)
            if m:
                code, letter = m.group(1) or self._live, m.group(2)
                self._key_event("%-7s -> %s   sent" % (code, letter), "hi")
                self.keyed.configure(text=(self.keyed.cget("text") + letter)[-40:])
                self._live = ""
                self.key_live.configure(text=letter)
                self.key_hint.configure(text="letter sent (you paused 1.5 s)")
            elif line.startswith("(word space)"):
                self._key_event("held 2 s  -> word space   sent", "hi")
                self.keyed.configure(text=(self.keyed.cget("text") + " ")[-40:])
                self.key_live.configure(text="␣")
                self.key_hint.configure(text="word space sent")
            elif "too long" in line:
                self._key_event("more than 6 symbols - nothing sent", "dim")
                self._live = ""
                self.key_live.configure(text="✕")
                self.key_hint.configure(text="too long, try again")

    _live = ""

    def tx_partial(self, p):
        if p and re.fullmatch(r"[.-]+", p) and p != self._live:
            new = p[len(self._live):] if p.startswith(self._live) else p
            for sym in new:
                self._key_event("dot" if sym == "." else "dash", "dim")
            self._live = p
            if not self.morse_toggle.on:
                self.morse_toggle.set(True, notify=True)
            self.key_live.configure(text=" ".join(p.replace(".", "•").replace("-", "—")))
            self.key_hint.configure(text="keying... pause 1.5 s to send")

    def _key_event(self, s, tag):
        append(self.key_feed, s + "\n", tag, limit=60)

    def set_morse_mode(self, on):
        if on:
            self.morse_panel.pack(fill="x", before=self.tx_log_anchor)
        else:
            self.morse_panel.pack_forget()

    def send_typed(self):
        text = self.entry.get()
        if not text or not self.tx.ready or self.sending:
            return
        self.entry.delete(0, "end")
        if text.startswith("/"):                 # raw command, like the serial monitor
            self.tx.send(text)
            return
        self._start_job([text], "typed text")

    def open_camera(self):
        if self.cam_win is not None:
            self.cam_win.lift()
            return
        self.cam_win = CameraWindow(self)

    def browse(self):
        p = filedialog.askopenfilename(title="Choose a text file",
                                       filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if p:
            self.file_path = p
            n = len(self._read_file(p))
            self.file_lbl.configure(text="%s   ·   %d characters   ·   about %s"
                                    % (os.path.basename(p), n, self._fmt_time(n * CHAR_TIME)), fg=TEXT)

    @staticmethod
    def _read_file(p):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            return f.read().replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")

    @staticmethod
    def _fmt_time(s):
        s = int(round(s))
        return "%d s" % s if s < 60 else "%d min %02d s" % (s // 60, s % 60)

    def send_file(self):
        if not self.file_path:
            self.browse()
            if not self.file_path:
                return
        text = self._read_file(self.file_path)
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        self._start_job(lines, os.path.basename(self.file_path))

    def cancel_send(self):
        self.cancel.set()
        self.prog_lbl.configure(text="stopping after the current line...")

    def _start_job(self, lines, what):
        clean = ["".join(ch if 32 <= ord(ch) < 127 else "?" for ch in l) for l in lines]
        total = sum(len(l) for l in clean) + max(0, len(clean) - 1)
        if total == 0:
            return
        self.sending = True
        self.cancel.clear()
        self.tx_state("ready")
        self.progress.configure(maximum=total, value=0)
        threading.Thread(target=self._job, args=(clean, total, what), daemon=True).start()

    def _job(self, lines, total, what):
        done = 0
        t0 = time.time()
        ok = True

        def report(extra=""):
            left = (total - done) * CHAR_TIME
            txt = "%s: %d / %d characters   ·   %s left%s" % (what, done, total, self._fmt_time(left), extra)
            self.ui.put(lambda d=done, t=txt: (self.progress.configure(value=d), self.prog_lbl.configure(text=t)))

        report()
        for i, line in enumerate(lines):
            for k in range(0, len(line), CHUNK):
                chunk = line[k:k + CHUNK]
                if chunk.startswith("/"):        # would be read as a command
                    chunk = " " + chunk[:CHUNK - 1]
                self.ev_done.clear()
                self.ui.put(lambda c=chunk: self.tx.send(c))
                if not self.ev_done.wait(len(chunk) * CHAR_TIME * 1.5 + 4):
                    ok = False
                    break
                done += len(chunk)
                report()
            if not ok or self.cancel.is_set():
                break
            if i < len(lines) - 1:
                self.ev_nl.clear()
                self.ui.put(lambda: self.tx.send("/nl"))
                if not self.ev_nl.wait(4):
                    ok = False
                    break
                done += 1
                report()
        took = time.time() - t0
        if not ok:
            msg = "%s: stopped - the transmitter did not answer (is it connected?)" % what
        elif self.cancel.is_set():
            msg = "%s: stopped by you after %d characters" % (what, done)
        else:
            msg = "%s: sent %d characters in %s  (%.1f characters/s)" % (what, done, self._fmt_time(took), done / max(took, 0.01))
        self.ui.put(lambda: self._job_end(msg))

    def _job_end(self, msg):
        self.sending = False
        self.prog_lbl.configure(text=msg)
        self.tx_state("ready" if self.tx.ready else "off")

    # ------------------------------------------------------------------ receiver

    def rx_line(self, line):
        m = re.match(r"^Light: (\d+)\s+peak: (\d+)", line)
        if m:
            self.light, self.peak = int(m.group(1)), int(m.group(2))
            self.align_lbl.configure(text="light %-4d  peak %-4d" % (self.light, self.peak))
            self._draw_bar()
            return
        if line.startswith("ALIGN:"):
            self._align_ui(True)
            return
        if line.startswith("ALIGN stopped"):
            self._align_ui(False)
            m = re.search(r"/th (\d+)", line)
            self.suggested = int(m.group(1)) if m else None
            self.b_suggest.configure(text="Use suggested (%d)" % self.suggested if self.suggested else "Use suggested")
            self.b_suggest.set_enabled(bool(self.suggested))
            if not m:
                self.align_lbl.configure(text="no light seen")
            return
        m = re.match(r"^Threshold (?:is|set to) (\d+)", line)
        if m:
            self.threshold = int(m.group(1))
            self.th_now.configure(text="now %d" % self.threshold)
            self.th_var.set(str(self.threshold))
            self._draw_bar()
            return
        if line.startswith("Cleared"):
            return

        fixes = 0
        f = re.search(r"\(Hamming fixed (\d+) bit", line)
        if f:
            fixes = int(f.group(1))
        m = re.match(r"^Received Morse: (?:\(word space\)|(\S+)\s+= (.))", line)
        if m:
            code, letter = m.group(1), m.group(2)
            if code is None:
                ch, b = " ", 0x81
                kind = "Morse word space"
            else:
                ch, b = letter, pack_morse(code)
                kind = "Morse  %s  ->  %s" % (code, letter)
            self._got(ch, b, kind, fixes, morse=True)
            return
        m = re.match(r"^Received: '(.)'", line)
        if m:
            ch = m.group(1)
            self._got(ch, ord(ch), "ASCII character  '%s'" % ch, fixes)
            return
        m = re.match(r"^Received: byte 0x([0-9A-Fa-f]+)", line)
        if m:
            b = int(m.group(1), 16)
            ch = "\n" if b == 10 else "?"
            self._got(ch, b, "new line" if b == 10 else "unprintable byte 0x%02X" % b, fixes)

    def _got(self, ch, b, kind, fixes, morse=False):
        self.n_chars += 1
        self.n_morse += morse
        self.n_fixed += fixes
        tag = "fixed" if fixes else ("morse" if morse else None)
        append(self.msg, ch, tag)
        shown = {"\n": "↵", " ": "␣"}.get(ch, ch)
        self.last_char.configure(text=shown)
        self.last_kind.configure(text=kind)
        hi, lo = b >> 4, b & 0x0F
        c1 = "".join(map(str, hamming_encode(hi)))
        c2 = "".join(map(str, hamming_encode(lo)))
        self.last_bits.configure(text="byte %s %s  ->  codewords %s  %s" % (bits(hi, 4), bits(lo, 4), c1, c2))
        self.last_fix.configure(text=("Hamming corrected %d bit%s in this character" % (fixes, "" if fixes == 1 else "s"))
                                if fixes else "no errors")
        self.last_fix.configure(fg=AMBER if fixes else GREEN)
        self._stats()

    def _stats(self):
        self.stat["chars"].configure(text=str(self.n_chars))
        self.stat["morse"].configure(text=str(self.n_morse))
        self.stat["fixed"].configure(text=str(self.n_fixed), fg=AMBER if self.n_fixed else TEXT)
        ber = self.n_fixed / (self.n_chars * 14) if self.n_chars else 0
        self.stat["ber"].configure(text=("%.3f" % ber) if ber else "0")

    def rx_clear(self):
        self.rx.send("/clear")
        self.msg.configure(state="normal")
        self.msg.delete("1.0", "end")
        self.msg.configure(state="disabled")
        self.n_chars = self.n_morse = self.n_fixed = 0
        self._stats()
        self.last_char.configure(text="–")
        self.last_kind.configure(text="nothing received yet")
        self.last_bits.configure(text="")
        self.last_fix.configure(text="")

    def rx_save(self):
        text = self.msg.get("1.0", "end-1c")
        if not text:
            messagebox.showinfo("Nothing yet", "No text has been received.")
            return
        p = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="received.txt",
                                         filetypes=[("Text files", "*.txt")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

    def toggle_align(self):
        if self.aligning:
            self.rx.send("")
        else:
            self.peak = self.light = 0
            self.rx.send("/align")

    def _align_ui(self, on):
        self.aligning = on
        self.b_align.configure(text="Stop alignment" if on else "Start alignment")
        self.b_align.set_kind("selected" if on else "teal")
        self._draw_bar()

    def _draw_bar(self):
        c = self.bar
        c.delete("all")
        w = max(c.winfo_width(), 300)
        full = max(self.peak, (self.threshold or 0) * 2, 32)
        x = int(w * min(self.light / full, 1))
        if self.aligning or self.light:
            c.create_rectangle(0, 0, x, 28, fill=TEAL, outline="")
        if self.peak:
            px = int(w * self.peak / full)
            c.create_line(px, 0, px, 28, fill="#ccfbf1", width=2)
        if self.threshold is not None:
            tx = int(w * self.threshold / full)
            c.create_line(tx, 0, tx, 28, fill=AMBER, width=2, dash=(3, 2))
            c.create_text(min(tx + 4, w - 70), 13, text="threshold", anchor="w", fill=AMBER, font=F_SMALL)
        if not self.aligning and not self.light:
            c.create_text(8, 13, text="press Start alignment and shine light down the fiber", anchor="w",
                          fill=MUTED, font=F_SMALL)

    def set_th(self):
        try:
            v = int(self.th_var.get())
        except ValueError:
            return
        if 1 <= v <= 1000:
            if self.aligning:
                self.rx.send("")
                self.after(400, lambda: self.rx.send("/th %d" % v))
            else:
                self.rx.send("/th %d" % v)

    def use_suggested(self):
        if self.suggested:
            self.th_var.set(str(self.suggested))
            self.set_th()


def main():
    demo = "--demo" in sys.argv
    if not demo and serial is None:
        print("pyserial is not installed:  pip install pyserial   (or run with --demo)")
        sys.exit(1)
    App(demo).mainloop()


if __name__ == "__main__":
    main()
