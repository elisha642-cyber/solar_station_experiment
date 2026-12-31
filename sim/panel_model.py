"""The PANEL model from solar_models.lib, in Python.

Same single-diode equations and SPICE temperature scaling, so the analysis
notebooks can run the model on every logged minute without LTspice.
Checked against ngspice: 1.496 W at 5.84 V (25 C, full sun), Voc 6.66 V (45 C).

    I = ISC*G - I0(T) * (exp(Vx / (NID*Vt)) - 1) - Vx/RSH,   V = Vx - I*RS
"""
import numpy as np

K, Q = 1.380649e-23, 1.602177e-19
LABEL = dict(ISC=0.28, I0=5e-9, NID=15.6, RS=0.8, RSH=1000)   # guessed from the label
FITTED = dict(LABEL, I0=2.17e-9)                                # fitted to Voc on 2026-12-21


def iv_curve(G, TC, ISC=0.28, I0=5e-9, NID=15.6, RS=0.8, RSH=1000,
             EG=13.32, XTI=36, TNOM=25, n=4000):
    """I-V curve of the panel. G = light (1 = full sun), TC = panel temperature C.
    Returns (V, I) arrays from short circuit to open circuit."""
    T, T0 = TC + 273.15, TNOM + 273.15
    vt = K * T / Q
    i0 = I0 * np.exp((T / T0 - 1) * EG / (NID * vt)) * (T / T0) ** (XTI / NID)
    vx = np.linspace(0, 9, n)
    i = G * ISC - i0 * (np.exp(vx / (NID * vt)) - 1) - vx / RSH
    v = vx - i * RS
    keep = i >= 0
    return v[keep], i[keep]


def summary(G, TC, **p):
    """Isc, Voc, Pmax and Vmp for one light level and temperature."""
    v, i = iv_curve(G, TC, **p)
    pw = v * i
    k = pw.argmax()
    return dict(isc=i[0], voc=v[-1], pmax=pw[k], vmp=v[k])


def current_at(G, TC, volts, **p):
    v, i = iv_curve(G, TC, **p)
    return np.interp(volts, v, i)


if __name__ == "__main__":
    for tc, g in [(25, 1), (45, 1), (45, .2), (70, .5)]:
        s = summary(g, tc)
        print(f"{tc} C, sun {g}: Isc {s['isc']:.3f} A, Voc {s['voc']:.2f} V, "
              f"Pmax {s['pmax']:.2f} W at {s['vmp']:.2f} V")
