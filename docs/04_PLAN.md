# 04 — Two-Day Plan, Priorities and Demo Script

## Status (2026-12-12)
Khalid builds everything; Claude writes the code. Both firmwares are done (`02_PROTOCOL_SPEC.md`).
Bring-up order: `05_BRINGUP_STEPS.md`.

## Priorities: in this order, stop where time runs out
| Level | Feature | Why |
|---|---|---|
| **P0 – must** | Morse button → Hamming → laser → fiber → LCD | That *is* the project |
| **P0 – must** | Error injection `/err 1` / `/err 2` | Proves the channel code works, whatever the fiber does that day |
| P1 | Typed text over the fiber (already works) | Shows ASCII and Morse sharing one link |
| P2 | Small text file from a PC app | Nice extra, only if P0 is solid |
| P3 | Measurements: R_L table, BER, capacity | Numbers for the slides |

## Speed reality check
One byte = 18 bit times = 180 ms at 100 bit/s → about 5.5 characters per second. A 500-byte text takes ~1.5 min.

## Demo script (≈ 5 min)
1. Show the hardware, trace the light path. With `/on`, point the fiber end at paper.
2. Tap a word in Morse → the LCD shows each pattern and its letter. "The Morse itself goes down the fiber; the receiver decodes it."
3. Type a sentence in the transmitter's monitor → it appears on the LCD. "Same link, ASCII this time; the top bit tells them apart."
4. `/err 1` → send again → still correct, the Fix counter rises. "One bit flipped in every 7-bit codeword; Hamming (7,4) fixes all of them."
5. `/err 2` → send again → wrong characters. "Two errors in one codeword: d_min = 3 can only correct one. The decoder 'fixes' the wrong bit."
6. Measurements: R_L table, BER and capacity.
7. Limitations, and what a real system does (PIN photodiode + TIA, 850 nm VCSEL, extended Hamming / interleaving, ARQ over a return fiber).

## Fallbacks
- Fiber alignment lost on the day → wire link ("the electrical equivalent") + a backup video.
- Weak light → bigger R_L (470k) or slower bit rate (`BIT_US 20000` in both programs).
