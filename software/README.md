# PC software

`fiber_gui.py` - one window with a Transmitter half and a Receiver half.

```
pip install pyserial
pip install opencv-python rapidocr   # only for "Open camera"
python fiber_gui.py            # real boards (Uno = transmitter, CP2102 board = receiver)
python fiber_gui.py --demo     # no hardware: both boards are simulated
```

- **Transmitter:** laser on/off, error injection (0 / 1 / 2 bits per codeword), send typed text,
  send a `.txt` file (line breaks are kept), and a Morse mode panel that shows every dot, dash,
  letter and word space you key on the push button.
- **Open camera:** live laptop camera; *Capture* reads the text in the photo with
  [RapidOCR](https://github.com/RapidAI/RapidOCR) (offline). You can edit it, then *Send* sends it
  like a file. See the main README and report Sections 3.4-3.6 for how the OCR works.
- **Receiver:** the received message (save it as .txt), the last character with its Hamming
  codewords, counters (characters, Morse letters, bits corrected, bit error rate), and alignment
  with a live light bar and one-click threshold.

The ports are picked automatically (Arduino = TX, CP210x = RX). Close the PlatformIO serial
monitor first: only one program can hold a port. Connecting resets the board; the buttons
come alive after about 3 s.

The app only sends the same commands as the serial monitor (`/on`, `/off`, `/err n`, `/nl`,
`/align`, `/th n`, `/clear`), so the firmware works the same with or without it.
