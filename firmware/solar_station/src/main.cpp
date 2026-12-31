// Solar station firmware v0.2: reads all sensors once a second, prints raw CSV over USB.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_INA219.h>
#include <Adafruit_AHTX0.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const char* FW = "solar_station v0.2";
const int RELAY_PIN = 15, ONEWIRE_PIN = 22;
const float BAT_ON = 4.00, BAT_OFF = 3.70;        // band control: load on above, off below (V)
const unsigned long MIN_SWITCH_MS = 60000;        // relay changes at most once a minute

Adafruit_INA219 ref(0x40), aIn(0x41), bat(0x44), load(0x45), pB(0x40);
Adafruit_INA219* ina[] = {&ref, &aIn, &bat, &load, &pB};
const char* ch[]   = {"ref", "a", "bat", "load", "b"};
const uint8_t addr[] = {0x40, 0x41, 0x44, 0x45, 0x40};
bool ok[5];
Adafruit_AHTX0 aht;
bool ahtOk;
OneWire ow(ONEWIRE_PIN);
DallasTemperature ds(&ow);
bool relayOn = false;
unsigned long seq = 0, nextMs = 0, lastSwitch = 0;

void out(float x, int digits) { Serial.print(','); Serial.print(x, digits); }

// INA219 config 0x3FFF: 32 V range, +-320 mV, bus and shunt 12-bit with 128x averaging, continuous
void setAveraging(TwoWire& w, uint8_t a) {
  w.beginTransmission(a); w.write(0x3F); w.write(0xFF); w.endTransmission();
}

void setup() {
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);                    // load off until the battery has been read
  Serial.begin(115200);
  while (!Serial) {}
  Wire.begin();                                    // GP4/GP5: #1-#4
  Wire1.setSDA(2); Wire1.setSCL(3); Wire1.begin(); // GP2/GP3: #5 + AHT20
  for (int i = 0; i < 5; i++) {
    TwoWire& w = (i < 4) ? Wire : Wire1;
    ok[i] = ina[i]->begin(&w);
    if (ok[i]) setAveraging(w, addr[i]);
  }
  ahtOk = aht.begin(&Wire1);
  ds.begin();
  ds.setResolution(12);
  ds.setWaitForConversion(false);                  // don't block the loop for 750 ms
  ds.requestTemperatures();

  Serial.print("# firmware: "); Serial.println(FW);
  for (int i = 0; i < 5; i++) {
    Serial.print("# INA219 #"); Serial.print(i + 1); Serial.print(' ');
    Serial.print(ch[i]); Serial.println(ok[i] ? " OK" : " MISSING");
  }
  Serial.print("# AHT20 "); Serial.println(ahtOk ? "OK" : "MISSING");
  Serial.print("# DS18B20 found: "); Serial.println(ds.getDeviceCount());
  Serial.print("# band: on > "); Serial.print(BAT_ON, 2);
  Serial.print(" V, off < "); Serial.print(BAT_OFF, 2);
  Serial.println(" V, min switch 60 s; INA219 128x averaging; relay_on = state during the reading");
  Serial.print("t_ms,seq");
  for (int i = 0; i < 5; i++) {
    Serial.print(','); Serial.print(ch[i]); Serial.print("_vbus,");
    Serial.print(ch[i]); Serial.print("_vshunt");
  }
  Serial.println(",panelB_C,air_C,air_rh,pico_C,relay_on");

  rp2040.wdt_begin(8000);                          // restart if the loop ever hangs for 8 s
}

void loop() {
  rp2040.wdt_reset();
  if ((long)(millis() - nextMs) < 0) return;      // once a second
  nextMs += 1000;

  float vb[5], vs[5];
  for (int i = 0; i < 5; i++) {
    vb[i] = vs[i] = NAN;
    if (!ok[i]) continue;
    vb[i] = ina[i]->getBusVoltage_V();
    if (!ina[i]->success()) vb[i] = NAN;           // failed I2C read: log nan, not junk
    vs[i] = ina[i]->getShuntVoltage_mV();
    if (!ina[i]->success()) vs[i] = NAN;
  }
  float tB = ds.getTempCByIndex(0);                // result of last second's conversion
  if (tB == DEVICE_DISCONNECTED_C || tB == 85.0) tB = NAN;  // -127 = no sensor, 85 = power-on value
  ds.requestTemperatures();                        // start the next one
  float tA = NAN, rh = NAN;
  if (ahtOk) { sensors_event_t h, t; aht.getEvent(&h, &t); tA = t.temperature; rh = h.relative_humidity; }
  float tPico = analogReadTemp();                  // chip temperature, not room air

  // Band control: keep the battery between 3.7 and 4.0 V so the charger keeps tracking
  bool measuredOn = relayOn;                       // state while this second was measured
  float vBat = vb[2];
  bool want = relayOn;
  if (vBat > BAT_ON)  want = true;
  if (vBat < BAT_OFF) want = false;
  if (isnan(vBat)) relayOn = false;                // no battery reading: off immediately
  else if (want != relayOn && millis() - lastSwitch >= MIN_SWITCH_MS) {
    relayOn = want;
    lastSwitch = millis();
  }
  digitalWrite(RELAY_PIN, relayOn ? HIGH : LOW);

  // Raw CSV line
  Serial.print(millis()); Serial.print(','); Serial.print(++seq);
  for (int i = 0; i < 5; i++) { out(vb[i], 3); out(vs[i], 2); }
  out(tB, 2); out(tA, 2); out(rh, 1); out(tPico, 1);
  Serial.print(','); Serial.println(measuredOn ? 1 : 0);

  // Every 5 s: a readable summary (uncalibrated, approximate)
  if (seq % 5 == 0) {
    float aV = vb[1] + vs[1] / 1000, aI = vs[1] * 10;   // 0.1 ohm: mV x 10 = mA
    Serial.print("# light ");    Serial.print(vs[0] * 10 / 2.8, 0);   // % of 280 mA
    Serial.print("% | A ");      Serial.print(aV, 2); Serial.print(" V ");
    Serial.print(aI, 0);         Serial.print(" mA ");  Serial.print(aV * aI / 1000, 3);
    Serial.print(" W | bat ");   Serial.print(vBat, 2); Serial.print(" V ");
    Serial.print(vs[2] * 10, 0); Serial.print(" mA | B Voc ");
    Serial.print(vb[4] + vs[4] / 1000, 2);
    Serial.print(" V | panelB "); Serial.print(tB, 1);
    Serial.print(" C, air ");    Serial.print(tA, 1);
    Serial.print(" C, pico ");   Serial.print(tPico, 1);
    Serial.print(" C | relay "); Serial.println(relayOn ? "ON" : "off");
  }
}