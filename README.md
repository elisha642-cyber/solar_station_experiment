# Solar station experiment

**How much of a solar panel's available power reaches the battery, and what steals the rest?**

A Raspberry Pi Pico 2 W with five INA219 current sensors and temperature sensors measures
small 6 V panels, a CN3791 MPPT charger and a LiPo battery. The results are compared
against an LTspice model whose predictions were written down before measuring.

| Question | |
|---|---|
| Q1 · Temperature | How do the panel's maximum power and best operating voltage change with cell temperature? |
| Q2 · Tracking | How close does the CN3791's fixed-voltage MPPT get to the true maximum? |
| Q3 · Conversion | How efficient is the charger, and how does that change with input power? |
| Q4 · Energy budget | Over a whole day, where does the energy go between the sun and the battery? |

## Status
| Stage | State |
|---|---|
| Simulation (LTspice / ngspice) | ✅ first results, see [sim/](sim/) |
| Preliminary design review | ✅ [PDR slides (PDF)](docs/pdr/solar-station-PDR.pdf) |
| INA219 calibration | ✅ first run 2026-12-16, see [calibration/](calibration/) |
| Experiments | ⏳ planned |
| Results and video | ⏳ planned |

## Repository layout
| Folder | What |
|---|---|
| [docs/plan.md](docs/plan.md) | Design notes: controller choice, sensor placement, wiring, build phases |
| [docs/pdr/](docs/pdr/) | Preliminary design review: PDF and the HTML slide sources |
| [sim/](sim/) | LTspice schematic, netlist and panel / CN3791 models |
| [calibration/](calibration/) | INA219 offset/gain calibration: Pico firmware, guided Python tool, data |
| [firmware/](firmware/) | PlatformIO projects for the Pico (sensor bring-up checks; station firmware to come) |
| [results/](results/) | Measured data, analysis and plots (to come) |
| [media/](media/) | Photos and video links (to come) |

## Hardware
Raspberry Pi Pico 2 W · 5× INA219 (two I2C buses) · AHT20 · CN3791 MPPT charger ·
6 V solar panels · LiPo battery. Full bill of materials in the PDR.
