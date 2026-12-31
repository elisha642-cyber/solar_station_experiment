# Run 2026-12-21 (firmware v0.2, sunny)

Raw log `device-monitor-261221-085155.log` is unedited. Start time 08:51:55 comes from the
file name (laptop clock); `time = start + t_ms`. Calibration: `../../calibration/data/ina219.yaml`.

    python analyse.py device-monitor-261221-085155.log ../../calibration/data/ina219.yaml
    python plot.py

Panel order on the roof (left → right): B, A, Ref.

## Run notes

| Time  | Event |
|-------|-------|
| 08:52 | Start, box indoors behind the window, diffuse light only |
| 09:10 | Window covering moved |
| 09:12–09:19 | Ref sees ~100 mA but A only ~14 mA: covering slat shadow on A (photo ~09:18) |
| ~09:20 | Box moved out to the sill, direct sun; window-bar shadows cross the panels |
| 10:44:47 | Battery reached 4.00 V, relay ON (first band cycle) |
| 10:56 | Log copied (run still going) |

## First numbers (preliminary)

- 0 gaps, 0 NaN, 7488 rows.
- Panel A held at 5.31 V by the CN3791 from 0.4 W up to 0.87 W.
- Charger efficiency (CN3791 out / panel A in): 87–89 % between 0.6 and 0.85 W; 47 % below 0.1 W.
  Drops to ~83 % with the relay ON because the battery → load wiring loss is then inside the sum.
- Energy 08:52–10:56: panel A 1240 mWh, charger out 1078 mWh, into battery 935 mWh, load 257 mWh.
- A delivered 87–94 % of ref I_sc in full sun (normal for a panel at its maximum power point).
- Panel B back reached 57 °C, 28 °C above air. Pico in box reached 39.8 °C.
- Voc temperature coefficient, fitted with light (ln ref I_sc) as a second variable: about −13 mV/°C
  (the plain slope gives −7). **Superseded:** light and temperature rose together this morning
  (correlation 0.95), so the fit could not separate them. Five days of data give −22 mV/°C
  ([../2026-12-22/](../2026-12-22/)).

## Model fit

`python fit_model.py`: the LTspice panel model with its label values predicts panel B's
open-circuit voltage 0.36 V too low. Changing one parameter, the diode current I0, from
5 nA to 2.17 nA removes the error. That fitted model is then tested on five new days in
[../2026-12-22/](../2026-12-22/).
