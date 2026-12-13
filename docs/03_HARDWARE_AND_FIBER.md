# 03 — Hardware and the Fiber Interface

## 1. Parts

| Part | Where | Notes |
|---|---|---|
| Arduino Uno | TX | USB to the PC |
| KY-008 650 nm red laser module (5 mW) | TX | Barrel wrapped in tape, fitted into an SC coupler |
| Push button | TX | Morse key, between D2 and GND |
| OM3 aqua multimode patch cord, SC/UPC, 50/125 µm, 1 m | Link | One half of a duplex cord |
| 2 × SC–SC simplex couplers | Link | One at each end |
| 3DU33 NPN phototransistor (2-lead) | RX | Fitted into the second coupler |
| Load resistor R_L (start with 100 kΩ; have 22k / 47k / 220k ready) | RX | Sets sensitivity vs speed |
| Custom ATmega328P board (LCD 16x2, CP2102, 16 MHz) | RX | See `reference/MicroprocessorProjectDocumentationLI.pdf` |

## 2. Transmitter wiring

| Signal | Uno pin |
|---|---|
| KY-008 `S` (laser) | D8 |
| KY-008 `−` | GND |
| Push button | D2 → button → GND (internal pull-up) |

The KY-008 is powered through its `S` pin, so the Uno's 5 V output drives it directly. No extra parts.

## 3. Receiver wiring

The phototransistor works as an emitter follower: more light → more current → higher voltage across R_L.

```
VCC (5V) ── 3DU33 collector
            3DU33 emitter ──┬── A0 (PC0, chip pin 23)
                            └── R_L ── GND   (220 kΩ on our board)
```

- Read A0 with the **ADC on the internal 1.1 V reference**. 0.3 V then reads about 280 of 1023: plenty of
  margin. **No comparator needed.**
- The digital pin D8 won't work: 0.3 V is far below a logic HIGH (~3 V), it always reads 0.
- The analog comparator won't work either: its inputs AIN0/AIN1 are PD6/PD7, which drive the LCD.
- Free pins: PB0 (D8), PB4/PB5 (D12/D13), PC1–PC5 (A1–A5). PB1–PB3 drive the RGB LED (ignore it).
- Cover the receiver end with black tape: room light adds an offset.

## 4. Sensitivity vs speed — choosing R_L

Output voltage `V = I_photo × R_L`. A bigger R_L gives a bigger voltage **but** slower edges: the
phototransistor's capacitance charges through R_L, so rise time grows roughly ∝ R_L. Very weak light also
makes a phototransistor slow on its own.

With the 1.1 V reference you don't need a big voltage: ~50 mV of swing (≈ 45 ADC counts) is enough. So you can
go to a **smaller** R_L for speed, as long as the swing stays above ~50 mV. The real fix for both problems is
**more light on the phototransistor** = better alignment.

**Measurement for the presentation:**
1. Laser steady ON (`/on` on the transmitter). For R_L = 22k, 47k, 100k, 220k, note the reading ON and OFF (`/align` on the receiver).
2. Flash `firmware/tx_link_test` (square wave on D8, `tone()`), change the frequency: 50, 100, 250, 500,
   1000 Hz. With a scope on A0, note the highest frequency where the signal still reaches its full ON and OFF
   levels.
3. Pick R_L. Max bit rate ≈ 2 × that frequency (one period = 2 bits); use about half of it to be safe.

Realistic expectation: **a few hundred bit/s up to ~1 kbit/s.**

## 5. Fixing the laser and phototransistor to the couplers

Plan: tape around the laser barrel / phototransistor so it sits snugly in the coupler, align it while
watching the signal, then super-glue **the part to the outside of the coupler**. The fiber itself is never
glued — it stays removable.

Tips:
- Use as little glue as possible, and keep it away from the coupler's bore and the optical faces.
- Cyanoacrylate cures from **moisture, not light**, and its vapour can leave a white haze ("blooming") on
  nearby surfaces even when glued from the outside. Ventilate, and don't leave the fiber plugged in while it
  cures. If the fiber's end face gets hazy, wipe it with isopropyl alcohol on a lint-free tissue.
- Eye safety: 5 mW red is Class 3R. **Don't look into the fiber end** — point it at white paper.

### 5.1 Laser end
1. Laser steady ON (`/on` in the transmitter's serial monitor).
2. Fiber in the coupler, far end pointed at white paper.
3. Push the taped laser in; adjust angle and depth for the brightest spot. Better: use the RX alignment mode
   (§5.3) on the far end as a power meter.
4. Glue while holding still.

### 5.2 Receiver end
1. Laser steady ON, fiber plugged into the receiver coupler.
2. RX board in alignment mode. Push the phototransistor (lens first) into the coupler; move it to the
   maximum reading.
3. Glue, then black tape around the back.
4. Check: laser OFF → reading near 0; laser ON → the maximum. Note the ON value: it's your link budget
   number, and half of it is the RX threshold (`/th <n>`).

### 5.3 Alignment mode = your power meter
Type `/align` in the receiver's serial monitor: the LCD and the monitor show the live reading, the peak and a
bar graph. Move the part, watch the LCD, glue at the peak. Press Enter to stop; it suggests a threshold.
