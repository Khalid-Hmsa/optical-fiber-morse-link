/*
  Optical Fiber TRANSMITTER - Arduino Uno

  Pipeline:  button -> Morse byte (the dots and dashes themselves)  ┐
             typed text -> ASCII byte                              ├-> split into 2 halves of 4 bits
             -> 2 x Hamming (7,4) encode (Lecture 8 solved example) -> laser on/off
  Morse byte = 1 | marker 1 | dots/dashes (dot 0, dash 1). ASCII byte = 0xxxxxxx. Top bit tells them apart.

  On the fiber, one character = START bit (light) + 7 bits (high half) + 7 bits (low half) + 3 dark bits
  Laser ON = 1, OFF = 0. One bit = BIT_US microseconds.

  Laser  : KY-008 S -> D8, - -> GND
  Button : D2 -> GND
           short press (< 400 ms) = dot, longer (< 2 s) = dash, hold >= 2 s = space
           stop pressing for 1.5 s = letter finished -> sent
  Serial : 57600 baud. In the serial monitor:
           type any text + Enter   -> sent down the fiber as ASCII
           /on  /off               -> laser steady on / off (for alignment)
           /err 0  /err 1  /err 2  -> flip that many bits in each 7-bit codeword before sending
*/

#include <Arduino.h>

// ===================== Configuration =====================

#define BIT_US       10000UL   // bit time in microseconds - MUST match the receiver
#define LASER_PIN    8
#define BUTTON_PIN   2
#define SERIAL_BAUD  57600

#define DOT_DASH_THRESHOLD 400
#define CHARACTER_GAP      1500
#define WORD_SPACE_PRESS   2000
#define DEBOUNCE_TIME      30

// ===================== State =====================

char morseInput[8];
uint8_t morseLen = 0;
uint8_t injectErrors = 0;

int rawButtonState = HIGH;
int stableButtonState = HIGH;
unsigned long pressStartTime = 0;
unsigned long lastReleaseTime = 0;
unsigned long lastDebounceTime = 0;

char cmdBuf[64];
uint8_t cmdLen = 0;

// ===================== Morse table =====================

const char* const morseTable[] = {
  ".-", "-...", "-.-.", "-..", ".", "..-.", "--.",
  "....", "..", ".---", "-.-", ".-..", "--", "-.",
  "---", ".--.", "--.-", ".-.", "...", "-", "..-",
  "...-", ".--", "-..-", "-.--", "--..",
  "-----", ".----", "..---", "...--", "....-",
  ".....", "-....", "--...", "---..", "----."
};
const char characters[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";

char morseToChar(const char *code) {
  for (uint8_t i = 0; i < 36; i++) {
    if (strcmp(code, morseTable[i]) == 0) return characters[i];
  }
  return 0;
}

// ===================== Hamming (7,4) - Lecture 8 solved example =====================
// c1..c4 = d1..d4,  c5 = d2^d3^d4,  c6 = d1^d3^d4,  c7 = d1^d2^d4

void hammingEncode(uint8_t nibble, uint8_t c[7]) {
  uint8_t d1 = (nibble >> 3) & 1, d2 = (nibble >> 2) & 1, d3 = (nibble >> 1) & 1, d4 = nibble & 1;
  c[0] = d1; c[1] = d2; c[2] = d3; c[3] = d4;
  c[4] = d2 ^ d3 ^ d4;
  c[5] = d1 ^ d3 ^ d4;
  c[6] = d1 ^ d2 ^ d4;
}

// Flip n different random bits of a 7-bit codeword (error injection demo)
void injectInto(uint8_t c[7], uint8_t n) {
  bool used[7] = { false };
  while (n > 0) {
    uint8_t k = random(7);
    if (used[k]) continue;
    used[k] = true;
    c[k] ^= 1;
    n--;
  }
}

// ===================== Physical layer =====================

static void waitUntil(unsigned long t) {
  while ((long)(micros() - t) < 0) { }
}

// One character on the fiber: START + 14 bits + 3 dark bits, absolute timing (no drift)
void sendChar(uint8_t ch) {
  uint8_t bits[14];
  hammingEncode(ch >> 4, bits);         // high half first
  hammingEncode(ch & 0x0F, bits + 7);   // then low half
  injectInto(bits, injectErrors);
  injectInto(bits + 7, injectErrors);

  unsigned long t0 = micros();
  digitalWrite(LASER_PIN, HIGH);                 // start bit
  for (uint8_t k = 1; k <= 14; k++) {
    waitUntil(t0 + k * BIT_US);
    digitalWrite(LASER_PIN, bits[k - 1] ? HIGH : LOW);
  }
  waitUntil(t0 + 15 * BIT_US);
  digitalWrite(LASER_PIN, LOW);                  // gap
  waitUntil(t0 + 18 * BIT_US);
}

// ===================== Morse button =====================

// Morse byte: 1 | marker 1 | dots/dashes (dot = 0, dash = 1), right-aligned.
//   '.-' (A) -> 1 0000 1 01 = 0x85     word space -> 1 000000 1 = 0x81
// The top bit says "this is Morse"; typed text is ASCII, whose top bit is always 0.
uint8_t packMorse(const char *code, uint8_t len) {
  uint8_t v = 1;                                   // marker
  for (uint8_t i = 0; i < len; i++) v = (v << 1) | (code[i] == '-');
  return 0x80 | v;
}

void finishLetter() {
  if (morseLen == 0) return;
  morseInput[morseLen] = '\0';
  if (morseLen > 6) {
    Serial.println(F("   too long (max 6), nothing sent"));
  } else {
    char c = morseToChar(morseInput);
    Serial.print(F("   ("));
    Serial.print(c ? c : '?');
    Serial.println(F(")   sent as Morse"));
    sendChar(packMorse(morseInput, morseLen));
  }
  morseLen = 0;
}

void pollButton() {
  int reading = digitalRead(BUTTON_PIN);
  if (reading != rawButtonState) {
    lastDebounceTime = millis();
    rawButtonState = reading;
  }

  if (millis() - lastDebounceTime >= DEBOUNCE_TIME && rawButtonState != stableButtonState) {
    stableButtonState = rawButtonState;

    if (stableButtonState == LOW) {              // pressed
      pressStartTime = millis();
    } else {                                     // released
      unsigned long d = millis() - pressStartTime;
      if (d < WORD_SPACE_PRESS) {
        char s = (d < DOT_DASH_THRESHOLD) ? '.' : '-';
        if (morseLen < 7) morseInput[morseLen++] = s;
        Serial.print(s);                         // dots and dashes appear as you key
      } else {
        finishLetter();
        Serial.println(F("(word space)   sent as Morse"));
        sendChar(0x81);
      }
      lastReleaseTime = millis();
    }
  }

  if (morseLen > 0 && stableButtonState == HIGH && millis() - lastReleaseTime >= CHARACTER_GAP) {
    finishLetter();
  }
}

// ===================== Serial =====================

void handleLine(char *line) {
  if (strcmp(line, "/on") == 0) {
    digitalWrite(LASER_PIN, HIGH);
    Serial.println(F("Laser ON (type /off to stop)"));
  } else if (strcmp(line, "/off") == 0) {
    digitalWrite(LASER_PIN, LOW);
    Serial.println(F("Laser OFF"));
  } else if (strncmp(line, "/err ", 5) == 0 && line[5] >= '0' && line[5] <= '2' && line[6] == '\0') {
    injectErrors = line[5] - '0';
    Serial.print(F("Error injection: "));
    Serial.print(injectErrors);
    Serial.println(F(" bit(s) flipped in every 7-bit codeword"));
  } else if (strcmp(line, "/nl") == 0) {
    sendChar('\n');                                     // line break (used by the PC app for files)
    Serial.println(F("Sent: new line"));
  } else if (line[0] == '/') {
    Serial.println(F("Commands: /on  /off  /err 0|1|2  /nl   - anything else is sent as text"));
  } else {
    Serial.print(F("Sending: "));
    Serial.println(line);
    Serial.flush();
    for (uint8_t i = 0; line[i]; i++) {
      if ((uint8_t)line[i] < 0x80) sendChar(line[i]);   // ASCII only (top bit 0)
    }
    Serial.println(F("Done"));
  }
}

void pollSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      cmdBuf[cmdLen] = '\0';
      if (cmdLen > 0) handleLine(cmdBuf);
      cmdLen = 0;
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = ch;
    }
  }
}

// ===================== Setup / loop =====================

void setup() {
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LASER_PIN, OUTPUT);
  digitalWrite(LASER_PIN, LOW);
  Serial.begin(SERIAL_BAUD);
  randomSeed(analogRead(A5));

  Serial.println(F("TRANSMITTER ready. Key Morse on the button, or type text and press Enter."));
  Serial.println(F("Commands: /on  /off  /err 0|1|2"));
}

void loop() {
  pollSerial();
  pollButton();
}
