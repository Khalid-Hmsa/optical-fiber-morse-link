# TASK — Transmitter (Arduino Uno firmware + TX GUI)

> **Status (2026-12-12): OUTDATED. The firmware is done** (`firmware/*/src/main.cpp`) and the protocol changed
> to Hamming (7,4) with a Morse/ASCII flag bit: see `docs/02_PROTOCOL_SPEC.md`. Ignore the firmware sections and
> the serial commands below. Only the GUI idea is still open, and it must use the new commands.

> **How to use this file with your AI:** give it this file, `docs/02_PROTOCOL_SPEC.md` and the existing code
> `firmware/tx_morse_uno/tx_morse_uno.ino`. Tell it: "Implement this task. The protocol spec is fixed — don't
> change the byte frame, the Hamming bit order, the Morse byte packing or the serial commands."

## Context
One-way optical fiber link. An Arduino Uno switches a KY-008 laser (laser on = 1) into an OM3 fiber. The
receiver is a custom ATmega328P board written by a teammate at the same time, so **the protocol spec is the
only thing you can rely on**. Deadline: end of tomorrow. Simple and working beats clever.

Wiring: laser `S` → **D8**, laser `−` → GND, push button between **D2** and GND (`INPUT_PULLUP`).

## What exists
`firmware/tx_morse_uno/tx_morse_uno.ino`: push-button Morse input (short = dot, medium = dash, long ≥ 2 s =
word space, 1.5 s pause = end of character), Morse → letter decoding, Hamming (13,8) encoder, and a sender
using a `0xAA`/`0xD3` preamble at 10 ms/bit. **Keep the button logic and the Hamming encoder.**

## Changes to make (edit `tx_morse_uno.ino` in place)

In order of priority:

1. **New byte sender** `sendByte(uint8_t b)` (spec §2): start bit (1), then the 13 codeword bits, then laser
   OFF for 3 bit times. **Remove the preamble and sync bytes.** Absolute timing: take `t0 = micros()` and
   busy-wait until `t0 + k*BIT_US` before bit `k`. `#define BIT_US 10000` at the top.
2. **Morse → byte** (spec §3.1): when a character is finished, pack the keyed string into
   `(LEN << 5) | PATTERN` (dot = 0, dash = 1, first symbol = most significant) and send it. Long press →
   send `0x00`. Strings longer than 5 symbols → discard and print `I,TOO_LONG`. The Morse decoding table is no
   longer needed for sending (keep it only if you want to print the letter). Print `K,<pattern>` (`K,_` for space).
   Check against the table in spec §3.1: `.-` must give `0x41`, `-.-` → `0x65`.
3. **Error injection** `E,<n>`: before sending each codeword, flip `n` *different* random positions out of
   13 (`random(13)`). `E,1` → the RX must correct everything; `E,2` → the RX must flag every byte. This is
   the main demo of the channel code — don't skip it.
4. **Serial commands** at 57600 baud (spec §4): `D,<hex>` (send 1–16 bytes, reply `OK` when done), `L,1`/`L,0`
   (laser steady on/off for alignment), `E,<n>`. Unknown → `ERR`. Read characters into a small buffer until
   `\n`. Don't print anything while a byte is being sent.
5. Print `I,READY` at boot, `I,DOT` / `I,DASH` on button events.

Self-test: print the codewords of `0x00, 0xFF, 0x41, 0x4B, 0x20` once at boot (behind a `#define SELFTEST`)
and compare them with spec §3.

## TX GUI — `software/tx_gui.py`
Python 3 + `tkinter` (built in) + `pyserial` (`pip install pyserial`). One window:

- COM port dropdown + Connect (wait 2 s after opening: the Uno resets).
- **Laser ON / OFF** buttons (`L,1` / `L,0`).
- **Error injection** 0 / 1 / 2 (`E,n`).
- **Choose file** + **Send file**: refuse files > 4096 bytes. Send the data as `D,<hex>` lines of 16 bytes,
  waiting for `OK` after each. Show progress, size and **CRC-16** (`binascii.crc_hqx(data, 0xFFFF)`) and an
  estimated time (17 × BIT_US per byte).
- **Text box + Send text**: same as a file (encode the text as ASCII bytes).
- Log pane with everything the Uno prints.
- Read the serial port in a background thread; update widgets with `root.after(...)` (tkinter isn't thread safe).

## Testing without the fiber
Wire link: D8 → 100 kΩ → RX board A0, A0 → 10 kΩ → GND, **plus a GND wire between the boards**. The RX sees
~0.45 V, like the real phototransistor.

## Done when
- Keyed Morse letters and spaces appear on the RX LCD.
- `E,1` → text still arrives perfectly and the RX reports corrections; `E,2` → the RX flags every byte.
- A 500-byte text file sent from `tx_gui.py` shows the same size and CRC-16 in `rx_gui.py`.
