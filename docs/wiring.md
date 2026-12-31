# Solar station: pin map and wiring

**State:** 2026-12-20. Three panels (reference, A, B), battery on the CN3791, relay band
control. Planned parts are marked *(planned)*.

Colour code: **red** = +, **black** = GND, **blue** = SDA, **yellow** = SCL,
**white/green** = other signals.

## Pico 2 WH: pins used

```
                    ┌──USB──┐
          GP0  1 ●  │       │  ● 40 VBUS ──── relay +  (5 V, only while on USB)
          GP1  2 ●  │       │  ● 39 VSYS      (planned: battery power)
          GND  3 ●  │       │  ● 38 GND ───── GND rail
 Wire1 SDA GP2 4 ●──┤       │  ● 37 3V3_EN
 Wire1 SCL GP3 5 ●──┤       │  ● 36 3V3(OUT) ─ 3.3 V rail
 Wire  SDA GP4 6 ●──┤       │  ...
 Wire  SCL GP5 7 ●──┤       │  ● 29 GP22 ──── DS18B20 data
          GND  8 ●  │       │  ● 28 GND
 tracer   GP6  9 ●  │       │  (planned)
          ...       │       │
 relay S  GP15 20 ●─┘       │
```

| Pico pin | Name | Connected to | Notes |
|---|---|---|---|
| 4 | GP2 (Wire1 SDA) | INA219 #5 SDA, AHT20 SDA | second I2C bus |
| 5 | GP3 (Wire1 SCL) | INA219 #5 SCL, AHT20 SCL | |
| 6 | GP4 (Wire SDA) | INA219 #1–#4 SDA | first I2C bus |
| 7 | GP5 (Wire SCL) | INA219 #1–#4 SCL | |
| 9 | GP6 | *(planned)* 10 kΩ → MOSFET gate | tracer PWM, 100 kHz |
| 20 | GP15 | relay module S | HIGH = load on |
| 29 | GP22 | DS18B20 data (yellow/white) | 4.7 kΩ pull-up to 3V3 |
| 36 | 3V3(OUT) | 3.3 V rail: VCC of INA219 ×5, AHT20, DS18B20, the 4.7 kΩ | never 5 V on sensors |
| 38 | GND | GND rail | one wire from the rail to the star point |
| 40 | VBUS | relay module + | 5 V from USB; nothing else on this pin |
| 39 | VSYS | unused | *(planned)* battery power |

## I2C devices

| Board | Job | Address | Pads | Bus | VIN+ from | VIN− to | Gain (2026-12-16) |
|---|---|---|---|---|---|---|---|
| INA219 #1 | reference panel, light | 0x40 | none | Wire | reference panel + | GND rail (short) | 0.9933 |
| INA219 #2 | panel A → charger | 0x41 | A0 | Wire | panel A + | CN3791 SOLAR + | 0.9910 |
| INA219 #3 | charger → battery | 0x44 | A1 | Wire | CN3791 BAT socket 1 + | battery + | 0.9953 |
| INA219 #4 | charger/battery → load | 0x45 | A0+A1 | Wire | CN3791 BAT socket 2 + | relay COM | 0.9960 |
| INA219 #5 | panel B, Voc / tracer | 0x40 | none | Wire1 | panel B + | open *(planned: MOSFET drain)* | 0.9952 |
| AHT20 | room air T, RH | 0x38 | – | Wire1 | – | – | – |

Every INA219: VCC → 3.3 V rail, GND → GND rail.
The calibration belongs to the physical board (sticker number), not to its position.

## Power side (use screw terminals, not the breadboard)

```
Reference + ─► #1 ─► GND rail                         (short circuit = light meter)

Panel A + ─► #2 ─► CN3791 SOLAR +
                   CN3791 BAT 1 + ─► #3 ─► battery +
                   CN3791 BAT 2 + ─► #4 ─► relay COM ; relay NO ─► 10 × 100 Ω ─┐
                                                                              │
battery − ───────────────────────────────── STAR POINT ◄──────────────────────┘
CN3791 BAT − ──────────────────────────────►    │
                                                 └── one wire ─► GND rail
Panel B + ─► #5 ─► open                     (planned: MOSFET drain; source ─► panel B −)

Panel −, CN3791 SOLAR −, Pico GND, sensor GNDs ─► GND rail
```

| From | To | Why |
|---|---|---|
| Battery − | star point | the 340 mA load current returns here, not along the GND rail |
| Load resistors (10 × 100 Ω) other end | star point | same |
| CN3791 BAT − | star point | |
| Star point | GND rail (one wire) | single point where power and sensor grounds meet |
| Relay NO | load resistors | NO = load off if the Pico resets |
| Relay NC | nothing | |

## Sensors

| Sensor | Wire | To |
|---|---|---|
| DS18B20 (on panel B's back) | red | 3.3 V rail |
| | black (or blue) | GND rail |
| | yellow (or white) | breadboard row → GP22 (pin 29) |
| 4.7 kΩ pull-up | – | that same row → 3.3 V rail |
| AHT20 (STEMMA QT cable) | red / black | 3.3 V rail / GND rail |
| | blue / yellow | GP2 / GP3 (Wire1) |
| Pico internal sensor | – | chip temperature; *(planned)* log as an extra, not as room air |

## *(Planned)* MOSFET I-V tracer on panel B

| From | To |
|---|---|
| INA219 #5 VIN− | IRLZ44N drain |
| IRLZ44N source | panel B − |
| GP6 | 10 kΩ → gate |
| Gate | 1 µF → GND; 100 kΩ → GND |

## Checks before applying power
Everything unplugged, meter in beep mode, all must be **silent**:
- VBUS (pin 40) ↔ GND
- VBUS (pin 40) ↔ battery + / CN3791 BAT +
- 3V3 (pin 36) ↔ GND (a short chirp from capacitors is OK)
- Battery + ↔ GND

## Power-up order
1. USB to the Pico (relay starts off).
2. Battery into the CN3791 (through #3).
3. Panel A into SOLAR.

Power-down: panel A, then battery, then USB.
