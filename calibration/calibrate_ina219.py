#!/usr/bin/env python3
"""Guided INA219 calibration for the solar station.

Needs: the Pico running firmware/ (ina219_cal_fw), plugged in by USB, PlatformIO monitor CLOSED.
Install once:  py -m pip install pyserial
Run:           py calibrate_ina219.py          (add --port COM5 if the Pico isn't found)

Walks you through every step, checks each measurement, then writes to data/:
  <date>_ina219_raw.csv   every measurement, including rejected attempts (never edit)
  <date>_ina219.yaml      gain and offset per board, plus quality checks
  ina219.yaml             copy of the newest calibration (what the analysis reads)
Model: I_mA = gain * (vshunt_mV - offset_mV) / 0.1
"""
import argparse, datetime, pathlib, shutil, sys, time
import serial, serial.tools.list_ports

SHUNT_OHM = 0.1
ROLES = {1: "ref", 2: "a_in", 3: "bat", 4: "c", 5: "b"}
STEPS = [("zero", 0), ("1x220", 1), ("2x220", 2), ("4x220", 4), ("8x220", 8), ("zero_end", 0)]
DATA = pathlib.Path(__file__).parent / "data"

WIRING = """
WIRING (USB unplugged while you wire):
  Pico pin 40 (VBUS) -> meter RED probe (mA jack, dial on mA DC)
  meter BLACK probe  -> #1 VIN+
  #1 VIN- -> #2 VIN+ -> ... -> #5 VIN- -> 220 ohm resistor(s) -> GND
  The meter is part of the circuit: it must stay connected during every current step.
  Never connect #5 VIN- straight to GND without a resistor.
  Use wire wrapped on the probe tips (or clips) so your hands are free.
"""


def find_port():
    for p in serial.tools.list_ports.comports():
        if p.vid == 0x2E8A:                       # Raspberry Pi USB vendor id
            return p.device
    sys.exit("Pico not found. Plug it in, close the PlatformIO monitor, or use --port COMx.")


def ask_float(prompt):
    while True:
        try:
            return float(input(prompt).strip().replace(",", "."))
        except ValueError:
            print("   Type a number, e.g. 22.66")


def command(ser, letter):
    ser.write(letter.encode())
    lines = []
    while True:
        line = ser.readline().decode(errors="replace").strip()
        if not line:
            sys.exit("The Pico stopped answering. Check the USB cable and rerun.")
        if line == "END":
            return lines
        lines.append(line.split(","))


def measure(ser):
    boards, air = {}, ""
    for row in command(ser, "M"):
        if row[0] == "D":
            boards[int(row[1])] = (float(row[2]), float(row[3]), float(row[4]))
        elif row[0] == "T":
            air = row[1]
    return boards, air


def check(boards, meter_mA):
    """Return a list of problems, empty if the step looks right."""
    problems = []
    for b, (v, sd, vbus) in boards.items():
        expect = meter_mA * SHUNT_OHM                # mV across a 0.1 ohm shunt
        if meter_mA == 0 and abs(v) > 0.1:
            problems.append(f"board {b} reads {v:.3f} mV with no current: is pin 40 unplugged?")
        if meter_mA > 0 and abs(v - expect) > 0.03 * expect + 0.05:
            problems.append(f"board {b} reads {v:.3f} mV, expected about {expect:.2f} mV: "
                            "is the meter still connected and the chain complete?")
        if sd > 0.05:
            problems.append(f"board {b} is noisy (sd {sd:.3f} mV): a loose wire?")
    return problems


def fit(points):
    """Least-squares line I = a*V + c. Returns gain, offset_mV, max residual (mA)."""
    n = len(points)
    sv = sum(v for v, _ in points); si = sum(i for _, i in points)
    svv = sum(v * v for v, _ in points); svi = sum(v * i for v, i in points)
    a = (n * svi - sv * si) / (n * svv - sv * sv)
    c = (si - a * sv) / n
    resid = max(abs(i - (a * v + c)) for v, i in points)
    return a * SHUNT_OHM, -c / a, resid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    args = ap.parse_args()

    ser = serial.Serial(args.port or find_port(), 115200, timeout=15)
    time.sleep(2); ser.reset_input_buffer()

    info = command(ser, "I")
    fw = next(r[1] for r in info if r[0] == "FW")
    missing = [f"board {r[1]} ({r[2]})" for r in info if r[0] == "BOARD" and r[3] != "OK"]
    aht_ok = any(r[0] == "AHT" and r[1] == "OK" for r in info)
    print(f"Connected: {fw}. AHT20: {'found' if aht_ok else 'NOT found'}.")
    if missing:
        sys.exit("Not answering: " + ", ".join(missing) + ". Check their VCC/GND/SDA/SCL wires.")
    print("All 5 INA219 boards answer.")
    print(WIRING)

    now = datetime.datetime.now()
    meta = {
        "date": now.strftime("%Y-%m-%d %H:%M"),
        "operator": input("Operator (initials are fine): ").strip(),
        "reference_meter": input("Reference meter [UNI-T UT139C, mA DC]: ").strip()
                           or "UNI-T UT139C, mA DC",
        "notes": input("Notes (Enter for none): ").strip(),
        "firmware": fw,
        "shunt_nominal_ohm": SHUNT_OHM,
        "ina219_config": "library default 32V/2A (12-bit ADC, PGA /8 = +-320 mV)",
    }
    DATA.mkdir(exist_ok=True)
    stamp = now.strftime("%Y-%m-%d_%H%M")
    raw_path = DATA / f"{stamp}_ina219_raw.csv"
    raw = open(raw_path, "w", newline="")
    for k, v in meta.items():
        raw.write(f"# {k}: {v}\n")
    raw.write("step,time,load,meter_before_mA,meter_after_mA,board,vshunt_mV,vshunt_sd_mV,"
              "vbus_V,air_C,status\n")

    kept = {}                                        # label -> (meter_mA, boards)
    for step, (label, n) in enumerate(STEPS, 1):
        print(f"\n=== Step {step}/{len(STEPS)}: {label} ===")
        while True:
            if n == 0:
                print("Unplug the wire at Pico pin 40 (VBUS). No current must flow.")
                input("Press Enter to measure...")
                before = after = 0.0
                boards, air = measure(ser)
            else:
                print(f"1. Unplug pin 40.  2. Fit {n} x 220 ohm in parallel from #5 VIN- to GND.")
                print("3. Plug pin 40 back in. Keep the meter connected. Wait until it settles.")
                before = ask_float("Meter reading (mA), then Enter to measure: ")
                print("   Measuring, don't touch anything...")
                boards, air = measure(ser)
                after = ask_float("Meter reading now (mA): ")
            meter = (before + after) / 2
            problems = check(boards, meter)
            if n and abs(after - before) > 0.15:
                problems.append(f"current drifted {before} -> {after} mA during the step")
            for p in problems:
                print("   ! " + p)
            ok = not problems or input("Keep this step anyway? [y/N] ").strip().lower() == "y"
            status = "ok" if ok else "rejected"
            t = datetime.datetime.now().strftime("%H:%M:%S")
            for b, (v, sd, vbus) in boards.items():
                raw.write(f"{step},{t},{label},{before},{after},{b},{v:.4f},{sd:.4f},"
                          f"{vbus:.3f},{air},{status}\n")
            raw.flush()
            if ok:
                kept[label] = (meter, boards)
                print("   Step OK." if not problems else "   Kept.")
                break
            print("   Fix it, then the step runs again.")
    raw.close()
    print("\nAll steps done. Unplug pin 40 and move the red probe back to the VOhm jack.")

    # ---- calculate and write the calibration ----
    lines = [f"# INA219 calibration. Model: I_mA = gain * (vshunt_mV - offset_mV) / {SHUNT_OHM}",
             f"date: {meta['date']}", f"operator: {meta['operator']}",
             f"reference_meter: {meta['reference_meter']}", f"raw_data: {raw_path.name}",
             f"firmware: {fw}", "boards:"]
    print(f"\n{'board':<6}{'role':<6}{'gain':>8}{'offset mV':>11}{'max err mA':>12}{'drift mV':>10}")
    for b in range(1, 6):
        pts = [(bd[b][0], m) for m, bd in kept.values()]
        gain, off, resid = fit(pts)
        drift = kept["zero_end"][1][b][0] - kept["zero"][1][b][0]
        print(f"{b:<6}{ROLES[b]:<6}{gain:>8.4f}{off:>11.4f}{resid:>12.3f}{drift:>10.4f}")
        lines.append(f"  {b}: {{role: {ROLES[b]}, gain: {gain:.4f}, offset_mV: {off:.4f}, "
                     f"max_residual_mA: {resid:.3f}, zero_drift_mV: {drift:.4f}}}")
        if not 0.97 < gain < 1.03:
            print(f"   ! board {b}: gain far from 1, check its shunt and wiring")
        if abs(drift) > 0.01:
            print(f"   ! board {b}: offset drifted during the run")
    yaml_path = DATA / f"{stamp}_ina219.yaml"
    yaml_path.write_text("\n".join(lines) + "\n")
    shutil.copy(yaml_path, DATA / "ina219.yaml")
    print(f"\nSaved: {raw_path}\n       {yaml_path}\n       {DATA / 'ina219.yaml'} (newest)")


if __name__ == "__main__":
    main()
