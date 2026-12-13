# TASK — Fiber interface, integration and measurements (Khalid)

Read `docs/03_HARDWARE_AND_FIBER.md` first (wiring §3, R_L §4, gluing §5).

## Today
1. **Receiver front-end:** 5 V → 3DU33 collector, emitter → A0 + R_L (100 kΩ) → GND. Use a header or
   terminal so R_L can be swapped without resoldering. Add the A1 alignment jumper.
2. **Laser end:** laser steady ON (`L,1`, or `S` straight to 5 V). Align into coupler #1 with the far end on
   white paper → glue the laser to the outside of the coupler → check the spot again.
3. Until the RX alignment mode exists: multimeter across R_L, laser ON/OFF. Note both values.
4. **Receiver end** (once alignment mode works): align the 3DU33 at peak reading → glue → black tape. Note
   the peak ADC value; half of it is `ADC_THRESHOLD` for the RX firmware.
5. **R_L sweep** (22k / 47k / 100k / 220k): ON level, OFF level, highest clean square-wave frequency
   (`firmware/tx_link_test`). Pick R_L. The table goes in the slides.
6. Build the wire link for the others: Uno D8 → 100 kΩ → A0, A0 → 10 kΩ → GND, common GND.

## Tomorrow
1. TX + RX over the real fiber at 100 bit/s, then lower `BIT_US` step by step (reflash both boards) until
   errors appear. Record bit rate vs corrected / uncorrectable bytes from the RX GUI. Demo one step below
   the first errors.
2. Mount the TX on a small board (Uno + laser coupler + button).
3. Slides and rehearsal (`docs/04_PLAN.md`).
