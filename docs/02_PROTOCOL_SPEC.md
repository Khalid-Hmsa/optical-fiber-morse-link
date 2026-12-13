# 02 — Protocol Specification (the whole thing on one page)

```
 button ──> dots/dashes ──> Morse byte  ─┐                                         ┌─> Morse byte ─> letter ─┐
                                         ├─> Hamming(7,4) x2 ─> laser ══ fiber ══> ┤                          ├─> LCD + monitor
 typed text ──────────────> ASCII byte  ─┘     (Uno)                    (RX board) └─> ASCII byte ────────────┘
```

No modes. Every byte travels the same way; its **top bit** says whether it is Morse or ASCII.

---

## 1. Physical layer

| Item | Value |
|---|---|
| Modulation | On-off keying: **laser ON = 1, laser OFF = 0**. Idle = OFF |
| Bit time | `BIT_US = 10000` µs (100 bit/s), the same constant in both programs |
| TX timing | Absolute clock: bit `k` starts at `t0 + k*BIT_US` (no drift) |
| RX sampling | Wait for light (start bit), then read the middle of each bit 3 times, majority wins |
| RX threshold | Light level = sum of 8 ADC readings on the 1.1 V reference (1 count ≈ 1.07 mV), so weak light of 1-2 counts reads 8-16. Set with `/th <n>` (same units as `/align`), saved in EEPROM (default 6) |

## 2. The byte: Morse or ASCII

| Top bit | Type | Rest of the byte |
|---|---|---|
| `0` | **ASCII** (typed text, files later) | the 7-bit ASCII code |
| `1` | **Morse** (the button) | a marker `1`, then the dots and dashes, right-aligned. **dot = 0, dash = 1** |

The marker tells the receiver where the Morse pattern starts, so lengths 0–6 need no separate length field.

| Keyed | Byte (binary) | Hex |
|---|---|---|
| `.` (E) | `1 00000 1 0` | `0x82` |
| `-` (T) | `1 00000 1 1` | `0x83` |
| `.-` (A) | `1 0000 1 01` | `0x85` |
| `-.-` (K) | `1 00 1 101` | `0x8D` |
| `-----` (0) | `1 0 1 11111` | `0xBF` |
| word space (hold ≥ 2 s) | `1 000000 1` | `0x81` |

The Morse is decoded into a letter **only at the receiver**, so source decoding really happens at the far end.
Typed text must be plain ASCII (below 0x80). Binary files would need all 8 bits, so file transfer is limited to text files.

## 3. One byte on the fiber (18 bit times = 180 ms)

```
 dark | START=1 | c1..c7 of the HIGH 4 bits | c1..c7 of the LOW 4 bits | dark x3 | next byte
```

- The byte is split into two 4-bit halves, high half first. Each half becomes one 7-bit Hamming codeword (§4).
- The 3 dark bits give the receiver time to update the LCD and find the next start bit.
- Efficiency: 8 data bits / 18 bit times = 44%. About 5.5 bytes per second.

## 4. Channel code: Hamming (7,4), the solved example from Lecture 8

Systematic, `G = [I₄ | P]`. Data d1..d4, d1 = most significant.

```
c1 = d1   c2 = d2   c3 = d3   c4 = d4
c5 = d2 ⊕ d3 ⊕ d4
c6 = d1 ⊕ d3 ⊕ d4
c7 = d1 ⊕ d2 ⊕ d4
```

Receiver, syndrome `S = r·Hᵀ`:

```
S1 = r2 ⊕ r3 ⊕ r4 ⊕ r5
S2 = r1 ⊕ r3 ⊕ r4 ⊕ r6
S3 = r1 ⊕ r2 ⊕ r4 ⊕ r7
```

| S1 S2 S3 | 000 | 011 | 101 | 110 | 111 | 100 | 010 | 001 |
|---|---|---|---|---|---|---|---|---|
| Wrong bit | none | r1 | r2 | r3 | r4 | r5 | r6 | r7 |

Flip the wrong bit; the data is r1..r4.

- Rate 4/7, d_min = 3, corrects **1 error per codeword** (so up to 2 per byte, one in each half).
- **2 errors in one codeword are decoded wrongly**: the syndrome points at a third bit and the decoder "fixes"
  the wrong one. Checked on the PC: all 336 double-error cases give a wrong result. That's the textbook
  limit of d_min = 3, and the `/err 2` demo shows it.

Examples, as they appear on the fiber (start bit, high codeword, low codeword, gap):

| Sent | Byte | On the fiber |
|---|---|---|
| typed `A` | `0x41` = `0100 0001` | `1 0100101 0001111 000` |
| Morse `.-` | `0x85` = `1000 0101` | `1 1000011 0101010 000` |

## 5. Transmitter serial monitor (Uno, 57600 baud)

| You type | What happens |
|---|---|
| any text + Enter | sent down the fiber as ASCII |
| `/on`, `/off` | laser steady on / off (for alignment) |
| `/err 0`, `/err 1`, `/err 2` | flip 0, 1 or 2 random bits in **every 7-bit codeword** before sending |

While you key it prints the dots and dashes, then e.g. `.-   (A)   sent as Morse`.

## 6. Receiver serial monitor (CP2102, 57600 baud)

| You type | What happens |
|---|---|
| `/align` | live light reading on the LCD and monitor; Enter stops it and suggests a threshold |
| `/th <n>` | set the light threshold (saved, survives reset) |
| `/clear` | clear the LCD and the "Fix" counter |

It prints one line per byte: `Received Morse: .-  = A` or `Received: 'A'`, plus `(Hamming fixed 2 bits)` when it corrected errors.

LCD: top row `.-     A Fix:3` (the dots and dashes for Morse, the character, and how many bit errors have been
corrected so far). Bottom row: the received text.
