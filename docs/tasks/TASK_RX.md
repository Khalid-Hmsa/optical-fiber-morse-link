# TASK — Receiver (ATmega328 firmware + RX GUI)

> **Status (2026-12-12): OUTDATED. The firmware is done** (`firmware/*/src/main.cpp`) and the protocol changed
> to Hamming (7,4) with a Morse/ASCII flag bit: see `docs/02_PROTOCOL_SPEC.md`. Ignore the firmware sections and
> the serial commands below. Only the GUI idea is still open, and it must use the new commands.

> **How to use this file with your AI:** give it this file, `docs/02_PROTOCOL_SPEC.md` and the existing code
> `firmware/rx_atmega328/rx_atmega328.ino`. Tell it: "Implement this task. The protocol spec is fixed — don't
> change the byte frame, the Hamming bit order, the Morse byte packing or the serial commands."
> Board details: `docs/reference/MicroprocessorProjectDocumentationLI.pdf` (section "Hardware Implementation").

## Context
One-way optical fiber link. The receiver is a custom ATmega328P board (16 MHz crystal, Uno bootloader, upload
as "Arduino Uno" through its CP2102). LCD 16x2, 4-bit: RS = D2, E = D3, D4..D7 = D4..D7. The phototransistor's
emitter goes to **A0** with a load resistor to GND. The signal is only ~0.05–0.3 V, so read it with the
**ADC on the internal 1.1 V reference**. The TX is written by a teammate at the same time — **the protocol spec
is the only thing you can rely on.** Deadline: end of tomorrow.

## What exists
`firmware/rx_atmega328/rx_atmega328.ino`: OOK receiver with mid-bit 3-sample majority voting and edge
re-timing, a `0xAA`/`0xD3` sync search, Hamming (13,8) decoder, LCD typewriter output, corrected/dropped
counters, Morse table, ADC mode (`RX_USE_ADC`). **Keep the bit sampling, the Hamming decoder, the Morse table
and the LCD functions.**

## Changes to make (edit `rx_atmega328.ino` in place)

In order of priority:

1. **Alignment mode — do this first, the fiber person needs it today.** If **A1 is jumpered to GND at boot**:
   don't receive anything; ~20×/s show `ADC:<value> PK:<peak>` on row 0 and a 16-character bar graph on row 1.
   This is the "power meter" used to glue the fiber parts at the best position.
2. **ADC input by default**: `RX_USE_ADC 1`, `analogReference(INTERNAL)`, signal on A0. Speed up the ADC
   (prescaler 32): `ADCSRA = (ADCSRA & ~0x07) | 0x05;`. `ADC_THRESHOLD` stays a constant: set it to about
   half of the "laser ON" value read in alignment mode.
3. **New byte frame** (spec §2): replace the preamble/sync search with: wait for idle → wait for rising edge →
   sample the middle of the start bit (must be 1, else ignore as a glitch) → sample 13 bits → decode. Same
   `#define BIT_US` as the TX.
4. **Morse mode (default)** (spec §3.1): unpack `LEN = b >> 5`, `PATTERN = b & 0x1F` into a dot/dash string,
   look it up in the Morse table, print the letter on row 1 (typewriter, as now) and the pattern + counters on
   row 0 (as now). `0x00` → space. Not found or LEN > 5 → `?`. Status 2 → print `#`. Send `K,<char>,<s>` to Serial.
5. **File mode** (`F,1` from the PC; `F,0` back): send every byte as `B,<hh>,<s>`, even status 2. LCD row 0
   `FILE MODE`, row 1 the byte count — update it only every 16 bytes (the LCD is slow).
6. **Serial** at 57600: check for commands (`F,1`, `F,0`, `1,<text>`, `2,<text>`) only while waiting for a
   start bit — never in the middle of a byte. Print `I,READY` at boot.

## RX GUI — `software/rx_gui.py`
Python 3 + `tkinter` + `pyserial`. One window:

- COM port dropdown + Connect (wait 2 s, the board resets).
- **Morse pane**: append characters from `K,` lines.
- **Receive file** button → sends `F,1`, clears the buffer, collects `B,` bytes. Ends after **2 s with no
  byte** or on **Finish**, then sends `F,0`. Shows size, **CRC-16** (`binascii.crc_hqx(data, 0xFFFF)`) and the
  content if it's text; **Save as…** button.
- **Statistics**: bytes received, corrected (status 1), uncorrectable (status 2), and
  **estimated BER = corrected / (bytes × 13)** plus capacity **C = 1 − H2(BER)**. Reset button.
- **Send to LCD**: text box + buttons → `1,<text>` / `2,<text>`.
- Background thread for serial reading, `root.after(...)` for widget updates.

## Testing without the fiber
Ask for the wire link: TX D8 → 100 kΩ → A0, A0 → 10 kΩ → GND, plus a common GND wire.

## Done when
- Alignment mode works (today).
- Keyed Morse letters and spaces from the TX appear on the LCD.
- TX `E,1` → everything arrives correctly and the corrected counter rises; `E,2` → every byte shows `#`.
- A 500-byte file shows the same size and CRC-16 as in the TX GUI.
