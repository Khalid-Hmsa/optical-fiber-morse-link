# Optical Fiber Link: Morse Code and Text over OM3 Fiber with Hamming (7,4)

**Repository:** https://github.com/Khalid-Hmsa/optical-fiber-morse-link

A one-way optical fiber link built from low-cost parts. It contains the full digital
communication chain: **source byte (Morse or ASCII) → Hamming (7,4) channel code → on-off keying of
a 650 nm laser → 1 m OM3 multimode fiber → phototransistor → error correction → Morse decoding →
LCD and PC.**

- **Morse** is keyed live on a push button and sent as Morse (the dots and dashes themselves); the
  receiver turns it into a letter.
- **Text** (typed, a whole `.txt` file, or read from a printed page with the **laptop camera**) is
  sent as ASCII.
- The top bit of each byte tells the receiver which one it is.
- Every byte becomes two 7-bit Hamming codewords, so one wrong bit per codeword is corrected. The
  transmitter can flip 1 or 2 bits on purpose to show what the code can and cannot fix.

Course project for Optical Fiber Communications (ELCn431), Modern Academy for Engineering and
Technology, 2026.

<p align="center">
  <img src="docs/report/figures/fig_block_diagram.png" width="900" alt="Block diagram of the link">
</p>

## Photos

| Receiver board | Transmitter board | Aligning the laser into the coupler |
|---|---|---|
| <img src="docs/photos/receiver_board.jpg" width="260"> | <img src="docs/photos/transmitter_board.jpg" width="260"> | <img src="docs/photos/laser_alignment.jpg" width="320"> |
| ATmega328P, 16x2 LCD, 3DU33 phototransistor glued into an aqua SC adapter | KY-008 laser module and its SC adapter | Laser on; the adapter holds the fiber's ferrule in front of the laser |

**PC control panel** (`software/fiber_gui.py`, shown here in demo mode):

<p align="center">
  <img src="docs/report/figures/fig_gui.png" width="900" alt="PC control panel">
</p>

## Quick start

1. **Flash the boards** (PlatformIO; open `fiber.code-workspace` in VS Code):
   - `firmware/tx_morse_uno` → Arduino Uno (transmitter)
   - `firmware/rx_atmega328` → receiver board through its CP2102 (board type `uno`)
2. **Run the control panel:**
   ```
   pip install pyserial
   pip install opencv-python rapidocr    # only for the camera feature
   python software/fiber_gui.py          # real boards
   python software/fiber_gui.py --demo   # no hardware, both boards simulated
   ```
3. **Align:** press *Laser ON* on the transmitter side and *Start alignment* on the receiver side,
   adjust until the light bar peaks, stop, then press *Use suggested* to set the threshold.
4. **Send:** type text, pick a `.txt` file, press *Open camera* and capture a printed page, or switch
   on *Morse mode* and key on the button.

Without the PC app, both boards also work from any serial monitor at 57600 baud
(TX: `/on`, `/off`, `/err 0|1|2`, any text; RX: `/align`, `/th <n>`, `/clear`).

## How it works (short)

| Layer | What happens |
|---|---|
| Source | Typed character → ASCII `0xxxxxxx`. Keyed Morse → `1`, zero padding, a marker `1`, then dot = 0 / dash = 1 (`.-` = `0x85`). |
| Channel code | Each byte → two 4-bit halves → two Hamming (7,4) codewords (the Lecture 8 solved example, G = [I₄ \| P]). Rate 4/7, d_min = 3, corrects 1 bit per codeword. |
| Frame | Start bit (light) + 14 code bits + 3 dark bits = 18 bits = 180 ms per character (≈ 5.5 characters/s). |
| Physical | OOK at 100 bit/s: laser on = 1. Receiver: sum of 8 ADC readings (1.1 V reference) vs. a threshold, 3 samples per bit, majority vote. |

Full details: [docs/02_PROTOCOL_SPEC.md](docs/02_PROTOCOL_SPEC.md) and the report.

## Reading text from the laptop camera

*Open camera* in the control panel shows the live camera. Press *Capture*, and the photo's text is
read with optical character recognition (OCR). You can edit it, then *Send* puts it over the link
exactly like a `.txt` file (ASCII → Hamming → laser), so the firmware did not change.

The OCR is not written here. It uses [RapidOCR](https://github.com/RapidAI/RapidOCR), which runs
the PaddleOCR **PP-OCR** models offline on the CPU with onnxruntime, and **OpenCV** for the camera.
Inside RapidOCR, each photo goes through four steps:

1. **Detection (DBNet):** a neural network gives every pixel a probability of being text. A learned
   threshold turns that into boxes, one per line of text.
2. **Crop and straighten:** each box is cut out, rotated level and scaled to a fixed height.
3. **Direction:** a small classifier flips lines that are upside down.
4. **Recognition (CRNN/SVTR + CTC):** the line is read left to right as narrow columns. Each column
   gets a probability for every character or a "blank", and CTC decoding merges the repeats and
   drops the blanks (`HH-EE-LL-LL-O` → `HELLO`). Each line also gets a confidence score.

It takes about 2 s per photo on the project laptop (4 s the first time, while the models load).
Large, dark printed text in good light works best, and it does poorly on handwriting. This was tested
with the real camera and simulated boards, but not yet over the real fiber.

<p align="center">
  <img src="docs/report/figures/fig_ocr_pipeline.png" width="900" alt="Camera to OCR to fiber">
</p>
<p align="center">
  <img src="docs/report/figures/fig_camera.png" width="420" alt="Camera window">
</p>

## Hardware

- **TX:** Arduino Uno; KY-008 650 nm laser on D8; push button D2 → GND.
- **Channel:** 1 m OM3 50/125 µm multimode patch cord, SC/UPC; two aqua SC adapters used as holders
  for the laser and the phototransistor.
- **RX:** custom ATmega328P board (16 MHz, Uno bootloader); 3DU33 phototransistor (5 V → C, E → A0
  and R_L → GND, R_L = 220 kΩ, 1 MΩ for weak light); 16x2 LCD on D2–D7; CP2102 USB-serial.

## Documentation

| File | What's in it |
|---|---|
| [docs/report/Optical_Fiber_Link_Report.pdf](docs/report/Optical_Fiber_Link_Report.pdf) | **The project report**: fiber theory (NA, modes, why multimode), circuits, camera OCR (Sections 3.4-3.6), protocol, Hamming code, tests |
| [docs/02_PROTOCOL_SPEC.md](docs/02_PROTOCOL_SPEC.md) | The protocol on one page |
| [docs/05_BRINGUP_STEPS.md](docs/05_BRINGUP_STEPS.md) | Step-by-step bring-up with wiring diagrams and the wire-link test |
| [docs/01_SYSTEM_OVERVIEW.md](docs/01_SYSTEM_OVERVIEW.md) | Architecture, layers, limitations |
| [docs/03_HARDWARE_AND_FIBER.md](docs/03_HARDWARE_AND_FIBER.md) | Wiring, load resistor trade-off, coupling and gluing the fiber |
| [software/README.md](software/README.md) | The control panel |

## Repository layout

```
firmware/
  tx_morse_uno/        transmitter (Uno): Morse button / text, Hamming encoder, OOK framing
  rx_atmega328/        receiver (ATmega328P): detection, Hamming decoder, Morse decoder, LCD
  tx_link_test/        first test: 1 kHz / 2 Hz laser signal
software/fiber_gui.py  PC control panel for both boards (--demo for no hardware)
docs/
  report/              report (.docx/.pdf) and the scripts that generate it and its figures
  photos/              build photos
  archive/, tasks/     older code and team briefs
fiber.code-workspace   VS Code workspace with both firmware projects
```

The report is generated: `python docs/report/make_figures.py`, `python docs/report/build_report.py`,
then `docs/report/export_pdf.ps1` (needs Microsoft Word) for the PDF.
