# Solar station: LTspice simulation

Simulates the station in [`../docs/plan.md`](../docs/plan.md): reference panel, panel A → CN3791 → battery
(+ Pico + switchable 10Ω load), panel B open-circuit for the temperature test.

| File | What |
|---|---|
| `solar_station.asc` | LTspice schematic (open this) |
| `PANEL.asy`, `CN3791.asy` | Symbols for the two models; keep in the same folder |
| `solar_station.cir` | Same circuit as a netlist (ngspice / LTspice) |
| `solar_models.lib` | The panel and CN3791 models |

Keep these files in one folder: the schematic includes `solar_models.lib`.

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
