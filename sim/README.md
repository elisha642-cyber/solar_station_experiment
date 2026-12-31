# Solar station: LTspice simulation

Simulates the station described in [`../README.md`](../README.md): reference panel, panel A → CN3791 → battery
(+ Pico + switchable 10Ω load), panel B open-circuit for the temperature test.

| File | What |
|---|---|
| `solar_station.asc` | LTspice schematic (open this) |
| `PANEL.asy`, `CN3791.asy` | Symbols for the two models; keep in the same folder |
| `solar_station.cir` | Same circuit as a netlist (ngspice / LTspice) |
| `solar_models.lib` | The panel and CN3791 models |

Keep these files in one folder: the schematics include `solar_models.lib`.

## Step 1: the panel as a component

Before the system, test the panel model alone, the way a datasheet would.

| File | Sweep |
|---|---|
| `panel_light.asc` | Sun 10 / 30 / 60 / 100 %, panel at 45 °C |
| `panel_temp.asc` | Panel 25 / 45 / 60 / 70 °C, half sun |
| `panel_cell.asc` | The same model drawn open: Iph source, diode, Rsh, Rs (no symbol) |

The model has five parameters, all settable per panel on the symbol's SpiceLine:
`ISC` (light current at full sun), `I0` and `NID` (the diode: saturation current and
ideality × 12 cells), `RS` (series), `RSH` (shunt), plus `TC` (panel temperature).
Defaults are in `solar_models.lib`; they are guesses from the label
until the I-V tracer gives real curves to fit them to.

`VPV` is an ideal electronic load: it forces the panel voltage from 0 to 7.5 V, which
traces the whole I-V curve. Plot `I(VPV)` (I-V curve) and `V(pv)*I(VPV)` (P-V curve).
The `.meas` lines print Isc, Voc, Pmax (with the voltage where it happens), the power at
the CN3791's 5.4 V and the percentage lost there: **View → SPICE Error Log**.

Expected (checked in ngspice with the same model):

| Panel, sun | Isc | Voc | Pmax at V |
|---|---|---|---|
| 25 °C, 100 % | 0.280 A | 7.14 V | 1.50 W at 5.84 V |
| 45 °C, 100 % | 0.280 A | 6.66 V | 1.36 W at 5.36 V |
| 45 °C, 20 % | 0.056 A | 5.94 V | 0.23 W at 4.80 V |
| 70 °C, 50 % | 0.140 A | 5.73 V | 0.56 W at 4.53 V |

## Step 2: model vs reality

The defaults in `solar_models.lib` are guesses from the panel's label. Measured data
showed the open-circuit voltage is 0.36–0.42 V higher than the model. One parameter fixes
it: **I0 = 2.17n** instead of 5n (fitted on 2026-12-21, validated on 22–27 Dec, see
[../results/](../results/)). To use the fitted panel in LTspice, set
`I0=2.17n` on the panel's SpiceLine.

`panel_model.py` is the same model in Python (checked against ngspice), used by the
analysis scripts to run the model on every logged minute.

## Step 3: the system

`solar_station.asc` (below): reference panel, panel A → CN3791 → battery, panel B.

## Settings (`.param` line)
`TA` panel A / reference temperature °C · `TB` panel B temperature (stepped 15–60°C) ·
`VB` battery voltage · `LOAD` 1 = relay on (10Ω load).

## Traces to plot (X axis = sun level 0..1)
| Trace | Real-world equivalent |
|---|---|
| `I(RS1)` | INA219 #1: sun meter (~280 mA at full sun) |
| `V(pv_a)*I(RS2)` | INA219 #2: panel A power |
| `V(bat_node)*I(RS3)` | INA219 #3: battery power (+ charging, − draining) |
| `V(b_out)` | INA219 #5: panel B Voc, one curve per temperature |
| `V(pv_a)` | where the MPPT holds panel A |

## First results (ngspice, VB=3.8V, TA=45°C)
| Sun | Ref mA | Panel A V | Panel A W | Battery W (load off) | Battery W (load on) |
|---|---|---|---|---|---|
| 0.1 | 28 | 5.54 | 0.01 | −0.13 | −1.49 |
| 0.3 | 84 | 5.54 | 0.31 | +0.13 | −1.24 |
| 0.6 | 168 | 5.55 | 0.76 | +0.52 | −0.87 |
| 1.0 | 280 | 5.57 | 1.34 | +1.03 | −0.38 |

- Panel B Voc at full sun: **−24 mV/°C** (7.50 V at 10°C → 6.42 V at 55°C).
- Hot panel A (45°C) gives 1.34 W, not the 1.5 W label (rated at 25°C).
- In weak light the CN3791's **fixed** 5.4V MPPT setpoint is above the panel's
  best voltage, so it harvests almost nothing below ~10% sun: a real effect to look for.
- With the 10Ω load on, the battery drains even in full sun: the band control works.
