#include <Wire.h>
#include <Adafruit_INA219.h>

Adafruit_INA219 ref(0x40), aIn(0x41), bat(0x44), c(0x45), b(0x40);
Adafruit_INA219* ina[] = {&ref, &aIn, &bat, &c, &b};
const char* name[]     = {"#1 ref 0x40", "#2 A-in 0x41", "#3 bat 0x44", "#4 C 0x45", "#5 B 0x40/W1"};

void scan(TwoWire& w, const char* label) {
  Serial.print(label);
  for (byte a = 1; a < 127; a++) {
    w.beginTransmission(a);
    if (w.endTransmission() == 0) { Serial.print(" 0x"); Serial.print(a, HEX); }
  }
  Serial.println();
}

void setup() {
  Serial.begin(115200);
  while (!Serial) {}
  Wire.begin();                                    // GP4/GP5
  Wire1.setSDA(2); Wire1.setSCL(3); Wire1.begin(); // GP2/GP3
  scan(Wire,  "Wire  (expect 40 41 44 45):");
  scan(Wire1, "Wire1 (expect 40):");

  for (int i = 0; i < 5; i++) {
    bool ok = ina[i]->begin(i < 4 ? &Wire : &Wire1);
    Serial.print(name[i]); Serial.println(ok ? "  OK" : "  NOT FOUND");
  }
}

void loop() {
  for (int i = 0; i < 5; i++) {
    Serial.print(name[i]); Serial.print("  Vbus=");
    Serial.print(ina[i]->getBusVoltage_V(), 3); Serial.print(" V  Vshunt=");
    Serial.print(ina[i]->getShuntVoltage_mV(), 2); Serial.println(" mV");
  }
  Serial.println();
  delay(2000);
}