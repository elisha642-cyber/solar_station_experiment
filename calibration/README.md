# INA219 calibration (solar station)

Finds each INA219 board's **offset** and **gain** against a multimeter, so all five
read the same current the same way. The analysis then uses:

    I_mA = gain * (vshunt_mV - offset_mV) / 0.1

Calibration belongs to the **physical board** (sticker #1–#5), not to its job in
the station. If boards are swapped, the calibration moves with them.

## Files
| Path | What |
|---|---|
| `firmware/` | PlatformIO project for the Pico. It only measures: `I` = which sensors answer, `M` = measure all boards (200 interleaved rounds, ~3 s) |
| `calibrate_ina219.py` | Runs on the laptop: guides every step, checks each measurement, fits the line, writes the files |
| `data/<date>_ina219_raw.csv` | Every measurement including rejected attempts. Never edited |
| `data/<date>_ina219.yaml` | Result of that run |
| `data/ina219.yaml` | Copy of the newest result: the analysis reads this one |

## Wiring
I2C side as in the station: boards #1–#4 on GP4/GP5 (Wire), #5 and the AHT20 on
GP2/GP3 (Wire1), all VCC to 3V3(OUT) pin 36.

Current side, all shunts in series so every board sees the same current:

    Pico pin 40 (VBUS 5V) -> meter RED (mA jack, mA DC) -> meter BLACK -> #1 VIN+
    #1 VIN- -> #2 VIN+ -> ... -> #5 VIN- -> 220 ohm resistor(s) -> GND

- The meter is part of the circuit: keep it connected during every current step.
- Never connect #5 VIN- straight to GND. The resistors set the current.
- Wrap solid wire around the probe tips (or use clips) for free hands.

## Run
1. Upload `firmware/` (open that folder in VS Code / PlatformIO, then Upload).
2. **Close the PlatformIO serial monitor** (it would hold the COM port).
3. Once: `py -m pip install pyserial`
4. In a terminal in this folder: `py calibrate_ina219.py` (add `--port COM5` if the
   Pico isn't found automatically).
5. Follow the prompts. Steps: zero → 1×, 2×, 4×, 8× 220 Ω in parallel → zero_end.
   For current steps you type the meter reading before and after; the script
   rejects steps where the boards disagree with the meter (e.g. meter disconnected),
   the current drifted, or a board is noisy.
6. At the end it prints the table and writes the files to `data/`. Commit them.

## Quality checks in the output
| Column | Good | Meaning if not |
|---|---|---|
| gain | 0.97–1.03 | shunt or wiring problem |
| max err mA | < ~0.15 | board not linear, or meter misread |
| drift mV | < 0.01 | offset moved during the run (warm-up, temperature) |

## Results so far
| Date | #1 ref | #2 a_in | #3 bat | #4 c | #5 b | Notes |
|---|---|---|---|---|---|---|
| 2026-12-16 | 0.9933 | 0.9910 | 0.9953 | 0.9960 | 0.9952 | manual sketch v1.2; step 2 excluded; no zero_end |

Boards read 0.4–0.9% high (shunt tolerance). Without calibration η_C = #3 ÷ #2
would read 0.4% too high. Absolute accuracy is limited by the UT139C (~±1%);
board-to-board agreement is ~±0.1%.

Not done yet: bus voltage (Vbus) calibration against the meter in V mode.
