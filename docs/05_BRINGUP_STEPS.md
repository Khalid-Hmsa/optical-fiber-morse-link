# Bring-up steps (do them in this order)

Each step says what to wire, what to look at, and what "good" looks like. Don't skip ahead: every step checks
something the next one depends on.

---

## Step 0 — Open the code in VS Code

Both firmware folders are now PlatformIO projects. In VS Code: **File → Open Folder** and pick the folder
itself (the one that contains `platformio.ini`):

| Folder | Board it goes on |
|---|---|
| `firmware/rx_atmega328` | the custom receiver board (through the CP2102; PlatformIO treats it as an "Uno") |
| `firmware/tx_morse_uno` | the Arduino Uno with the laser and the button |

Bottom blue bar: **✓** = build, **→** = upload, **🔌** = serial monitor (already set to 57600).
If both boards are plugged in, PlatformIO may pick the wrong COM port. Unplug the one you're not uploading to.

---

## Step 1 — Breadboard: find the phototransistor's leads, then glue it into the coupler

### 1a. The circuit

```
   Uno 5V ──────────────┐
                        │
                     C  │   (lead 1)
                      ┌─┴─┐
          light ──►   │ PT│   3DU33 phototransistor (2 leads)
                      └─┬─┘
                     E  │   (lead 2)
                        │
                        ├──────────── multimeter RED   (DC volts, 20 V range)
                        │
                      ┌─┴─┐
                      │R_L│  start with 10 kΩ (pot or fixed)
                      └─┬─┘
                        │
   Uno GND ─────────────┴──────────── multimeter BLACK
```

- Power it from the Uno's 5V and GND pins (Uno plugged into USB, no code needed).
- The ribbon cable just extends the two leads to the breadboard. That's fine.
- **The voltage across R_L goes UP when light hits it.** Dark ≈ 0 V.
- **Pot as R_L:** use the **middle pin and one outer pin** only. The third pin stays unconnected.

### 1b. Which lead is C, which is E?

Don't trust lead length: just test it. A backwards phototransistor won't be damaged, because R_L limits the current.

1. Wire it one way. Shine the pen laser straight at the lens from a few cm.
2. If the meter jumps clearly (hundreds of mV or more), you have it right. Mark the lead that goes to 5V as **C**.
3. If it barely moves (a few mV), swap the two leads and try again.

(On metal-can transistors the lead nearest the little tab is usually the emitter. Use that as your first guess.)

### 1c. Choosing R_L for the alignment

- If the meter reads **over ~4 V** with the pen laser down the fiber, it's saturated: you can't see the peak.
  Lower R_L (10 kΩ → 4.7 kΩ → 1 kΩ) until it sits around 1–3 V.
- If it reads **under ~50 mV**, raise R_L (10 kΩ → 47 kΩ → 100 kΩ).
- Shade the setup from room light (cup your hand or put a box over it). Room light adds a false reading.

### 1d. Align and glue

1. Tape the pen laser to the **far** end of the fiber (tape plus a rubber band round the button keeps it on).
2. Plug the fiber into the coupler. Press the phototransistor's lens into the other side of the coupler.
3. Slide and tilt it slowly while you watch the meter. Find the **highest** reading and remember it.
4. Hold it there and put a small amount of glue around the rim of the can, on the outside, so it touches the plastic and the metal.
   **Pull the fiber out of the coupler before the glue goes on.** Leave it out until the glue has cured.
5. After it cures, plug the fiber back in and check the reading is still close to the peak.

---

## Step 2 — Upload the receiver code and check the board

1. Connect the CP2102 to the board with **5 single jumper wires** in place of the broken ribbon:

   | CP2102 | Board |
   |---|---|
   | 5V | 5V |
   | GND | GND |
   | TXD | RX (ATmega pin 2 / D0) |
   | RXD | TX (ATmega pin 3 / D1) |
   | DTR | the 100 nF capacitor that goes to RESET |

2. Open `firmware/rx_atmega328` → **Upload**.
3. Good: the LCD shows `MORSE MODE` and the serial monitor shows `I,READY` then `I,MORSE`.

If the upload says "not in sync": check that TX and RX are crossed, and that DTR is connected. Then try uncommenting
`upload_speed = 57600` in `platformio.ini`.

---

## Step 3 — Solder the coupler and phototransistor onto the board

```
   board 5V ───────────── C  (phototransistor)
                          E ─────────┬──────── A0 (ATmega pin 23)
                                     │
                                   ┌─┴─┐
                                   │R_L│
                                   └─┬─┘
   board GND ────────────────────────┘

```

The board reads A0 with a **1.1 V** full scale. Pick R_L so the laser-ON voltage is **0.2–1.0 V**
(more than 1.1 V still works, but bigger R_L = slower edges). Measured: 220 kΩ gives ~70 mV with the pen laser, which is enough.
Solder R_L **last** so you can still change it. Alternatively, solder two header pins and plug it in.

### Check it with alignment mode (no multimeter needed)

1. Open the receiver's serial monitor (57600) and type `/align`, then Enter.
2. LCD: `Light  65 PK  80` + a bar graph. Monitor: `Light: 65   peak: 80   (70 mV)`.
3. Shine the light down the fiber (**ON**), then block it (**OFF**, should be near 0).
4. Press Enter to stop. It prints the peak and a suggested threshold. Type it, e.g. `/th 30`.
   It's saved on the chip: no re-upload needed.

> Flashing a pen laser by hand in normal mode only gives junk on the LCD. Real characters need the
> exact timing from the transmitter. That's expected.

---

## Step 4 — Test the whole link with a wire instead of the laser

```
   ARDUINO UNO (TX)                       RECEIVER BOARD (RX)

        D8 ─────────[ 100 kΩ ]──────┬──────── A0
                                    │
                                [ 10 kΩ ]
                                    │
       GND ─────────────────────────┴──────── GND     ← the GND wire is REQUIRED
```

- About 0.45 V on A0 when D8 is HIGH (light level ~3300 = 8 readings of ~420). Any threshold from 6 to 1000 works for this test.
- **Cover the phototransistor with black tape** so room light doesn't add to the signal.
- Both boards plugged into the PC by USB. Open **both** serial monitors side by side.

1. Upload `firmware/tx_morse_uno` to the Uno. Its monitor says `TRANSMITTER ready.`
2. Type `HELLO` in the transmitter's monitor and press Enter.
   **Good:** the receiver's monitor shows `Received: 'H'` ... `'O'` and the LCD shows `HELLO`.
3. Key Morse on the button: short = dot, longer = dash, then stop for 1.5 s. Transmitter: `.-   (A)   sent as Morse`.
   Receiver: `Received Morse: .-  = A`, and the LCD shows `.-` and `A`. Hold the button ≥ 2 s for a word space.
4. Type `/err 1`, then `HELLO` again: the text still arrives correctly and each line says `(Hamming fixed 2 bits)`.
5. Type `/err 2`, then `HELLO`: the text arrives **wrong**. Two errors in one codeword is more than (7,4) can fix.
   Type `/err 0` to turn it off.

**If this works, all the code is proven.** The only thing left is light.

---

## Step 5 — Swap the wire for the laser and the fiber

1. Laser module: `S` → Uno **D8**, `−` → GND, middle pin → 5V if your module needs it.
2. Transmitter: `/on` (laser stays on). Receiver: `/align`. Nudge the laser and coupler for the highest peak, glue.
3. Transmitter: `/off`. Receiver: press Enter, then type the suggested `/th <n>`.
4. Repeat the Step 4 tests over the fiber. That's the demo.

---

## Quick troubleshooting

| You see | Likely cause |
|---|---|
| RX LCD shows nothing at all | contrast pot; or the board isn't powered |
| Wrong or `?` characters with `/err 0` | threshold wrong (redo `/align`), or the light is too weak |
| Characters appear with nothing sent | room light reaching the phototransistor; threshold too low |
| Nothing appears on RX at all | no common GND (wire test); threshold too high; laser not reaching the fiber |
| Upload "not in sync" | TX/RX not crossed, DTR missing, wrong COM port, or both boards on one port |
