/*
  Optical Fiber RECEIVER - custom ATmega328P board (16 MHz, Uno bootloader)

  Pipeline:  light -> phototransistor -> A0 -> threshold -> bits
             -> 2 x Hamming (7,4) decode (Lecture 8 solved example) -> 1 byte
             -> top bit 1: Morse (dots/dashes, decoded to a letter here)   top bit 0: ASCII character
             -> LCD + serial

  On the fiber, one character = START bit (light) + 7 bits (high half) + 7 bits (low half) + 3 dark bits
  Laser ON = 1, OFF = 0. One bit = BIT_US microseconds.

  Front-end : 5V -> phototransistor C, E -> A0 + R_L -> GND. ADC on the internal 1.1 V reference.
              Light level = sum of 8 ADC readings, so weak light (1-2 counts) still clears the threshold.
  LCD       : RS=D2, E=D3, D4..D7 = D4..D7
  Serial    : 57600 baud. Type these in the serial monitor:
                /align       live light reading (press Enter to stop)
                /th <n>      set the light threshold (saved, survives reset)
                /clear       clear the LCD and the counter
*/

#include <Arduino.h>
#include <LiquidCrystal.h>
#include <EEPROM.h>

// ===================== Configuration =====================

#define BIT_US       10000UL   // bit time in microseconds - MUST match the transmitter
#define OVERSAMPLE   8         // ADC readings added together for one light level
#define DEFAULT_TH   6         // light threshold, in light-level units (sum of 8 readings)
#define TH_ADDR      2         // EEPROM address of the threshold (2: ignores values saved in the old units)
#define SIGNAL_PIN   A0
#define SERIAL_BAUD  57600

LiquidCrystal lcd(2, 3, 4, 5, 6, 7);

uint16_t threshold = DEFAULT_TH;
unsigned int fixedCount = 0;     // how many bit errors Hamming has corrected
uint8_t cursorPos = 0;

char cmdBuf[40];
uint8_t cmdLen = 0;

// ===================== Morse (source decoding) =====================
// Morse byte = 1 | marker 1 | dots/dashes (dot 0, dash 1).  '.-' -> 0x85, word space -> 0x81

const char* const morseTable[] = {
  ".-", "-...", "-.-.", "-..", ".", "..-.", "--.",
  "....", "..", ".---", "-.-", ".-..", "--", "-.",
  "---", ".--.", "--.-", ".-.", "...", "-", "..-",
  "...-", ".--", "-..-", "-.--", "--..",
  "-----", ".----", "..---", "...--", "....-",
  ".....", "-....", "--...", "---..", "----."
};
const char characters[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";

// Fills out[] with the dots and dashes, returns the letter (' ' = word space, '?' = unknown)
char decodeMorse(uint8_t b, char out[8]) {
  uint8_t v = b & 0x7F;
  out[0] = '\0';
  if (v == 0) return '?';                       // no marker: corrupted
  if (v == 1) return ' ';                       // marker only = word space
  uint8_t len = 0;
  while ((v >> (len + 1)) != 0) len++;          // bits below the marker
  for (uint8_t i = 0; i < len; i++) out[i] = ((v >> (len - 1 - i)) & 1) ? '-' : '.';
  out[len] = '\0';
  for (uint8_t i = 0; i < 36; i++) {
    if (strcmp(out, morseTable[i]) == 0) return characters[i];
  }
  return '?';
}

// ===================== Hamming (7,4) - Lecture 8 solved example =====================
// Codeword c1..c7:  c1..c4 = d1..d4
//                   c5 = d2 ^ d3 ^ d4
//                   c6 = d1 ^ d3 ^ d4
//                   c7 = d1 ^ d2 ^ d4
// Syndrome:         S1 = r2 ^ r3 ^ r4 ^ r5
//                   S2 = r1 ^ r3 ^ r4 ^ r6
//                   S3 = r1 ^ r2 ^ r4 ^ r7
// Syndrome table (S1 S2 S3 -> which bit is wrong):
//   011 -> e1, 101 -> e2, 110 -> e3, 111 -> e4, 100 -> e5, 010 -> e6, 001 -> e7, 000 -> no error

// r[0..6] = r1..r7. Corrects r in place. Returns the 4 data bits (d1 = MSB) and sets *fixed.
uint8_t hammingDecode(uint8_t r[7], bool *fixed) {
  uint8_t s1 = r[1] ^ r[2] ^ r[3] ^ r[4];
  uint8_t s2 = r[0] ^ r[2] ^ r[3] ^ r[5];
  uint8_t s3 = r[0] ^ r[1] ^ r[3] ^ r[6];
  uint8_t syndrome = (s1 << 2) | (s2 << 1) | s3;

  // syndrome value (S1S2S3 as a number) -> wrong bit position 1..7 (0 = none)
  const uint8_t errorPos[8] = { 0, 7, 6, 1, 5, 2, 3, 4 };
  uint8_t pos = errorPos[syndrome];
  *fixed = (pos != 0);
  if (pos) r[pos - 1] ^= 1;

  return (r[0] << 3) | (r[1] << 2) | (r[2] << 1) | r[3];
}

// ===================== Physical layer =====================

// Light level = sum of OVERSAMPLE readings (~0.2 ms). A weak signal that reads 1 or 2 counts
// gives a level of 8..16, while darkness stays at 0, so a small threshold still separates them.
static uint16_t lightLevel() {
  uint16_t sum = 0;
  for (uint8_t i = 0; i < OVERSAMPLE; i++) sum += analogRead(SIGNAL_PIN);
  return sum;
}

static inline uint8_t lightOn() {
  return lightLevel() > threshold;
}

static void waitUntil(unsigned long t) {
  while ((long)(micros() - t) < 0) { }
}

// Read 3 times around the middle of the bit, majority wins
static uint8_t sampleBit(unsigned long mid) {
  const unsigned long d = BIT_US / 8;
  waitUntil(mid - d); uint8_t a = lightOn();
  waitUntil(mid);     uint8_t b = lightOn();
  waitUntil(mid + d); uint8_t c = lightOn();
  return (a + b + c) >= 2;
}

void pollSerial();

// Wait for the start bit, then read the 14 bits. Returns false if it was just a glitch.
bool receiveBits(uint8_t bits[14]) {
  while (lightOn())  { pollSerial(); }   // wait until it's dark
  while (!lightOn()) { pollSerial(); }   // wait for light = start bit
  unsigned long t0 = micros();

  if (!sampleBit(t0 + BIT_US / 2)) return false;

  for (uint8_t k = 1; k <= 14; k++) {
    bits[k - 1] = sampleBit(t0 + BIT_US / 2 + k * BIT_US);
  }
  return true;
}

// ===================== LCD =====================
// Row 0: ".-     A Fix:3" (dots/dashes only for Morse)     Row 1: the received text

void lcdLine(uint8_t row, const char *text) {
  lcd.setCursor(0, row);
  uint8_t i = 0;
  for (; i < 16 && text[i]; i++) lcd.print(text[i]);
  for (; i < 16; i++) lcd.print(' ');
}

void showStatus(const char *morse, char last) {
  char line[17];
  snprintf(line, sizeof line, "%-6s %c Fix:%u", morse, last, fixedCount);
  lcdLine(0, line);
}

void typeChar(char c) {
  if (cursorPos >= 16) { lcdLine(1, ""); cursorPos = 0; }
  lcd.setCursor(cursorPos++, 1);
  lcd.print(c);
}

void clearScreen() {
  fixedCount = 0;
  cursorPos = 0;
  lcd.clear();
  lcdLine(0, "Waiting...");
}

// ===================== Alignment =====================
// Live light reading on the LCD and the serial monitor until Enter is pressed.

void alignmentMode() {
  Serial.println(F("ALIGN: live light reading. Press Enter to stop."));
  lcd.clear();
  unsigned int peak = 0;
  unsigned long lastPrint = 0;
  while (Serial.available()) Serial.read();

  while (!Serial.available()) {
    unsigned long sum = 0;
    for (uint8_t i = 0; i < 4; i++) sum += lightLevel();
    unsigned int v = sum / 4;                    // same units as the threshold
    if (v > peak) peak = v;

    char line[17];
    snprintf(line, sizeof line, "Light%4u PK%4u", v, peak);
    lcdLine(0, line);
    unsigned int full = peak < 32 ? 32 : peak;
    uint8_t n = (uint8_t)((unsigned long)v * 16 / full);
    lcd.setCursor(0, 1);
    for (uint8_t i = 0; i < 16; i++) lcd.write(i < n ? (uint8_t)0xFF : (uint8_t)' ');

    if (millis() - lastPrint >= 250) {
      lastPrint = millis();
      Serial.print(F("Light: "));
      Serial.print(v);
      Serial.print(F("   peak: "));
      Serial.print(peak);
      Serial.print(F("   ("));
      Serial.print((unsigned long)v * 1100UL / (1023UL * OVERSAMPLE));
      Serial.println(F(" mV)"));
    }
    delay(20);
  }
  while (Serial.available()) Serial.read();

  Serial.print(F("ALIGN stopped. Peak was "));
  Serial.print(peak);
  if (peak < 2) {
    Serial.println(F(". No light seen - threshold unchanged."));
  } else {
    Serial.print(F(". Suggested threshold (half the peak): /th "));
    Serial.println(peak / 2);
  }
  clearScreen();
}

// ===================== Serial commands =====================

void printHelp() {
  Serial.println(F("Commands: /align  /th <n>  /clear"));
  Serial.print(F("Threshold is "));
  Serial.println(threshold);
}

void handleCommand(char *cmd) {
  if (strcmp(cmd, "/align") == 0) {
    alignmentMode();
  } else if (strncmp(cmd, "/th ", 4) == 0) {
    int v = atoi(cmd + 4);
    if (v < 1 || v > 1000) { Serial.println(F("Threshold must be 1..1000")); return; }
    threshold = v;
    EEPROM.put(TH_ADDR, threshold);
    Serial.print(F("Threshold set to "));
    Serial.println(threshold);
  } else if (strcmp(cmd, "/clear") == 0) {
    clearScreen();
    Serial.println(F("Cleared"));
  } else {
    printHelp();
  }
}

void pollSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      cmdBuf[cmdLen] = '\0';
      if (cmdLen > 0) handleCommand(cmdBuf);
      cmdLen = 0;
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = ch;
    }
  }
}

// ===================== Setup / loop =====================

void setup() {
  Serial.begin(SERIAL_BAUD);

  analogReference(INTERNAL);                 // 1.1 V full scale
  ADCSRA = (ADCSRA & ~0x07) | 0x05;          // faster ADC: ~26 us per reading
  analogRead(SIGNAL_PIN);
  delay(5);
  analogRead(SIGNAL_PIN);

  EEPROM.get(TH_ADDR, threshold);
  if (threshold < 1 || threshold > 1000) threshold = DEFAULT_TH;   // never set before

  lcd.begin(16, 2);
  clearScreen();

  Serial.println(F("RECEIVER ready."));
  printHelp();
}

void loop() {
  uint8_t bits[14];
  if (!receiveBits(bits)) return;

  bool fixHigh, fixLow;
  uint8_t high = hammingDecode(bits, &fixHigh);
  uint8_t low  = hammingDecode(bits + 7, &fixLow);
  char c = (high << 4) | low;
  uint8_t fixes = fixHigh + fixLow;
  fixedCount += fixes;

  char morse[8] = "";
  if ((uint8_t)c & 0x80) {
    // ---- Morse ----
    char letter = decodeMorse(c, morse);
    showStatus(morse, letter);
    typeChar(letter);
    Serial.print(F("Received Morse: "));
    if (letter == ' ') Serial.print(F("(word space)"));
    else { Serial.print(morse); Serial.print(F("  = ")); Serial.print(letter); }
  } else {
    // ---- ASCII ----
    bool printable = (c >= 32 && c <= 126);
    showStatus("", printable ? c : '?');
    typeChar(printable ? c : '?');
    Serial.print(F("Received: "));
    if (printable) { Serial.print('\''); Serial.print(c); Serial.print('\''); }
    else           { Serial.print(F("byte 0x")); Serial.print((uint8_t)c, HEX); }
  }
  if (fixes) {
    Serial.print(F("   (Hamming fixed "));
    Serial.print(fixes);
    Serial.print(fixes == 1 ? F(" bit)") : F(" bits)"));
  }
  Serial.println();
}
