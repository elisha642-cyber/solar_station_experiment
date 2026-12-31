# Solar station runs

One folder per run. Raw logs are never edited (large ones are gzipped); every number in a
run's README comes from the scripts next to it. Calibration:
[`../calibration/data/ina219.yaml`](../calibration/data/ina219.yaml).
Panel model: [`../sim/panel_model.py`](../sim/panel_model.py).

| Run | Firmware | What | Headline |
|---|---|---|---|
| 2026-12-20 | v0.1 | Evening bring-up indoors (log not in the repo) | Star ground fixed a 60 mV offset; relay band set to 3.7/4.0 V |
| [2026-12-21](2026-12-21/) | v0.2 | First sunny morning, 2 h | Label model 0.36 V off; I0 fitted (5 → 2.17 nA); charger 87–89 % |
| [2026-12-22](2026-12-22/) | v0.2 | Five days, 434,690 readings, no gaps | Fitted model holds (A current ±0.5 %); Voc −22 mV/°C; panel 65 °C; box 47 °C |

Each run's README lists its panel order and run notes (when the box was moved, covered, etc.).
