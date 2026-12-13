"""Builds Optical_Fiber_Link_Report.docx (Tunstall-report style). Run export_pdf.ps1 afterwards for the PDF."""
import os
import re
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor, Inches

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "Optical_Fiber_Link_Report.docx")

BODY = "Segoe UI Semilight"
HEAD = "Times New Roman"
BLUE = RGBColor(0x0F, 0x47, 0x61)
TEAL = RGBColor(0x15, 0x60, 0x82)
PLUM = RGBColor(0x50, 0x15, 0x49)
MID = RGBColor(0x21, 0x5E, 0x99)
PINK = RGBColor(0xA0, 0x2B, 0x93)
HDR_FILL = "DCE6F1"
BORDER = "95B3D7"

doc = Document()

# ------------------------------------------------------------------ page + styles

sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin = sec.bottom_margin = Cm(2.3)
TEXT_W = 21.0 - 4.4


def set_font(run_or_style, name, size=None, color=None, bold=None, italic=None):
    f = run_or_style.font
    f.name = name
    rpr = run_or_style.element.get_or_add_rPr() if hasattr(run_or_style.element, "get_or_add_rPr") else None
    if rpr is not None:
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(a), name)
    if size:
        f.size = Pt(size)
    if color is not None:
        f.color.rgb = color
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic


st = doc.styles
set_font(st["Normal"], BODY, 12)
pf = st["Normal"].paragraph_format
pf.space_after = Pt(6)
pf.line_spacing = 1.15
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
for name, font, size in [("Heading 1", HEAD, 20), ("Heading 2", HEAD, 16), ("Heading 3", BODY, 14)]:
    s = st[name]
    set_font(s, font, size, BLUE, bold=False, italic=False)
    s.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
    s.paragraph_format.space_after = Pt(6)
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
cap = st["Caption"]
set_font(cap, BODY, 10, BLUE, bold=False, italic=True)
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
cap.paragraph_format.space_after = Pt(10)
for name in ("List Bullet", "List Number"):
    set_font(st[name], BODY, 12)
    st[name].paragraph_format.space_after = Pt(3)
for name in ("TOC 1", "TOC 2", "TOC 3", "Table of Figures"):
    try:
        set_font(st[name], BODY, 11)
    except KeyError:
        pass

# page border + numbering (cover has no number, next page is 1)
sectPr = sec._sectPr
borders = OxmlElement("w:pgBorders")
borders.set(qn("w:offsetFrom"), "page")
for side in ("top", "left", "bottom", "right"):
    b = OxmlElement("w:" + side)
    b.set(qn("w:val"), "thinThickSmallGap")
    b.set(qn("w:sz"), "12")
    b.set(qn("w:space"), "24")
    b.set(qn("w:color"), "808080")
    borders.append(b)
sectPr.append(borders)
pg = OxmlElement("w:pgNumType")
pg.set(qn("w:start"), "0")
sectPr.append(pg)
sec.different_first_page_header_footer = True


def add_field(paragraph, instr, placeholder=""):
    r = paragraph.add_run()
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    r._r.append(f1)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = " %s " % instr
    r2._r.append(it)
    r3 = paragraph.add_run()
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    r3._r.append(f2)
    r4 = paragraph.add_run(placeholder)
    r5 = paragraph.add_run()
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    r5._r.append(f3)
    return r4


fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_field(fp, "PAGE", "1")

# ------------------------------------------------------------------ helpers

TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\$.+?\$)")


def runs(p, text, size=None, color=None):
    """**bold**, *italic*, $math$ (Cambria Math italic)."""
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2])
            set_font(r, "Segoe UI Semibold", size, color)
        elif part.startswith("$"):
            r = p.add_run(part[1:-1])
            set_font(r, "Cambria Math", size, color)
        elif part.startswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1])
            set_font(r, BODY, size, color, italic=True)
        else:
            r = p.add_run(part)
            set_font(r, BODY, size, color)
    return p


def para(text, align=None, after=None, size=None, color=None, style=None):
    p = doc.add_paragraph(style=style)
    runs(p, text, size, color)
    if align is not None:
        p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def bullets(items, numbered=False):
    for it in items:
        p = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
        runs(p, it)


def h(text, level):
    return doc.add_heading(text, level)


EQN = [0]


def eq(text, number=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Cm(TEXT_W / 2), WD_TAB_ALIGNMENT.CENTER)
    ts.add_tab_stop(Cm(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
    r = p.add_run("\t" + text)
    set_font(r, "Cambria Math", 12)
    if number:
        EQN[0] += 1
        r = p.add_run("\t(%d)" % EQN[0])
        set_font(r, BODY, 12)
    p.paragraph_format.space_after = Pt(6)
    return p


def caption(kind, text):
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(kind + " ")
    set_font(r, BODY, 10, BLUE, italic=True)
    num = add_field(p, "SEQ %s \\* ARABIC" % kind, "1")
    set_font(num, BODY, 10, BLUE, italic=True)
    r = p.add_run(": " + text)
    set_font(r, BODY, 10, BLUE, italic=True)
    return p


def figure(name, width_cm, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(os.path.join(FIG, name), width=Cm(width_cm))
    caption("Figure", text)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), fill)
    tcPr.append(s)


def table_borders(tbl, color=BORDER, inner=True):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + side)
        if side.startswith("inside") and not inner:
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def cell_text(cell, text, bold=False, color=None, size=10, align=WD_ALIGN_PARAGRAPH.LEFT, fill=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    if bold:
        r = p.add_run(text.replace("**", ""))
        set_font(r, "Segoe UI Semibold", size, color)
    else:
        runs(p, text, size, color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if fill:
        shade(cell, fill)


def table(title, header, rows, widths, first_bold=True, center=False, size=10, highlight=None):
    caption("Table", title).paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_borders(t)
    al = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    for j, hd in enumerate(header):
        cell_text(t.rows[0].cells[j], hd, bold=True, color=BLUE, size=size, align=al, fill=HDR_FILL)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            fill = None
            if highlight and (i, j) in highlight:
                fill = highlight[(i, j)]
            cell_text(t.rows[i + 1].cells[j], str(v), bold=(first_bold and j == 0), size=size, align=al, fill=fill)
            if first_bold and j == 0 and not center:
                pass
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
        for j, w in enumerate(widths):
            row.cells[j].width = Cm(w)
    if len(rows) <= 17:                       # keep short tables on one page
        for row in t.rows[:-1]:
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
    # repeat header row
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def matrix(rows, label, sep_col=None):
    """Matrix drawn as a borderless table with bracket-like side borders."""
    t = doc.add_table(rows=len(rows), cols=len(rows[0]) + 1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + side)
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.append(b)
    for i, row in enumerate(rows):
        c0 = t.rows[i].cells[0]
        cell_text(c0, label if i == (len(rows) - 1) // 2 else "", size=12, align=WD_ALIGN_PARAGRAPH.RIGHT)
        if i == (len(rows) - 1) // 2:
            for r in c0.paragraphs[0].runs:
                set_font(r, "Cambria Math", 12)
        c0.width = Cm(2.2)
        for j, v in enumerate(row):
            c = t.rows[i].cells[j + 1]
            cell_text(c, str(v), size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
            for r in c.paragraphs[0].runs:
                set_font(r, "Cambria Math", 11)
            c.width = Cm(0.75)
            tcPr = c._tc.get_or_add_tcPr()
            bd = OxmlElement("w:tcBorders")
            if j == 0 or (sep_col is not None and j == sep_col):
                e = OxmlElement("w:left")
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), "8" if j == 0 else "4")
                e.set(qn("w:color"), "000000" if j == 0 else "7F7F7F")
                bd.append(e)
            if j == len(row) - 1:
                e = OxmlElement("w:right")
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), "8")
                e.set(qn("w:color"), "000000")
                bd.append(e)
            tcPr.append(bd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def placeholder(p, text):
    r = p.add_run(text)
    set_font(r, BODY, 12, MID)
    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return r

# ------------------------------------------------------------------ cover


top = doc.add_table(rows=1, cols=2)
top.alignment = WD_TABLE_ALIGNMENT.CENTER
tl, tr = top.rows[0].cells
tl.width, tr.width = Cm(14.6), Cm(1.6)
tl.text = ""
for i, line in enumerate(["Modern Academy for Engineering and Technology", "Faculty of Engineering",
                          "Electronics and Communication Department"]):
    p = tl.paragraphs[0] if i == 0 else tl.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(line)
    set_font(r, BODY, 12)
cell_text(tr, "2026", size=12, color=RGBColor(255, 255, 255), align=WD_ALIGN_PARAGRAPH.CENTER, fill="156082")
tr.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.BOTTOM
trh = top.rows[0]._tr.get_or_add_trPr()
hgt = OxmlElement("w:trHeight")
hgt.set(qn("w:val"), str(int(Cm(2.9).twips)))
trh.append(hgt)

for _ in range(2):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(os.path.join(FIG, "academy_logo.png"), width=Cm(8.5))
for _ in range(2):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("Optical Fiber Link"), BODY, 28, TEAL)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(18)
set_font(p.add_run("A MORSE-CODE AND TEXT LINK OVER OM3 MULTIMODE FIBER WITH HAMMING (7,4) CHANNEL CODING"),
         BODY, 11, PLUM)
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(0.4)
p.paragraph_format.space_after = Pt(4)
set_font(p.add_run("SUBMITTED BY:"), BODY, 12, MID)
team = [["KHALID HAMED MOHAMMED ELSAYED ABDULLAH", "5L-TH1", "4230575", "2020"],
        ["ABDULRAHMAN HASSAN KHAMEES SHARAWY", "5L-TH2", "4230758", "2020"],
        ["KIROLLOS JOESPH GIRGIS NASEEF", "5L-TH2", "4230078", "2020"],
        ["AHMED AZOUZ AHMED MOHAMED", "5L-T3", "4200749", "2018"],
        ["KHALID SAYED MOHAMED SAYED ASHOUR", "5L-TH2", "4230155", "2020"],
        ["SHAFYQ SALEH AHMED SHAFYQ", "5L-TH1", "4230858", "2020"],
        ["MOHAMED HASSAN AHMED ISMAIL", "5L-TH1", "4230716", "2020"],
        ]
tt = doc.add_table(rows=1 + len(team), cols=4)
tt.alignment = WD_TABLE_ALIGNMENT.CENTER
table_borders(tt)
for j, (hd, w) in enumerate(zip(["NAME", "SECTION", "CODE", "LAW"], [9.2, 2.4, 2.6, 1.8])):
    cell_text(tt.rows[0].cells[j], hd, bold=True, color=BLUE, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, fill=HDR_FILL)
    for row in tt.rows:
        row.cells[j].width = Cm(w)
for i, member in enumerate(team, 1):
    for j, v in enumerate(member):
        c = tt.rows[i].cells[j]
        al = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        if v:
            cell_text(c, v, size=10, color=MID, align=al)
        else:
            cell_text(c, "", size=10, align=al)
            r = c.paragraphs[0].add_run("(member %d name)" % i if j == 0 else "(%s)" % ["", "section", "code", "law"][j])
            set_font(r, BODY, 10, MID)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
doc.add_paragraph().paragraph_format.space_after = Pt(2)
details = [("COURSE: OPTICAL FIBER COMMUNICATIONS (ELCn431)", MID, None),
           ("SUBMITTED TO: DR. ABDULMONEIM AL-MAHDY", MID, None),
           ("DATE OF SUBMISSION: 13 DECEMBER, 2026", PINK, None),
           ("ACADEMIC YEAR: 2026/2027", PINK, None)]
for text, color, ph in details:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_after = Pt(2)
    set_font(p.add_run(text), BODY, 12, color)
    if ph:
        placeholder(p, ph)
page_break()

# ------------------------------------------------------------------ contents

p = doc.add_paragraph()
set_font(p.add_run("Table of Contents"), HEAD, 20, BLUE)
add_field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "Right-click and choose Update Field.")
page_break()
p = doc.add_paragraph()
set_font(p.add_run("List of Figures"), HEAD, 20, BLUE)
add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Figure"', "Update field.")
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(18)
set_font(p.add_run("List of Tables"), HEAD, 20, BLUE)
add_field(doc.add_paragraph(), 'TOC \\h \\z \\c "Table"', "Update field.")
page_break()

# ------------------------------------------------------------------ introduction

h("Introduction", 1)
para("Optical fiber carries most of the world's data because light in a glass core can travel far, fast and "
     "without picking up electrical interference. This project builds the smallest complete fiber link that "
     "still contains every block of a real one: a source, a channel coder, a modulated laser, a fiber with "
     "standard connectors, a photodetector and a receiver that decodes and corrects the data.")
para("The user can send data in two ways. A **push button** works as a Morse key: the dots and dashes are "
     "sent exactly as they were keyed, and the receiver turns them into a letter. A **PC control panel** sends "
     "typed text, a whole .txt file, or text that its camera feature reads from a printed page, as "
     "ASCII characters. Every byte is protected with the **Hamming (7,4)** "
     "code from the course's solved example, sent as laser pulses (on-off keying) through a **1 m OM3 "
     "multimode patch cord**, and shown on a 16x2 LCD and on the PC.")
para("The report first gives the overall picture (Part 1), then the optical channel: the fiber, its "
     "numerical aperture, its modes, the connectors and why multimode fiber was chosen (Part 2). Part 3 "
     "covers the circuits, the PC control panel and its camera text reader, and Part 4 the protocol, including the Hamming code. Part 5 lists the tests.")

# ------------------------------------------------------------------ part 1

h("Part 1: System Overview", 1)
h("1.1 Block Diagram", 2)
para("Figure 1 follows one character from the transmitter to the receiver. The blocks inside the dashed "
     "outlines are firmware running on the two ATmega328P microcontrollers; the rest is hardware.")
figure("fig_block_diagram.png", 16.4, "Block diagram of the link, from the inputs to the displays")
h("1.2 The Path of One Character", 2)
bullets(["**Source:** a keyed Morse letter or a typed character becomes one byte. Its top bit says which "
         "kind it is (Section 4.1).",
         "**Channel coding:** the byte is split into two 4-bit halves, and each half becomes a 7-bit Hamming "
         "codeword, so 8 bits become 14.",
         "**Modulation:** a start bit, the 14 bits and 3 idle bits switch the laser on (1) and off (0) for "
         "10 ms each.",
         "**Channel:** the 650 nm light enters the fiber through an SC adapter, travels 1 m of OM3 fiber and "
         "leaves through a second adapter.",
         "**Detection:** a silicon phototransistor turns the light into a current, and a load resistor turns "
         "the current into a voltage on the ADC input.",
         "**Decoding:** the receiver finds the start bit, reads each bit in its middle, corrects up to one "
         "wrong bit in each codeword, rebuilds the byte and shows the letter."], numbered=True)
table("Main components", ["Block", "Part", "Role"], [
    ["Morse key", "Push button on D2", "dots and dashes"],
    ["Transmitter MCU", "Arduino Uno (ATmega328P, 16 MHz)", "source byte, Hamming encoder, timing"],
    ["Optical source", "KY-008 module, 650 nm laser diode", "on-off keyed light, about 5 mW"],
    ["Channel", "OM3 50/125 µm patch cord, 1 m, SC/SC", "guides the light"],
    ["Connectors", "2 x SC simplex adapters (aqua)", "hold the fiber end at the laser and at the detector"],
    ["Detector", "3DU33 silicon NPN phototransistor + R_L", "light -> voltage"],
    ["Receiver MCU", "ATmega328P on a custom board", "ADC, bit timing, Hamming decoder, Morse decoder"],
    ["Displays", "16x2 LCD, CP2102 USB-serial to the PC", "show the result"],
], [3.4, 6.6, 6.4])

# ------------------------------------------------------------------ part 2

h("Part 2: The Optical Channel", 1)
h("2.1 How Light Stays in the Fiber", 2)
para("An optical fiber has a glass **core** surrounded by a glass **cladding** of slightly lower refractive "
     "index ($n₂ < n₁$). A ray that hits the core-cladding boundary at more than the critical angle is "
     "totally reflected back into the core (total internal reflection), so the light is trapped and guided "
     "along the fiber, even around gentle bends. The critical angle follows from Snell's law:")
eq("θc = sin⁻¹(n₂ / n₁)")
para("In a **graded-index** fiber such as OM3, the core index is highest on the axis and falls smoothly "
     "towards the cladding. Rays are bent back gradually instead of bouncing (Figure 2), and because light "
     "travels faster in the lower-index outer region, rays on long paths catch up with the ray on the axis. "
     "This is what keeps the modal dispersion of graded-index fiber low.")
figure("fig_fiber.png", 16.4, "Structure of the OM3 fiber and the acceptance cone at its input")

h("2.2 The Fiber: OM3 Multimode Patch Cord", 2)
para("The channel is a 1 m **OM3** patch cord with an SC connector on each end. OM3 is a 50/125 µm "
     "graded-index multimode fiber that is *laser-optimised*: it is made for 850 nm VCSEL lasers and is used "
     "inside buildings and data centres for 10 Gigabit Ethernet up to about 300 m and 40/100 Gigabit "
     "Ethernet up to about 100 m. Its jacket is aqua, the colour code for OM3/OM4. Its standard values are "
     "given in Table 2.")
table("Standard specifications of OM3 fiber (IEC 60793-2-10 type A1a.2, TIA-492AAAC)",
      ["Property", "Value"], [
          ["Fiber type", "Multimode, graded index (silica glass)"],
          ["Core / cladding diameter", "50 ± 2.5 µm / 125 ± 1 µm"],
          ["Coating diameter", "about 245 µm (jacket of the patch cord: 2-3 mm)"],
          ["Numerical aperture (NA)", "0.200 ± 0.015"],
          ["Attenuation (maximum)", "3.5 dB/km at 850 nm, 1.5 dB/km at 1300 nm"],
          ["Effective modal bandwidth", "2000 MHz·km at 850 nm"],
          ["Overfilled bandwidth", "1500 MHz·km at 850 nm, 500 MHz·km at 1300 nm"],
          ["Typical use", "10G Ethernet up to 300 m, 40/100G up to 100 m"],
          ["Jacket colour", "Aqua"],
      ], [6.0, 10.4])

h("2.3 Numerical Aperture and Acceptance Angle", 2)
para("Only light that arrives inside a cone around the fiber axis is guided; light outside it leaks into "
     "the cladding. The **numerical aperture** measures the size of this cone:")
eq("NA = sin θa = √(n₁² − n₂²) ≈ n₁√(2Δ),     Δ = (n₁ − n₂) / n₁")
para("With NA = 0.2 and a typical core index $n₁$ = 1.48:")
eq("θa = sin⁻¹(0.2) = 11.5°   (full cone 23°)")
eq("n₂ = √(1.48² − 0.2²) = 1.466,   Δ = 0.92 %,   θc = sin⁻¹(1.466/1.48) = 82.2°")
para("So the laser must point almost straight down the fiber, within about ±11°, and the light must land on "
     "the 50 µm core. The second condition is the hard one in practice (Section 2.8).")

h("2.4 Modes and the V-number", 2)
para("A mode is one allowed pattern of light in the core. The **normalised frequency** (V-number) tells how "
     "many modes a fiber carries at a given wavelength; a fiber is single-mode only when V < 2.405.")
eq("V = (2π a / λ) · NA = (2π × 25 µm / 0.65 µm) × 0.2 ≈ 48")
eq("M ≈ V² / 4 ≈ 580 modes  (graded index; a step-index fiber would carry V²/2 ≈ 1160)")
para("At 650 nm the OM3 fiber is strongly multimode. Each mode travels at a slightly different speed, which "
     "spreads a pulse in time (modal dispersion). Over 1 m this spread is negligible: even for a step-index "
     "fiber it would only be")
eq("ΔT = L n₁ Δ / c = (1 m × 1.48 × 0.0092) / (3 × 10⁸ m/s) ≈ 45 ps")
para("which is about 4.5 × 10⁻⁹ of one 10 ms bit. Dispersion does not limit this link at all.")

h("2.5 Why Multimode and Not Single-mode", 2)
para("A single-mode fiber (ITU-T G.652) has a core of about 8-9 µm and an NA of about 0.12-0.14. It is "
     "the best fiber for long distances, but it is the wrong choice here (Table 3):")
table("Single-mode against multimode fiber for this project", ["Point", "Single-mode (G.652)", "Multimode OM3"], [
    ["Core diameter", "≈ 8-9 µm", "50 µm (≈ 35 times the area)"],
    ["Numerical aperture", "≈ 0.13", "0.20 (≈ 2.4 times the solid angle)"],
    ["Light collected from a cheap laser module", "very little: needs a lens and micrometre alignment",
     "much more; aligned by hand and glue"],
    ["Single-mode at 650 nm?", "No: cut-off is ≈ 1260 nm, so at 650 nm V ≈ 5.5 and it carries a few modes",
     "-"],
    ["Main advantage", "no modal dispersion, lowest loss at 1310/1550 nm",
     "easy coupling, cheap sources and connectors"],
    ["Does the advantage matter here?", "No: 1 m and 100 bit/s need neither", "Yes: coupling is the limit"],
], [4.6, 6.2, 5.6])
para("In short: the link is 1 m long and runs at 100 bit/s, so the loss and dispersion advantages of "
     "single-mode fiber bring nothing, while its 9 µm core would make the already difficult alignment of "
     "a hand-built laser practically impossible. Multimode fiber is the correct choice for short links with "
     "inexpensive sources, which is exactly how OM3 is used in industry.")

h("2.6 Attenuation at 650 nm", 2)
para("Silica loss is dominated by Rayleigh scattering, which grows as $1/λ⁴$. Scaling a typical 850 nm "
     "value of about 2.3 dB/km gives roughly 6-7 dB/km at 650 nm. Over the 1 m patch cord:")
eq("Loss ≈ 7 dB/km × 0.001 km ≈ 0.007 dB")
para("The fiber itself loses almost nothing. In this link nearly all of the loss is at the two ends, where "
     "light has to get into and out of the 50 µm core.")

h("2.7 Connectors and Adapters", 2)
para("The patch cord ends in **SC connectors** (Subscriber Connector). An SC connector holds the fiber in "
     "the centre of a 2.5 mm zirconia ceramic ferrule and latches with a push-pull square body. Two SC "
     "connectors are normally joined by an **SC adapter** (often sold as a *coupler*), whose split sleeve "
     "lines up the two ferrules so the cores meet; a good mated pair loses about 0.3 dB. Adapters are "
     "colour-coded: beige for OM1/OM2, aqua for OM3/OM4, blue for single-mode and green for angled (APC) "
     "single-mode.")
para("Here the adapters are used in a slightly different way. The patch cord plugs into one side, and the "
     "laser (transmitter) or the phototransistor (receiver) is glued to the outside of the other side, facing "
     "the ferrule tip. The split sleeve always puts the fiber end in the same place, so the fiber can be "
     "unplugged and plugged back in without losing the alignment, and the glue stays outside the light path.")

h("2.8 Source, Detector and Coupling", 2)
para("**Source.** The KY-008 module contains a red AlGaInP laser diode at 650 nm, with a collimating lens and "
     "a series resistor. Each photon carries")
eq("E = h c / λ = 1240 eV·nm / 650 nm ≈ 1.9 eV")
para("A laser is used instead of an LED because its narrow, nearly parallel beam can be aimed into a small "
     "core, and it switches on and off far faster than the 10 ms bits need.")
para("**Detector.** The 3DU33 is a silicon NPN phototransistor. Silicon absorbs photons above 1.12 eV, so "
     "it responds well at 650 nm (about two thirds of its peak sensitivity near 880 nm). The light makes a "
     "small base current that the transistor amplifies; the collector current through the load resistor "
     "gives the voltage read by the ADC (Section 3.2).")
para("**Coupling.** The laser spot is a few millimetres wide, but only the light that falls on the 50 µm "
     "core is guided. If a 3 mm spot is spread evenly, the fraction that enters the core is about")
eq("(0.05 mm / 3 mm)² ≈ 2.8 × 10⁻⁴  ≈  −36 dB")
para("A similar loss happens at the receiver, where the light leaves the fiber as a 23° cone and only part "
     "of it reaches the phototransistor chip. This is why the received signal is millivolts even though the "
     "laser is bright, and why careful alignment matters so much more than the fiber length. Table 4 lists "
     "the levels measured while building the link.")
table("Measured light levels at the receiver input (R_L = 220 kΩ, 1 ADC count ≈ 1.07 mV)",
      ["Condition", "Reading"], [
          ["Pen laser through the fiber, breadboard, best alignment", "60-90 mV"],
          ["Pen laser through the fiber, receiver board, connector not fully seated", "peak 22 counts (≈ 24 mV)"],
          ["KY-008 module glued to its adapter", "1-4 counts (≈ 1-4 mV)"],
          ["Dark fiber, room light", "0 counts"],
      ], [11.0, 5.4])
para("Two changes make the weak signal usable: the receiver adds 8 ADC readings for every sample "
     "(Section 4.4), and the load resistor can be raised from 220 kΩ to 1 MΩ to multiply the voltage by "
     "about 4.5.")

# ------------------------------------------------------------------ part 3

h("Part 3: Hardware", 1)
h("3.1 Transmitter", 2)
para("The transmitter is an Arduino Uno. Pin D8 drives the S input of the KY-008 module directly; pin D2 "
     "reads the push button, which pulls it to ground when pressed (the internal pull-up keeps it high "
     "otherwise). The USB cable powers the board and connects it to the PC control panel.")
figure("fig_tx_circuit.png", 11.5, "Transmitter circuit")
table("Transmitter connections", ["From", "To", "Purpose"], [
    ["Uno D8", "KY-008 S", "laser on (5 V) / off (0 V)"],
    ["Uno GND", "KY-008 −", "laser return"],
    ["Uno D2", "push button -> GND", "Morse key, internal pull-up"],
    ["Uno USB", "PC", "power and serial, 57600 baud"],
], [4.0, 5.0, 7.4])

h("3.2 Receiver", 2)
para("The receiver is a custom ATmega328P board running at 16 MHz with the Arduino bootloader. The "
     "phototransistor's collector goes to +5 V and its emitter to the analog input A0 and the load resistor "
     "$Rₗ$ to ground. The ADC uses the internal 1.1 V reference, so one count is about 1.07 mV. A 16x2 LCD "
     "in 4-bit mode shows the result, and a CP2102 USB-serial adapter connects the board to the PC; its DTR "
     "line resets the chip through a 100 nF capacitor so new firmware can be uploaded.")
figure("fig_rx_circuit.png", 13.0, "Receiver circuit")
para("The load resistor sets a trade-off between signal size and speed:")
eq("V(A0) = I꜀ · Rₗ,     τ ≈ Rₗ · C")
para("A larger $Rₗ$ gives a larger voltage for the same light but charges the phototransistor and wiring "
     "capacitance more slowly. With 220 kΩ to 1 MΩ the time constant stays well below the 10 ms bit time; if "
     "it did not, the bit time could simply be doubled in both programs.")
table("Receiver connections", ["From", "To", "Purpose"], [
    ["+5 V", "3DU33 collector", "supply"],
    ["3DU33 emitter", "A0 and R_L -> GND", "light -> voltage"],
    ["D2, D3", "LCD RS, E", "LCD control"],
    ["D4-D7", "LCD D4-D7", "LCD data (4-bit mode)"],
    ["RX (D0), TX (D1)", "CP2102 TXD, RXD", "serial to the PC, 57600 baud"],
    ["CP2102 DTR", "100 nF -> RESET", "automatic reset for uploading"],
], [4.0, 5.0, 7.4])

h("3.3 PC Control Panel", 2)
para("A Python program (fiber_gui.py) connects to both boards at once. The transmitter half switches the "
     "laser on and off for alignment, chooses how many bit errors to inject, sends typed text or a .txt file "
     "and, in Morse mode, shows every dot, dash and letter keyed on the button. The receiver half shows the "
     "received message, the last character with its two Hamming codewords, the number of corrected bits and "
     "the estimated channel bit error rate, and a live light bar for alignment.")
figure("fig_gui.png", 16.4, "PC control panel (shown here with simulated boards)")

h("3.4 Reading Text from the Laptop Camera", 2)
para("A third way to give the link something to send is to **show it a printed page**. The control panel "
     "opens the laptop's camera, the user presses **Capture**, and a computer-vision program finds and reads "
     "the text in the photo (optical character recognition, OCR). The text is shown in an editable box, so "
     "a misread letter can be fixed, and **Send** passes it to the same code that sends a .txt file. From "
     "that point on nothing is new: every character becomes an ASCII byte, two Hamming (7,4) codewords and "
     "18 laser pulses, and it appears on the LCD and in the receiver's message box like typed text. The "
     "firmware and the protocol were not changed.")
para("No OCR was written from scratch. Two open-source libraries do the work (Table 7): **OpenCV** reads the "
     "camera, and **RapidOCR** [9] reads the text. RapidOCR runs the PP-OCR models of the PaddleOCR project "
     "[10], converted to the ONNX format, with onnxruntime on the laptop's processor. It installs with pip, "
     "needs no internet connection and no separate program such as Tesseract, and reads printed English text "
     "and digits well.")
table("Software used for the camera feature", ["Library", "Job in this project", "Install"], [
    ["OpenCV (opencv-python)", "opens the camera (DirectShow) and gives 640 x 480 colour frames", "pip install opencv-python"],
    ["Pillow", "shows the live frames in the tkinter window", "pip install pillow"],
    ["RapidOCR", "finds and reads the text in the captured frame", "pip install rapidocr"],
    ["onnxruntime", "runs RapidOCR's neural networks on the CPU", "installed with RapidOCR"],
], [4.2, 7.6, 4.6], size=9.5)

h("3.5 How the Camera Text is Found and Read", 2)
para("A colour image is a grid of numbers: 640 x 480 pixels, each with a blue, green and red value from 0 to "
     "255. The program has to decide which pixels belong to letters, group them into lines and turn each "
     "line into characters. PP-OCR does this in the stages of Figure 6, each one a small neural network "
     "trained on a very large set of labelled text images:")
bullets(["**Text detection (DBNet [11]).** A convolutional network looks at the whole picture and outputs a "
         "map of the same size in which every pixel gets a probability of being part of text. The map is "
         "turned into black and white with a threshold that the network also learns (differentiable "
         "binarization), and the outline of each white region gives a box around one line of text. This is "
         "the same idea as the receiver's light threshold, but applied to every pixel of an image.",
         "**Crop and straighten.** Each box is cut out of the photo, rotated so that the line is horizontal "
         "(the page does not have to be held straight) and scaled to a fixed height of 48 pixels.",
         "**Direction.** A small classifier decides whether the line is upside down and, if it is, turns it "
         "by 180°.",
         "**Recognition (CRNN/SVTR [12]).** The line image is read from left to right as a sequence of narrow "
         "columns. For every column the network gives the probability of each character, plus a 'blank' "
         "meaning no new character. CTC decoding [13] keeps the most likely character of each column, "
         "merges repeats and drops the blanks, so a run such as 'HH-EE-LL-LL-O' becomes 'HELLO'. Each line "
         "also gets a confidence score between 0 and 1."])
figure("fig_ocr_pipeline.png", 16.4, "From the camera to the fiber: the OCR stages inside RapidOCR")
para("The lines come back from top to bottom. The control panel puts them in the text box, one per line; "
     "when they are sent, a line break is sent between them with the /nl command, exactly as for a file. "
     "The reading runs in a background thread so the window does not freeze. On this laptop it takes about "
     "2 s per photo, and about 4 s the first time because the models are loaded then.")
figure("fig_camera.png", 10.5, "Camera window after Capture: the photo and the text that was read from it "
       "(a generated test photo of a printed page)")

h("3.6 Camera Feature: Results and Limits", 2)
para("The feature was tested with the laptop's real camera and with simulated boards: the camera opened at "
     "640 x 480 and a captured frame was read. On the test photo of Figure 7, a printed page held at a slight "
     "angle, all four lines were read correctly with confidence scores between 0.993 and 1.000, and the 71 "
     "characters were sent through the simulated link at 5.5 characters/s (Figure 5). Sending camera text "
     "through the real fiber uses exactly the same path as sending a file, which was tested on the hardware, "
     "but it has not yet been tried on the real boards.")
bullets(["Large, dark, printed text in good light works best. Handwriting, small print and glare from shiny "
         "paper cause misread letters, which is why the text can be edited before it is sent.",
         "Only plain ASCII can be sent over the link; any other character (for example an accented letter) "
         "is sent as '?'.",
         "Text is sent at the link's rate of about 5.5 characters/s, so a full page of 2000 characters takes "
         "about 6 minutes. The camera saves the typing, not the transmission time."])

# ------------------------------------------------------------------ part 4

h("Part 4: The Protocol", 1)
para("The protocol decides what the bits on the fiber mean. It has three layers: the **source byte** "
     "(what is being sent), the **channel code** (how it is protected) and the **frame** (how it is turned "
     "into light).")

h("4.1 Source: Morse or ASCII", 2)
para("Every character is one byte, and its top bit says what kind it is (Figure 8):")
bullets(["**Typed text (ASCII):** the normal 7-bit ASCII code, so the top bit is 0. 'A' = 0x41 = 0100 0001.",
         "**Keyed Morse:** the top bit is 1. The dots and dashes are written as bits (dot = 0, dash = 1) "
         "behind a *marker* 1 that shows where they start; the bits before the marker are 0. "
         "A ( .- ) = 1 0000 1 01 = 0x85. A word space is the marker alone: 1 000000 1 = 0x81."])
figure("fig_morse_byte.png", 14.5, "The two kinds of byte")
para("So Morse is really sent as Morse: the dots and dashes travel through the fiber, and the *receiver* "
     "looks them up and turns them into a letter. Up to six symbols fit, which covers all letters and "
     "digits. The button timing is given in Table 8.")
table("Morse key timing", ["Action on the button", "Meaning"], [
    ["Press shorter than 0.4 s", "dot"],
    ["Press between 0.4 s and 2 s", "dash"],
    ["Hold 2 s or longer", "word space (sent at once)"],
    ["No press for 1.5 s", "letter finished: it is sent"],
], [8.0, 8.4])

h("4.2 Channel Coding: Hamming (7,4)", 2)
para("A channel code adds extra (parity) bits so the receiver can find and correct errors caused by noise, "
     "weak light or misalignment. This project uses the Hamming code of the course's solved example "
     "(Lecture 8), defined by the generator matrix:")
matrix([[1, 0, 0, 0, 0, 1, 1], [0, 1, 0, 0, 1, 0, 1], [0, 0, 1, 0, 1, 1, 0], [0, 0, 0, 1, 1, 1, 1]], "G =", sep_col=4)
para("**1) Channel coding rate.** Each codeword carries k = 4 data bits in n = 7 bits:")
eq("Rc = k / n = 4 / 7 = 0.571")
para("**2) Type of code.** G has the form $[I₄ ⋮ P₄ₓ₃]$, so the code is **systematic**: the first four "
     "bits of every codeword are the data bits themselves, and the last three are parity bits.")
para("**3) Encoding.** The codeword is c = d·G. Written out, the parity bits are:")
eq("c₁ = d₁,  c₂ = d₂,  c₃ = d₃,  c₄ = d₄", number=False)
eq("c₅ = d₂ ⊕ d₃ ⊕ d₄,    c₆ = d₁ ⊕ d₃ ⊕ d₄,    c₇ = d₁ ⊕ d₂ ⊕ d₄")
rows = []
for v in range(16):
    d = [(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1]
    c = d + [d[1] ^ d[2] ^ d[3], d[0] ^ d[2] ^ d[3], d[0] ^ d[1] ^ d[3]]
    rows.append(["".join(map(str, d)), "".join(map(str, c[:4])) + " " + "".join(map(str, c[4:])),
                 str(sum(c)) if v else "-"])
table("Encoding table of the Hamming (7,4) code", ["Data d₁d₂d₃d₄", "Codeword c₁…c₄ c₅c₆c₇", "Weight w"],
      rows, [4.4, 5.6, 3.0], first_bold=False, center=True, size=9.5)
para("The smallest non-zero weight is 3, so the minimum Hamming distance is $dₘᵢₙ$ = 3.")
para("**4) Error-correcting capability.**")
eq("rc = ⌊(dₘᵢₙ − 1) / 2⌋ = ⌊(3 − 1) / 2⌋ = 1 correctable error per codeword")
eq("2^(n−k) − (n + 1) = 8 − 8 = 0   (no extra error patterns)")
para("The code corrects every single-bit error in a codeword, and it uses all of its syndromes to do so: "
     "it is a **perfect code**. The price is that two errors in the same codeword cannot be corrected and are "
     "even 'corrected' into the wrong data.")
para("**5) Syndrome table.** Since G = [I | P], the parity-check matrix gives:")
matrix([[0, 1, 1], [1, 0, 1], [1, 1, 0], [1, 1, 1], [1, 0, 0], [0, 1, 0], [0, 0, 1]], "Hᵀ =")
eq("S = r · Hᵀ:   S₁ = r₂⊕r₃⊕r₄⊕r₅,   S₂ = r₁⊕r₃⊕r₄⊕r₆,   S₃ = r₁⊕r₂⊕r₄⊕r₇")
srows = []
synd = {0: "000", 1: "011", 2: "101", 3: "110", 4: "111", 5: "100", 6: "010", 7: "001"}
for k in range(8):
    e = ["0"] * 7
    if k:
        e[k - 1] = "1"
    srows.append(["".join(e), synd[k], "none" if k == 0 else "bit %d" % k])
table("Syndrome table", ["Error pattern e₁…e₇", "Syndrome S₁S₂S₃", "Wrong bit"], srows, [5.0, 4.4, 3.6],
      first_bold=False, center=True)
para("**6) Decoding.** The receiver computes S from the received word r. If S = 000 the codeword is "
     "accepted; otherwise the table gives the error pattern e and the corrected codeword is c = r ⊕ e. "
     "The data are its first four bits. Figure 9 shows the whole process for the letter 'A' with one bit "
     "flipped on the way.")
figure("fig_hamming.png", 16.4, "Hamming (7,4) encoding, a single-bit error and its correction for 'A'")

h("4.3 Why the Hamming Code Helps", 2)
para("If each bit is wrong with probability p, an uncoded byte (8 bits) is wrong with probability about "
     "8p. A coded byte is wrong only if one of its two codewords has two or more errors:")
eq("P(byte wrong) ≈ 2 · C(7,2) · p² = 42 p²")
para("At p = 10⁻³ this is 4.2 × 10⁻⁵ instead of 8 × 10⁻³, about 190 times fewer wrong characters, at the "
     "cost of sending 14 bits instead of 8. The transmitter can also flip bits on purpose: with one flipped "
     "bit per codeword every character still arrives correctly and the receiver counts the corrections; with "
     "two the characters come out wrong, which demonstrates the limit $rc$ = 1 from the lecture.")

h("4.4 Framing and On-off Keying", 2)
para("The bits are sent by **on-off keying (OOK)**: laser on for a 1, off for a 0, each bit lasting "
     "10 ms (100 bit/s). The receiver needs to know where a character starts, so each one is sent as a "
     "frame (Figure 10):")
bullets(["a **start bit** (light), which the receiver waits for after a dark period;",
         "the **14 code bits**, high-half codeword first;",
         "**3 idle bits** (dark), so the next start bit is always a clear dark-to-light step."])
figure("fig_frame.png", 16.4, "Frame of the typed letter 'A' on the fiber")
para("The transmitter times every bit from the start bit (bit k starts at $t₀ + k·10$ ms), so timing "
     "errors do not add up. The receiver samples each bit three times around its middle and takes the "
     "majority, which rejects short spikes. Each sample is the **sum of 8 ADC readings**, so a weak signal "
     "of 1-2 counts gives a level of 8-16 while darkness stays at 0; a bit is a 1 when this level is above "
     "the threshold. The threshold is set from the alignment reading (half of the peak) and saved in "
     "EEPROM.")

h("4.5 Data Rate", 2)
table("Data rate of the link", ["Quantity", "Value"], [
    ["Bit rate on the fiber", "100 bit/s (10 ms per bit)"],
    ["Bits per character", "1 start + 14 code + 3 idle = 18"],
    ["Time per character", "180 ms"],
    ["Characters per second", "≈ 5.5"],
    ["Useful bits / sent bits", "8 / 18 = 44 %"],
    ["A 1000-character text file", "≈ 3 minutes"],
], [7.0, 9.4])
para("The rate is limited on purpose: a slow bit rate leaves time for the weak, slow phototransistor "
     "signal to settle, and for a demonstration reliability matters more than speed.")

# ------------------------------------------------------------------ part 5

h("Part 5: Testing", 1)
para("The link is brought up in stages so that each part is proven before the next is added (Table 12). "
     "The wire test replaces the fiber with a resistor divider from D8 to A0, which checks all of the coding "
     "and timing without any optics.")
table("Test procedure", ["Test", "How", "Expected result"], [
    ["Alignment", "Laser ON, receiver in alignment mode", "light reading clearly above the dark reading; set threshold to half the peak"],
    ["Wire link", "D8 -> 100 kΩ -> A0, A0 -> 10 kΩ -> GND", "every character arrives, no corrections"],
    ["Text", "type HELLO in the control panel", "HELLO on the LCD and PC"],
    ["Morse", "key .- on the button", "receiver shows .- = A"],
    ["1 error per codeword", "error injection 1, send text", "text correct; corrections counted (2 per character)"],
    ["2 errors per codeword", "error injection 2, send text", "wrong characters: beyond the code's capability"],
    ["Fiber link", "repeat the tests through the fiber", "same results as the wire link"],
    ["File", "send a .txt file", "the file appears on the PC and can be saved"],
    ["Camera", "Open camera, hold up a printed page, Capture, Send", "the page's text appears on the LCD and PC"],
], [3.4, 5.6, 7.4], size=9.5)

# ------------------------------------------------------------------ conclusion + references

h("Conclusion", 1)
para("The project builds a complete, if small, optical fiber link. A Morse key or the PC produces one byte "
     "per character, the Hamming (7,4) code of the solved example turns it into two 7-bit codewords, and "
     "the bits are sent as 10 ms pulses of 650 nm laser light through a 1 m OM3 multimode patch cord with SC "
     "connectors. A silicon phototransistor and an ATmega328P recover the bits, correct one error per "
     "codeword with the syndrome table and show the result on an LCD and a PC. With an open-source OCR "
     "library, the PC can also read a printed page through the laptop camera and send its text over the "
     "same link.")
para("Multimode OM3 fiber was the right channel: with NA = 0.2 and a 50 µm core it accepts the light of a "
     "hand-aligned laser module, while its fiber loss (≈ 0.007 dB) and dispersion (picoseconds) are "
     "negligible over 1 m. The real limit of the link is coupling the light into and out of the core, which "
     "costs tens of decibels and is handled by careful alignment, a large load resistor, oversampling and "
     "the error-correcting code. The Hamming code makes single-bit errors invisible to the user and its "
     "limit can be shown live by injecting two errors per codeword.")

h("References", 1)
refs = ["G. Keiser, Optical Fiber Communications, 5th ed., New York, NY, USA: McGraw-Hill, 2015.",
        "J. M. Senior and M. Y. Jamro, Optical Fiber Communications: Principles and Practice, 3rd ed., "
        "Harlow, U.K.: Pearson, 2009.",
        "Optical fibres - Part 2-10: Product specifications - Sectional specification for category A1 "
        "multimode fibres, IEC 60793-2-10.",
        "Detail Specification for 850-nm Laser-Optimized, 50-µm Core Diameter/125-µm Cladding Diameter "
        "Class Ia Graded-Index Multimode Optical Fibers, TIA-492AAAC.",
        "R. W. Hamming, \"Error detecting and error correcting codes,\" Bell System Technical Journal, vol. 29, "
        "no. 2, pp. 147-160, 1950.",
        "Communications-3 course notes, \"Lecture 8: Channel coding - linear block codes and Hamming codes,\" "
        "Modern Academy for Engineering and Technology, 2026.",
        "International Morse code, Recommendation ITU-R M.1677-1, International Telecommunication Union, 2009.",
        "ATmega328P datasheet, Microchip Technology Inc.",
        "RapidAI, \"RapidOCR: OCR toolbox based on ONNXRuntime, OpenVINO and PaddlePaddle,\" "
        "https://github.com/RapidAI/RapidOCR.",
        "Y. Du et al., \"PP-OCR: A practical ultra lightweight OCR system,\" arXiv:2009.09941, 2020.",
        "M. Liao, Z. Wan, C. Yao, K. Chen and X. Bai, \"Real-time scene text detection with differentiable "
        "binarization,\" in Proc. AAAI Conference on Artificial Intelligence, 2020.",
        "B. Shi, X. Bai and C. Yao, \"An end-to-end trainable neural network for image-based sequence "
        "recognition and its application to scene text recognition,\" IEEE Trans. Pattern Analysis and "
        "Machine Intelligence, vol. 39, no. 11, pp. 2298-2304, 2017.",
        "A. Graves, S. Fernández, F. Gomez and J. Schmidhuber, \"Connectionist temporal classification: "
        "labelling unsegmented sequence data with recurrent neural networks,\" in Proc. ICML, 2006."]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(1.2)
    p.paragraph_format.first_line_indent = Cm(-1.2)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(1.2))
    runs(p, "[%d]\t%s" % (i, r), 11)

doc.save(OUT)
print("saved", OUT)
