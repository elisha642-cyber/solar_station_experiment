// INA219 calibration firmware (Pico 2 W). The Pico only measures;
// calibrate_ina219.py on the laptop runs the procedure and writes the files.
// Commands from the laptop: 'I' = info (which sensors answer), 'M' = measure all boards.
#include <Wire.h>
#include <Adafruit_INA219.h>
#include <Adafruit_AHTX0.h>

const char* FW = "ina219_cal_fw v2.0";
Adafruit_INA219 b1(0x40), b2(0x41), b3(0x44), b4(0x45), b5(0x40);
Adafruit_INA219* ina[] = {&b1, &b2, &b3, &b4, &b5};
const char* where[]    = {"Wire 0x40", "Wire 0x41", "Wire 0x44", "Wire 0x45", "Wire1 0x40"};
bool found[5];
Adafruit_AHTX0 aht;
bool hasAht = false;
const int N = 200, DT_MS = 10;   // rounds per measurement, ms between rounds (~3 s total)

void setup() {
  Serial.begin(115200);
  while (!Serial) {}
  Wire.begin();                                    // GP4/GP5: boards 1-4
  Wire1.setSDA(2); Wire1.setSCL(3); Wire1.begin(); // GP2/GP3: board 5 + AHT20
  for (int i = 0; i < 5; i++) found[i] = ina[i]->begin(i < 4 ? &Wire : &Wire1);
  hasAht = aht.begin(&Wire1);
}

void info() {
  Serial.print("FW,");  Serial.println(FW);
  Serial.print("CFG,"); Serial.print(N); Serial.print(','); Serial.println(DT_MS);
  for (int i = 0; i < 5; i++) {
    Serial.print("BOARD,"); Serial.print(i + 1); Serial.print(',');
    Serial.print(where[i]); Serial.print(','); Serial.println(found[i] ? "OK" : "MISSING");
  }
  Serial.print("AHT,"); Serial.println(hasAht ? "OK" : "MISSING");
  Serial.println("END");
}

void measure() {
  double s[5] = {0}, s2[5] = {0}, vb[5] = {0};
  for (int k = 0; k < N; k++) {        // each round reads all 5 boards: same moment, fair comparison
    for (int i = 0; i < 5; i++) {
      float v = ina[i]->getShuntVoltage_mV();
      s[i] += v; s2[i] += v * v; vb[i] += ina[i]->getBusVoltage_V();
    }
    delay(DT_MS);
  }
  for (int i = 0; i < 5; i++) {        // Serial.print, not printf: %f prints nothing in this build
    double m = s[i] / N;
    Serial.print("D,");  Serial.print(i + 1);  Serial.print(',');
    Serial.print(m, 4);  Serial.print(',');
    Serial.print(sqrt(fabs(s2[i] / N - m * m)), 4); Serial.print(',');
    Serial.println(vb[i] / N, 3);
  }
  if (hasAht) {
    sensors_event_t h, t; aht.getEvent(&h, &t);
    Serial.print("T,"); Serial.print(t.temperature, 1); Serial.print(',');
    Serial.println(h.relative_humidity, 1);
  }
  Serial.println("END");
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'I') info();
  else if (c == 'M') measure();
}
