"""Five-day run 2026-12-22 .. 2026-12-27: model vs real panel, and what heat costs.

    python analyse.py

Reads the raw log (gzipped, unedited) and the INA219 calibration, prints every
number quoted in README.md and writes the three figures.
"""
import gzip, io, re, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "../../sim"))
from panel_model import iv_curve, summary, current_at, LABEL, FITTED

LOG = HERE / "device-monitor-261222-080620.log.gz"
CAL = HERE / "../../calibration/data/ina219.yaml"
START = pd.Timestamp("2026-12-22 08:06:20")      # from the file name (laptop clock)
K, Q = 1.380649e-23, 1.602177e-19

# ---------- load + calibrate ----------
text = gzip.open(LOG, "rt", newline="").read().replace("\r", "\n")
df = pd.read_csv(io.StringIO(text), comment="#", na_values=["nan"], skip_blank_lines=True)
df = df[pd.to_numeric(df.seq, errors="coerce").notna()].astype(float)
df["time"] = START + pd.to_timedelta(df.t_ms, unit="ms")
cal = {int(b): (float(g), float(o)) for b, g, o in re.findall(
    r"(\d): \{role: \w+, gain: ([\d.]+), offset_mV: ([-\d.]+)", CAL.read_text())}
for ch, b in {"ref": 1, "a": 2, "bat": 3, "load": 4, "b": 5}.items():
    g, o = cal[b]
    df[ch + "_I"] = g * (df[ch + "_vshunt"] - o) / 0.1            # mA
    df[ch + "_V"] = df[ch + "_vbus"] + df[ch + "_vshunt"] / 1000   # V at VIN+
df["a_P"] = df.a_V * df.a_I / 1000
df["bat_P"] = df.bat_vbus * df.bat_I / 1000
df["load_P"] = df.load_vbus * df.load_I / 1000
df["chg_P"] = df.bat_P + df.load_P
print(f"rows {len(df)}, {df.time.iloc[0]} .. {df.time.iloc[-1]}, "
      f"gaps>1.5 s {(df.t_ms.diff() > 1500).sum()}, seq jumps {(df.seq.diff() != 1).sum() - 1}, "
      f"NaN panelB {df.panelB_C.isna().sum()}")

# ---------- 1. daily energy ----------
dt = df.t_ms.diff().fillna(1000) / 1000
df["day"] = df.time.dt.date
e = df.assign(A=df.a_P * dt / 3.6, C=df.chg_P * dt / 3.6, B=df.bat_P * dt / 3.6,
              L=df.load_P * dt / 3.6).groupby("day")
switches = (df.relay_on.diff().fillna(0) != 0).groupby(df.day).sum()
daily = pd.DataFrame({"panelA_mWh": e.A.sum(), "charger_out_mWh": e.C.sum(),
                      "battery_net_mWh": e.B.sum(), "load_mWh": e.L.sum(),
                      "ref_peak_mA": e.ref_I.max(), "panelB_max_C": e.panelB_C.max(),
                      "box_max_C": e.pico_C.max(), "relay_switches": switches,
                      "bat_min_V": e.bat_vbus.min(), "bat_max_V": e.bat_vbus.max()})
daily["charger_eff_%"] = 100 * daily.charger_out_mWh / daily.panelA_mWh
print("\nDaily energy (27 Dec is a partial day, to 08:51)\n", daily.round(1).to_string())
night = df[(df.time.dt.hour >= 19) | (df.time.dt.hour < 5)]
print(f"night battery current {night.bat_I.mean():.3f} mA")

# ---------- 2. model vs real ----------
m = df.set_index("time").resample("1min").mean(numeric_only=True).dropna()
m["SUN"] = m.ref_I / 1000 / LABEL["ISC"]        # light from the reference panel's Isc
s = m[m.ref_I > 60].iloc[::3].copy()            # decent light, every 3rd minute
for name, p in [("label", LABEL), ("fit", FITTED)]:
    s["voc_" + name] = [summary(g, t, **p)["voc"] for g, t in zip(s.SUN, s.panelB_C)]
s["ia_fit"] = [1000 * current_at(g, t, v, **FITTED) for g, t, v in zip(s.SUN, s.panelB_C, s.a_V)]
for name in ("label", "fit"):
    err = 1000 * (s.b_V - s["voc_" + name])
    print(f"Voc measured - model ({name}): mean {err.mean():+.0f} mV, sd {err.std():.0f} mV")
r = s.a_I / s.ia_fit
print(f"panel A current measured/model (fit): mean {r.mean():.3f}, sd {r.std():.3f}, n {len(s)}")
print(r.groupby(pd.cut(s.ref_I, [60, 100, 140, 180, 230])).agg(["mean", "size"]).round(3))

# ---------- 3. heat ----------
m["bin"] = (m.ref_I // 10) * 10
rows = []
for b, g in m[m.ref_I > 20].groupby("bin"):
    if len(g) >= 30 and g.panelB_C.max() - g.panelB_C.min() >= 8:
        rows.append(dict(ref_mA=b, n=len(g), Tmin=g.panelB_C.min(), Tmax=g.panelB_C.max(),
                         dVoc_dT=1000 * np.polyfit(g.panelB_C, g.b_V, 1)[0]))
bins = pd.DataFrame(rows)
w = bins.n * (bins.Tmax - bins.Tmin) ** 2
coef = (bins.dVoc_dT * w).sum() / w.sum()
print(f"\ndVoc/dT at equal light: {coef:.1f} mV/C (bins {bins.dVoc_dT.min():.1f} .. {bins.dVoc_dT.max():.1f}); "
      f"model {1000 * (summary(.5, 55, **FITTED)['voc'] - summary(.5, 25, **FITTED)['voc']) / 30:.1f}")
print(f"panel B max {df.panelB_C.max():.1f} C, box (Pico) max {df.pico_C.max():.1f} C")
temps = np.arange(15, 81, 1)
pm = np.array([summary(.7, t, **FITTED)["pmax"] for t in temps])
fixed = np.array([np.interp(5.3, *(lambda v, i: (v, v * i))(*iv_curve(.7, t, **FITTED))) for t in temps])
print(f"model Pmax change: {100 * np.polyfit(temps, pm / pm[temps == 25][0], 1)[0]:.2f} %/C; "
      f"fixed 5.3 V is best at {temps[np.argmax(fixed / pm)]} C")

# ---------- figures ----------
TXT, SUB, GRID = "#191919", "#666666", "#e6e6e6"
C1, C2, C3, GREY = "#257de0", "#f47230", "#00b894", "#9a9a9a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#bbbbbb", "xtick.color": SUB,
                     "ytick.color": SUB, "axes.labelcolor": SUB})

def title(fig, t, sub):
    fig.text(.06, .955, t, fontsize=17, weight="bold", color=TXT)
    fig.text(.06, .918, sub, fontsize=11, color=SUB)

# fig 1: five days
h = df.set_index("time").resample("2min").mean(numeric_only=True)
fig, ax = plt.subplots(3, 1, figsize=(13, 8.5), sharex=True)
fig.subplots_adjust(left=.07, right=.9, top=.86, bottom=.07, hspace=.25)
title(fig, "Five days on the window sill, 22–27 Dec 2026",
      "1 reading per second, 434,690 rows, no gaps · 2-minute averages · shaded = load switched on")
for a in ax:
    a.fill_between(h.index, 0, 1, where=h.relay_on > .5, transform=a.get_xaxis_transform(),
                   color="#f2c14e", alpha=.25, lw=0)
    a.grid(axis="y", color=GRID)
ax[0].plot(h.index, h.ref_I, color=C1, lw=1.2); ax[0].set_ylabel("Light\n(ref Isc, mA)")
ax[1].plot(h.index, h.panelB_C, color=C2, lw=1.2); ax[1].plot(h.index, h.pico_C, color=GREY, lw=1.2)
ax[1].set_ylabel("°C")
t0 = pd.Timestamp("2026-12-22 21:00")
ax[1].text(t0, h.panelB_C.asof(t0) - 3, "Panel B (back)", va="top", color=TXT)
ax[1].text(t0, h.pico_C.asof(t0) + 3, "Box with the battery (Pico sensor)", va="bottom", color=TXT)
ax[2].plot(h.index, h.bat_vbus, color=C3, lw=1.2)
for y in (4.0, 3.7):
    ax[2].axhline(y, ls=(0, (4, 3)), color=SUB, lw=.8)
ax[2].set_ylabel("Battery (V)")
ax[2].xaxis.set_major_formatter(md.DateFormatter("%d %b"))
fig.savefig(HERE / "fig1_five_days.png", dpi=110)

# fig 2: model vs real
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6))
fig.subplots_adjust(left=.07, right=.97, top=.8, bottom=.11, wspace=.25)
title(fig, "Does the LTspice model match my real panels?",
      "Light from the reference panel, temperature from panel B · one point per 3 minutes, 5 days")
lo, hi = 5.9, 7.4
a.plot([lo, hi], [lo, hi], color=SUB, lw=1)
a.scatter(s.voc_label, s.b_V, s=12, color=GREY, label="Model from the label (I0 = 5 nA)")
a.scatter(s.voc_fit, s.b_V, s=12, color=C1, label="Model fitted on 21 Dec (I0 = 2.2 nA)")
a.set_xlim(lo, hi); a.set_ylim(lo, hi); a.set_xlabel("Model Voc (V)"); a.set_ylabel("Measured Voc, panel B (V)")
a.legend(frameon=False, loc="upper left", fontsize=11)
a.set_title("Open-circuit voltage", loc="left", color=TXT)
b.plot([0, 240], [0, 240], color=SUB, lw=1)
b.fill_between([0, 240], [0, 228], [0, 252], color=GRID, lw=0)
b.scatter(s.ia_fit, s.a_I, s=12, color=C2)
b.text(150, 120, "±5 %", color=SUB)
b.set_xlim(40, 240); b.set_ylim(40, 240)
b.set_xlabel("Model current at panel A's voltage (mA)"); b.set_ylabel("Measured panel A current (mA)")
b.set_title("Current near the maximum power point", loc="left", color=TXT)
fig.savefig(HERE / "fig2_model_vs_real.png", dpi=110)

# fig 3: heat
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6))
fig.subplots_adjust(left=.07, right=.97, top=.8, bottom=.11, wspace=.25)
title(fig, "What heat does to the panel",
      "Left: measured, moments with the same light compared · Right: the fitted model at 70 % sun")
for b0, c in [(40, C1), (100, C2), (150, C3)]:
    g = m[m.bin == b0]
    a.scatter(g.panelB_C, g.b_V, s=10, color=c)
    k = np.polyfit(g.panelB_C, g.b_V, 1); x = np.array([g.panelB_C.min(), g.panelB_C.max()])
    a.plot(x, np.polyval(k, x), color=c, lw=2, label=f"Light {b0}–{b0 + 10} mA: {1000 * k[0]:.0f} mV/°C")
a.legend(frameon=False, loc="upper right", fontsize=10)
a.set_xlim(10, 75)
a.set_xlabel("Panel B temperature (°C)"); a.set_ylabel("Open-circuit voltage (V)")
a.set_title(f"Voc falls {abs(coef):.0f} mV per °C at any light level", loc="left", color=TXT)
a.grid(axis="y", color=GRID)
b.plot(temps, 100 * pm / pm[temps == 25][0], color=C1, lw=2.2)
b.plot(temps, 100 * fixed / pm[temps == 25][0], color=C2, lw=2.2)
sun = m[m.ref_I > 60].panelB_C
b.axvspan(sun.min(), sun.max(), color=GRID, lw=0)
b.text(temps[-1], 100 * pm[-1] / pm[temps == 25][0] + 2, "Best possible", ha="right", color=TXT)
b.text(temps[-1], 100 * fixed[-1] / pm[temps == 25][0] - 4, "At the charger's\nfixed 5.3 V", ha="right", va="top", color=TXT)
b.text((sun.min() + sun.max()) / 2, 107, "panel B in sun, this run", ha="center", color=SUB, fontsize=10)
b.set_ylim(60, 110); b.set_xlabel("Panel temperature (°C)"); b.set_ylabel("Power, % of 25 °C maximum")
b.set_title("Heat costs power; the fixed setpoint suits a hot panel", loc="left", color=TXT)
b.grid(axis="y", color=GRID)
fig.savefig(HERE / "fig3_heat.png", dpi=110)
print("figures written")
