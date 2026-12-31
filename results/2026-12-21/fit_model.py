"""Fit the panel model's diode current I0 to panel B's open-circuit voltage.

    python fit_model.py

Uses 09:22-10:44 (direct sun, relay off). Light comes from the reference panel's
short-circuit current, temperature from the DS18B20 on panel B. All other model
parameters stay at their label values. Result: I0 = 2.17 nA (label guess: 5 nA),
used as FITTED in ../../sim/panel_model.py and tested on new days
in ../2026-12-22/.
"""
import re, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "../../sim"))
from panel_model import summary, LABEL

df = pd.read_csv(HERE / "device-monitor-261221-085155.log", comment="#")
df = df[pd.to_numeric(df.seq, errors="coerce").notna()].astype(float)
df["time"] = pd.Timestamp("2026-12-21 08:51:55") + pd.to_timedelta(df.t_ms, unit="ms")
cal = {int(b): (float(g), float(o)) for b, g, o in re.findall(
    r"(\d): \{role: \w+, gain: ([\d.]+), offset_mV: ([-\d.]+)",
    (HERE / "../../calibration/data/ina219.yaml").read_text())}
g, o = cal[1]; df["ref_I"] = g * (df.ref_vshunt - o) / 0.1
df["b_V"] = df.b_vbus + df.b_vshunt / 1000
d = df[(df.time >= "2026-12-21 09:22") & (df.relay_on == 0)]
d = d.set_index("time").resample("30s").mean(numeric_only=True).dropna()
sun = d.ref_I / 1000 / LABEL["ISC"]

def mean_error(i0):
    voc = [summary(s, t, **dict(LABEL, I0=i0))["voc"] for s, t in zip(sun, d.panelB_C)]
    return (d.b_V - voc).mean()

print(f"label model (I0 = 5 nA): Voc error {1000 * mean_error(5e-9):+.0f} mV")
lo, hi = 1e-9, 5e-9                       # bisection on log scale
for _ in range(30):
    mid = (lo * hi) ** .5
    lo, hi = (lo, mid) if mean_error(mid) > 0 else (mid, hi)
print(f"fitted I0 = {mid * 1e9:.2f} nA, Voc error {1000 * mean_error(mid):+.1f} mV")
