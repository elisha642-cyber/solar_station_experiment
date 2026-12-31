# Solar station: my panels against the model

**Status (2026-12-31):** built, calibrated and logging. Six days of data analysed.

Three small 6 V / 1.5 W panels sit on a window sill. A Raspberry Pi Pico 2 W reads five
calibrated current sensors once a second, plus temperature, while one panel charges a LiPo
battery and a relay switches a test load. The project asks two questions:

1. **How well does a simple physics model predict my real panels?**
2. **What does heat cost them?**

Next it moves on to the panel–battery combination and to connecting several panels.

## How the project got here

**The plan.** The first design review ([PDR, rev A](docs/pdr/)) centred on the
CN3791 charger: how close its fixed-voltage "MPPT" gets to the panel's best point. The
LTspice model made predictions before any hardware existed.

**The build.** Five INA219 sensors, calibrated in series against a multimeter to ±0.1 mA
before wiring ([calibration](calibration/)). The wiring went through three
lessons: a shared ground wire shifted readings by 60 mV until it became a star ground, a
relay with too little hysteresis chattered, and a wiring mistake tripped the laptop's USB
protection ([wiring and pin map](docs/wiring.md)).

**The re-scope.** The first sunny morning (21 Dec) showed the charger is fine: 87–89 %
efficient in sun, holding the panel close to its best voltage. That is a detail. The more
interesting result was that **the model from the label was 0.36 V off**, and that the panel
ran **28 °C above the air**. So the project now centres on the panels themselves.

## Results

| Question | Answer | Where |
|---|---|---|
| Is the label-based model right? | No: open-circuit voltage 0.36–0.42 V too low | [21 Dec](results/2026-12-21/), [22–27 Dec](results/2026-12-22/) |
| Can one physical parameter fix it? | Yes: diode current I0 5 → 2.17 nA, fitted on one morning | [fit_model.py](results/2026-12-21/fit_model.py) |
| Does the fitted model hold on new days? | Panel A current within 0.5 % on average (sd 7 %) over 5 days; Voc within 1 % | [22–27 Dec](results/2026-12-22/) |
| What does heat do to voltage? | −22 mV/°C (−0.32 %/°C) at every light level; model −24 | [22–27 Dec](results/2026-12-22/) |
| How hot does the panel get? | 65 °C on a December noon, behind window bars | [22–27 Dec](results/2026-12-22/) |
| What does that cost? | About 0.43 % of power per °C, so ~17 % at 65 °C | model, fitted |
| Does the charger's fixed 5.3 V hurt? | It is the ideal voltage for a ~57 °C panel; costs ~7 % when the panel is cold | model, fitted |
| How much energy? | 2–4.3 Wh a day from one panel; 79–82 % of it leaves the charger | [22–27 Dec](results/2026-12-22/) |

![Model vs real](results/2026-12-22/fig2_model_vs_real.png)

## Lessons

- **Correlation is not cause.** The sun brings light and heat together, so fitting
  voltage against temperature on the first day gave only −13 to −18 mV/°C. Comparing moments with the
  *same* light gave −22 mV/°C, close to physics.
- **A model is a hypothesis.** The label-based model was wrong by 6 %; one physically
  meaningful parameter, fitted on one morning, fixed it for five new days.
- **Measure the setup, not only the experiment.** Ground offsets, relay chatter, sensor lag
  and a 47 °C battery box were all found in the data.

## Next

1. **Shade the battery box** (it reached 47 °C; LiPo charging limit is 45 °C).
2. **Panel matching:** rotate the three panels through the three positions for 5 min each,
   to measure how different "identical" panels are.
3. **Thermal step test:** cover panel B with a white card, uncover it, and watch Voc fall
   while the light stays constant: temperature measured without the light confound.
4. **I-V tracer** (MOSFET load on panel B): the whole curve instead of three points, and all
   five model parameters fitted.
5. **Panel + battery, several panels:** series vs parallel, shading one panel, and how many
   panels and how big a battery a real device needs.

## Repository map

| Folder | What |
|---|---|
| [docs/pdr/](docs/pdr/) | Design review rev A (original scope, 19 slides) |
| [sim/](sim/) | LTspice panel and system models, `panel_model.py` (same model in Python) |
| [calibration/](calibration/) | Calibration firmware, guided script, results |
| [docs/wiring.md](docs/wiring.md) | Pin map, star ground, power-up checks |
| [results/](results/) | Raw logs (never edited), analysis scripts, figures |

## Hardware

Pico 2 WH · 5× INA219 (0.1 Ω shunts, two I2C buses) · CN3791 MPPT charger · 2000 mAh LiPo ·
DS18B20 on panel B · AHT20 · HW-482 relay with a 10 × 100 Ω load · 3 × 6 V 1.5 W panels.
Roles: **Ref** shorted through INA219 #1 (its current = light level) · **A** into the
CN3791 (#2), battery (#3), load (#4) · **B** open circuit (#5) with the temperature sensor.

## Safety

- **Battery out of the sun:** LiPo must not charge above ~45 °C. Keep the battery, CN3791
  and Pico shaded; only the panels in the sun.
- The reference panel is shorted on purpose: safe for a solar panel (light limits the
  current), never for a battery.
- Beep-test SOLAR− and BAT− continuity and the ground star before powering up.
