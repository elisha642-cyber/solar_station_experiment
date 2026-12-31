# Run 2026-12-22 → 2026-12-27: five days on the window sill

Firmware v0.2, same setup and panel order as 2026-12-21 (left → right: B, A, Ref),
box on the outside sill behind the window bars. 434,690 readings (1 per second),
**no gaps, no resets**. Panel B's sensor missed only the first 8 readings.

- Raw log: `device-monitor-261222-080620.log.gz` (gzip of the unedited file; start time
  08:06:20 comes from the file name, laptop clock)
- `python analyse.py` prints every number below and writes the three figures
- Model: [`../../sim/panel_model.py`](../../sim/panel_model.py),
  fitted once on 2026-12-21 ([`../2026-12-21/fit_model.py`](../2026-12-21/fit_model.py))

![Five days](fig1_five_days.png)

The sun reaches the sill from about 07:00 and leaves suddenly at about 13:30 (behind the
building). 22 and 25 Dec were clear; 23, 24 and 26 Dec had passing clouds.

## 1. Does the model match the real panels?

The model was fitted on **one** morning (21 Dec) by changing **one** parameter, the diode
current I0 (5 nA from the label → 2.17 nA). These five days are new data it never saw.

![Model vs real](fig2_model_vs_real.png)

| | Model from the label | Fitted model |
|---|---|---|
| Panel B open-circuit voltage | 0.42 V too low | +0.06 V (sd 0.09 V, about 1 %) |
| Panel A current at its operating voltage | – | measured / model = 0.995 (sd 0.07) |

- The fitted model predicts panel A's current to within 0.5 % on average. Panel A is a
  different panel from the one it was fitted on.
- What is left is a pattern, not noise: in weak light the model is 6 % low, in strong light
  5 % high. Likely causes, to test next: panel A runs hotter than panel B's sensor at
  noon (the model takes B's temperature for both), and the window bars shade the
  panels differently as the sun moves.

## 2. What does heat cost?

![Heat](fig3_heat.png)

Light and temperature rise together (the sun heats the panel), so a plain fit of voltage
against temperature mixes the two. Instead, the analysis compares **moments with the same
light** (reference current within 10 mA) across the five days, at different temperatures.

- **Voc falls 22 mV per °C** (−0.32 %/°C), the same at every light level from 20 to
  180 mA. The model predicts 24 mV/°C. Above 190 mA the spread grows (only noon data,
  bar shadows).
- Panel B reached **65 °C** on the clear days, from 11–20 °C at dawn.
- From the fitted model: the best possible power falls **0.43 % per °C**, so at 65 °C the
  panel can give about 17 % less than at 25 °C.
- The CN3791 holds the panel at a fixed 5.3 V. The model says that voltage is ideal for a
  panel at about **57 °C**. A cold panel loses about 7 % at that fixed voltage; a panel near
  60 °C almost nothing. On this sill the fixed setpoint suits the hot hours, when most of
  the energy arrives.

## 3. Panel, charger and battery

| Day | Panel A | Out of charger | To load | Battery net | Charger eff. | Panel B max | Box max |
|---|---|---|---|---|---|---|---|
| 22 Dec, clear (from 08:07) | 4.24 Wh | 3.49 Wh | 4.45 Wh | −0.96 Wh | 82 % | 63 °C | 45 °C |
| 23 Dec, clouds | 3.47 Wh | 2.83 Wh | 2.40 Wh | +0.43 Wh | 81 % | 62 °C | 45 °C |
| 24 Dec, clouds | 3.08 Wh | 2.49 Wh | 1.80 Wh | +0.69 Wh | 81 % | 65 °C | 45 °C |
| 25 Dec, clear | 4.33 Wh | 3.51 Wh | 4.70 Wh | −1.18 Wh | 81 % | 65 °C | 47 °C |
| 26 Dec, clouds | 2.15 Wh | 1.71 Wh | 0.52 Wh | +1.19 Wh | 79 % | 45 °C | 35 °C |

- Over a whole day the charger passes **79–82 %** of panel A's energy. Peak efficiency is 88 %
  (2026-12-21); the daily figure is lower because of the weak morning and afternoon light,
  and because the battery-to-load wiring loss is inside the sum while the load is on.
- The voltage band (load on above 4.0 V, off below 3.7 V) worked every day: 2 switches a
  day (4 on 26 Dec), no chatter, the battery stayed between 3.70 and 4.00 V.
- On clear days the 1.3 W load used more than one panel gives (battery −1 Wh). On cloudy
  days the battery gained. One 1.5 W panel behind this window gives 2–4.3 Wh a day.
- At night the battery loses 0.19 mA into the charger (about 2.5 mAh a night): negligible.

## ⚠️ The box gets too hot

The Pico in the box (same box as the LiPo) read **45–47 °C** at noon on every clear day.
LiPo cells should not be charged above 45 °C. Before the next run: shade the box or move
the battery and electronics inside, leaving only the panels in the sun.

## Limits of this run

- One temperature sensor (panel B). Panel A's temperature is assumed to be the same.
- No I-V tracer yet: the model is compared at three points (short circuit on the
  reference, the charger's operating point on A, open circuit on B), not on the whole curve.
- The AHT20 "air" sensor reads up to 44 °C at noon, so it is heated by the sun and is not
  used as air temperature here.
