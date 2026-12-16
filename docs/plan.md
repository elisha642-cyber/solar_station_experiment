# Solar experiment station

**Status:** planned (2026-12-13). Phase 1 can be built now with no soldering.

## Goal
Measure how solar panels really perform and why: light level, panel temperature,
tilt/shade, the CN3791's MPPT, and where the energy goes (panel → charger → battery → load).
Compare results with the LTspice model in [`../sim/`](../sim/).

## Controller: Raspberry Pi Pico 2 WH
| Need | Why the Pico fits |
|---|---|
| 5 INA219s (only 4 addresses exist) | **Two I2C buses**: Wire (GP4/GP5) + Wire1 (GP2/GP3) |
| Station outdoors, laptop indoors | **WiFi** to send data (phase 3) |
| Can run from the battery it measures | **VSYS takes 1.8–5.5V**: LiPo directly, no boost |
| Thermistor / light sensors | 3 ADC pins (GP26–28) |
| Owned | 3 units. Use one that was **not** on the 15V rail (turret) |

Not the Uno (1 I2C bus, no WiFi, needs a boost from the battery, ~50mA idle).
Not the T7-S3 (RESERVED for the e-book).

## Where the 5 INA219s go
```
           ┌──────────── INA219 #1 (shorted) ── REFERENCE panel ─┐  light meter
           │
TEST panel A ── INA219 #2 ── CN3791 SOLAR │ BAT ── INA219 #3 ── battery
                                          │ BAT ── INA219 #4 ── load (Pico / LEDs)
TEST panel B ── INA219 #5 ── experiment channel (open / resistor / 2nd CN3791)
All panel −, CN3791 −, battery −, load − ═══ Pico GND
```
| # | Address / bus | Placed | Measures | Insight |
|---|---|---|---|---|
| 1 | 0x40 / Wire | Reference panel, VIN− shorted to GND | Isc | **Light level**: irradiance ≈ Isc / 0.28A × 1000 W/m². Turns every other reading into "per unit of sun" |
| 2 | 0x41 / Wire | Panel A → CN3791 SOLAR | Panel V, I, P | Power actually harvested; where the MPPT holds the panel (compare with the max-power point from the model) |
| 3 | 0x44 / Wire | CN3791 BAT → battery + | Charge V, I, P | **Charger efficiency** = #3 ÷ #2; when it switches to 4.2V CV mode |
| 4 | 0x45 / Wire | Battery/CN3791 BAT 2nd socket → load | Load V, I, P | **Energy balance**: can the station run itself through a night? |
| 5 | 0x40 / **Wire1** | Panel B → experiment | depends on test | Voc (temperature tests), a fixed resistor, or panel B vs A (tilt, shade, cooling) |

**Panel voltage = bus voltage + shunt voltage** (the INA219 measures on its VIN− side).

## Temperature + environment sensors
| Sensor | Owned | Where |
|---|---|---|
| DS18B20 (waterproof) | 1 | Taped to the **back of panel B** (centre, foil tape) |
| Thermistor | 1 | Back of panel A (ADC GP26, 10K divider) |
| AHT20 | 1 | Air temp + humidity, **in the shade** (Wire, 0x38: no clash) |
| More DS18B20s | buy 3–4 | One per panel; all share one data pin (1-Wire) |

## Experiments (what you'll learn)
1. **Panel line-up**: same sun, measure Isc and Voc of all 5 "identical" panels on channel #5. Shows manufacturing spread (expect a few %).
2. **Temperature effect**: log panel B's Voc against its back temperature at the same light (#1). Prediction: about **−25mV per °C** (12 cells × ~−2.1mV/°C, ~−0.35%/°C). Cold morning vs hot noon, or cool one panel's back with a wet cloth.
3. **MPPT check**: is the CN3791 holding panel A near its max-power voltage (~5.7V in the model)? Compare #2's voltage with the simulation.
4. **Efficiency chain**: sun → panel → charger → battery. Where is power lost?
5. **Tilt / shade**: panel B at a different angle, or one cell shaded, vs panel A.
6. **24h energy balance**: does the battery end the day fuller than it started?

## Build phases
| Phase | Needs | What |
|---|---|---|
| 1, now | nothing new | **#1 on Wire, #5 on Wire1** (both default 0x40, no soldering) + DS18B20 + AHT20. Light vs panel B Voc vs temperature. Data over USB serial to the laptop |
| 2 | soldering iron | Bridge address pads (#2 A0, #3 A1, #4 A0+A1), add #2–#4 with panel A, CN3791 and battery |
| 3 | – | WiFi logging; station powered from its own battery via VSYS (INA219 #4 measures it) |

## Wiring (phase 1)
| From | To |
|---|---|
| All INA219 + AHT20 VCC / GND | Pico 3V3(OUT) pin 36 / GND |
| INA219 #1 SDA / SCL, AHT20 SDA / SCL | **GP4 / GP5** (Wire) |
| INA219 #5 SDA / SCL | **GP2 / GP3** (Wire1) |
| DS18B20 red / black / yellow | 3V3 / GND / **GP22** + 4.7K from GP22 to 3V3 |
| Reference panel + → #1 VIN+; #1 VIN− → GND | (short circuit through the shunt) |
| Panel B + → #5 VIN+; #5 VIN− open | (Voc test) |
| Both panels' − | Pico GND |

## Code (Arduino IDE, Arduino-Pico core)
Libraries: **Adafruit INA219**, **Adafruit AHTX0**, **OneWire**, **DallasTemperature**.
```cpp
#include <Adafruit_INA219.h>
#include <Adafruit_AHTX0.h>
#include <OneWire.h>
#include <DallasTemperature.h>

Adafruit_INA219 ref(0x40), panelB(0x40);   // same address, different buses
Adafruit_AHTX0 air;
OneWire ow(22); DallasTemperature panelTemp(&ow);

void setup() {
  Serial.begin(115200);
  Wire1.setSDA(2); Wire1.setSCL(3);
  ref.begin(&Wire); panelB.begin(&Wire1);
  air.begin(); panelTemp.begin();
  Serial.println("ms,sun_Wm2,panelB_Voc,panelB_C,air_C");
}

void loop() {
  sensors_event_t hum, temp; air.getEvent(&hum, &temp);
  panelTemp.requestTemperatures();
  float sun = ref.getCurrent_mA() / 280.0 * 1000;              // W/m², approx
  float voc = panelB.getBusVoltage_V() + panelB.getShuntVoltage_mV() / 1000;
  Serial.printf("%lu,%.0f,%.3f,%.2f,%.2f\n", millis(), sun, voc,
                panelTemp.getTempCByIndex(0), temp.temperature);
  delay(5000);
}
```
Save the Serial Monitor output as CSV and graph Voc vs panel temperature.

## Safety
- **Batteries out of direct sun**: LiPo/18650 must not charge above ~45°C. Keep the battery, CN3791 and Pico in a shaded box.
- The reference panel is shorted on purpose: that's safe for solar panels (current is limited by the light), never do it to a battery.
- Check the CN3791's SOLAR− and BAT− are connected (continuity beep) before relying on a common ground.

## Open questions
- Different panel *types* (mono vs poly, bigger panel) would make comparisons richer: optional purchase.
- Which Pico is untouched by the 15V incident?
