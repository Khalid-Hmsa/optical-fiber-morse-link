# 01 — System Overview and Theory

## 1. What the project is

A one-way optical fiber link built from cheap parts that shows the whole digital communication chain:

**source → source coding → channel coding → modulation → fiber → detection → channel decoding → source decoding → sink**

- **Morse:** someone taps Morse on a push button. The **Morse code itself** (the dots and dashes, one byte per
  character) is Hamming-encoded and sent as red light pulses (on-off keying) through an OM3 multimode fiber.
  The receiver detects the pulses with a phototransistor, corrects bit errors, decodes the Morse into a letter
  and shows it on its LCD.
- **Text (and small text files later):** typed in the transmitter's serial monitor and sent as plain ASCII
  through the same link.
- **No modes:** the top bit of every byte says which kind it is (1 = Morse, 0 = ASCII).

## 2. Block diagram

```
 TRANSMITTER (Arduino Uno)                  CHANNEL                 RECEIVER (ATmega328P board)
 ┌──────────────────────────┐                                  ┌───────────────────────────────┐
 │ button → dots/dashes     │                                  │ 3DU33 + R_L → ADC (A0)        │
 │   → Morse byte (1xxxxxxx)│  KY-008 650 nm laser             │ threshold → start bit → bits  │
 │ serial text → ASCII byte │══▶ SC ══ OM3 fiber 1 m ══ SC ══▶ │ 2 × Hamming(7,4) syndrome fix │
 │   (0xxxxxxx)             │                                  │ top bit 1 → Morse → letter    │
 │ 2 × Hamming(7,4) → OOK   │                                  │ top bit 0 → ASCII             │
 └──────────────────────────┘                                  │ → LCD + serial monitor        │
                                                               └───────────────────────────────┘
```

## 3. Layers

| Layer | Transmitter | Receiver |
|---|---|---|
| Source | Morse key / typed text | LCD / serial monitor |
| Source coding | Morse: dots and dashes in one byte (`1`, marker, pattern). Text: 7-bit ASCII (`0` + code) | Morse byte → dots/dashes → letter. ASCII byte → character |
| Channel coding | Byte → two 4-bit halves → two Hamming (7,4) codewords (Lecture 8 solved example) | Syndrome decoding of each codeword: corrects 1 error per codeword |
| Framing | 1 start bit + 14 code bits + 3 dark bits (like a UART) | Rising edge of the start bit marks the byte |
| Modulation | OOK, laser on = 1 | ADC threshold, mid-bit majority sampling |
| Physical | 650 nm laser → SC coupler → OM3 50/125 µm | SC coupler → 3DU33 phototransistor → R_L |

Exact formats: `02_PROTOCOL_SPEC.md`.

## 4. Theory talking points (for the presentation)

### 4.1 Morse as the source code
- Morse is a **variable-length code**: common letters get short codewords (E = `.`, T = `-`), rare ones long
  (Q = `--.-`). Same idea as Huffman coding: minimise the *average* length using letter statistics.
- It isn't prefix-free on its own (`.` is a prefix of `.-`); it's only decodable because of the gap between
  characters, which acts as a third symbol. Our transmitter uses a 1.5 s pause as that gap.
- On the fiber we send the dot/dash pattern itself, not the letter: a marker bit shows where the pattern starts,
  so no length field is needed. The receiver does the Morse decoding, so source decoding happens at the far end.
- Honest note: packed into fixed 8-bit bytes, Morse loses its variable-length advantage (every character costs
  8 bits, like ASCII). Its gain shows up in *keying time*, which is what Morse was designed for. Compare: English
  letters carry about 4.1 bits of entropy; a fixed code for 36 symbols needs ⌈log₂ 36⌉ = 6 bits; ASCII uses 7–8.
- Typed text can't use Morse: Morse has only 36 symbols (no lowercase or punctuation). So text goes as ASCII,
  and the top bit of each byte tells the receiver which one it is.

### 4.2 Hamming (7,4), the Lecture 8 solved example
- Systematic code, G = [I₄ | P]: c1–c4 = data, c5 = d2⊕d3⊕d4, c6 = d1⊕d3⊕d4, c7 = d1⊕d2⊕d4.
- n = 7, k = 4, **code rate R = 4/7 ≈ 0.57**. A **perfect code**: n = 2^(n−k) − 1, and the 7 single-error patterns
  plus "no error" use all 2³ = 8 syndromes.
- d_min = 3 → corrects **1 error per codeword**. Each byte is two codewords, so up to 2 errors per byte are
  fixed if they land in different halves.
- Decoder: syndrome S = r·Hᵀ, then the lecture's syndrome table says which bit to flip. The firmware does
  exactly that (a lookup table of 8 entries).
- With raw bit error probability p (independent errors):
  - uncoded byte error ≈ 8p
  - coded byte failure ≈ 2 · C(7,2) · p² = 42p²
  - at p = 10⁻³: 8·10⁻³ vs 4.2·10⁻⁵, **about 190× fewer byte errors**, for 75% more bits.
- The limit, shown live with `/err 2`: two errors in one codeword are **miscorrected** (the syndrome points at
  a third bit). An extended Hamming code (8,4) with one extra overall parity bit would *detect* those.
- Why not a convolutional code? Its encoder is simple, but decoding it properly needs the Viterbi algorithm
  (a trellis search): much more code and RAM, and harder to explain in 5 minutes. A block code matches our
  one-byte-at-a-time framing.
- Hamming fixes isolated errors, not **bursts** (a bump on the fiber wipes several bits in a row). The fix is
  interleaving, worth mentioning as a possible extension.

### 4.3 Why forward error correction and not retransmission
One fiber, one direction: the receiver can never say "send that again" (no ARQ). Forward error correction is
the only protection — the same situation as broadcast and deep-space links.

### 4.4 Measuring the channel
- The receiver counts corrected bits ("Fix" on the LCD). Estimated BER ≈ fixed bits / (bytes × 14). It's an
  underestimate, because codewords with 2+ errors are miscorrected and counted as one.
- Binary symmetric channel capacity: **C = 1 − H₂(p)**, with H₂(p) = −p log₂p − (1−p) log₂(1−p). Show the
  measured p and C next to our code rate 0.57.
- Each byte costs 18 bit times (start + 14 + 3 gap) → **8/18 = 44% efficiency**. At 100 bit/s ≈ 5.5 bytes/s.

### 4.5 Why so simple a frame
A UART-style start bit is enough because both boards run at 16 MHz (within ~0.5 %) and each frame lasts only 15 bits:
the clocks drift by less than 0.1 bit within one frame. Preambles and sync words are for long packets.

### 4.6 Optical physics
- 650 nm laser into a 50 µm core with NA ≈ 0.2: almost all loss is **coupling loss**. 1 m of OM3 loses
  practically nothing.
- Multimode fiber → modal dispersion, irrelevant at our bit rates (it matters at Mbit/s–Gbit/s over km).
- The speed limit is the **receiver**: phototransistor capacitance × R_L, and the tiny photocurrent. Real links
  use PIN photodiodes with transimpedance amplifiers for this reason.
- The R_L sensitivity ↔ bandwidth trade-off is a measurable demo (`03_HARDWARE_AND_FIBER.md` §4).

## 5. Known limitations (say them before the examiner does)
- Bit rate is 100 bit/s, limited by the phototransistor with a 220 kΩ load (a weak signal needs a big R_L, which is slow), not by the fiber.
- A red laser on OM3 fiber is a mismatch (OM3 is made for 850 nm); fine over 1 m.
- No return channel → no acknowledgement; a corrupted byte in a file can only be fixed by sending it again.
- Two errors in one 7-bit codeword are miscorrected, not detected (d_min = 3).
- ASCII uses only 7 bits (the top bit is the Morse flag), so binary files can't be sent as they are.
- DIY coupling is mechanically fragile; alignment drift shows up as bit errors — which is useful for showing
  the error correction at work.
