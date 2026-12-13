# Optical Fiber Communication Link — Morse, Hamming Codes and File Transfer over OM3 Fiber

A one-way optical fiber link built from low-cost parts that demonstrates the full digital
communication chain: **source coding (Morse / ASCII) → channel coding (Hamming 7,4) →
on-off keying of a 650 nm laser → 1 m OM3 multimode fiber → phototransistor detection → error
correction → Morse decoding → LCD / PC.** Morse is keyed live on a push button and sent as Morse;
typed text is sent as ASCII. The top bit of each byte tells the receiver which one it is.

## Documentation
| File | What's in it |
|---|---|
| [docs/01_SYSTEM_OVERVIEW.md](docs/01_SYSTEM_OVERVIEW.md) | Architecture, layers, theory talking points, limitations |
| [docs/02_PROTOCOL_SPEC.md](docs/02_PROTOCOL_SPEC.md) | **The protocol on one page**: Morse/ASCII byte, Hamming (7,4), frame, serial commands |
| [docs/03_HARDWARE_AND_FIBER.md](docs/03_HARDWARE_AND_FIBER.md) | Wiring, R_L trade-off, how to couple and glue the fiber |
| [docs/04_PLAN.md](docs/04_PLAN.md) | Who does what, priorities, timeline, demo script, fallbacks |
| [docs/05_BRINGUP_STEPS.md](docs/05_BRINGUP_STEPS.md) | **Start here for hardware:** step-by-step bring-up with circuit diagrams |
| [docs/tasks/](docs/tasks/) | Old team briefs (outdated: the firmware is done) |

## Repository layout
```
firmware/
  tx_link_test/     PlatformIO (Uno): 1 kHz / 2 Hz laser test signal — verified light through the fiber
  tx_morse_uno/     PlatformIO (Uno) transmitter: Morse button / typed text + Hamming(7,4) + OOK
  rx_atmega328/     PlatformIO receiver (custom ATmega328P): sampling + Hamming(7,4) decode + Morse decode + LCD
software/           (optional, not written) PC apps for file transfer
docs/               documentation, reference PDFs (Lecture 8 = the Hamming code used), archive
fiber.code-workspace  open this in VS Code: both firmware projects + docs
```

## Hardware summary
- **TX:** Arduino Uno, KY-008 red laser in an SC coupler, push button.
- **Channel:** 1 m OM3 50/125 µm multimode patch cord, SC/UPC, two SC–SC couplers.
- **RX:** custom ATmega328P board (16x2 LCD, CP2102 USB-serial), 3DU33 phototransistor + 220 kΩ load resistor on A0.
