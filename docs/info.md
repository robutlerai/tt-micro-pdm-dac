## How it works

This micro tile is a first-order sigma-delta modulator: it turns an 8-bit number into a 1-bit stream whose density of ones is proportional to that number. With an RC low-pass filter, the stream becomes an analog voltage, so the tile works as a simple DAC (digital-to-analog converter).

The tile counts clocks in frames of 256. At the end of each frame it latches the 8-bit value X from `ui_in` and pulses `STROBE` (uo[1]) high for one clock. On every clock, an 8-bit accumulator adds X, and the carry out is the PDM (pulse-density modulation) output on uo[0]. Over any 256 consecutive clocks there are exactly X ones, so the average output level is X / 256 of the output high level. Compared with PWM (pulse-width modulation), the ones are spread as evenly as possible, so the ripple after filtering is much smaller. For comparison, uo[2] carries the same value as PWM: high for the first X clocks of each frame. uo[3] is the inverse of uo[0].

| Pin | Signal |
|---|---|
| ui[7:0] | X, the value to convert (latched once per frame) |
| uo[0] | PDM output |
| uo[1] | STROBE: one clock high per 256-clock frame |
| uo[2] | PWM output of the same value |
| uo[3] | inverted PDM output |

## How to test

1. Run the clock at 10 MHz (anything up to about 50 MHz works). Hold `rst_n` low for a few clocks, then release it.
2. Set `ui_in` to a value X. It takes effect at the next `STROBE` pulse, at most 256 clocks later.
3. Count the clocks with uo[0] high between two `STROBE` pulses: the count equals X. uo[2] has the same count, all in one block at the start of the frame.
4. **As a DAC.** Connect a resistor from uo[0] to a capacitor to ground, and measure the capacitor voltage with a high-impedance meter. It settles at about V_OH x X / 256, where V_OH is the output high level of the pin (3.3 V on the Tiny Tapeout demo board).

**Filter values** (at a 10 MHz clock):

| R | C | Corner frequency | Worst-case ripple | Use |
|---|---|---|---|---|
| 10 kOhm | 100 nF | 160 Hz | about 0.3 mV | steady DC levels |
| 10 kOhm | 10 nF | 1.6 kHz | about 3 mV | slowly changing signals |

The worst case is X = 1 or X = 255: one pulse per frame, 25.6 us apart at 10 MHz. Values near X = 128 toggle every clock and give almost no ripple. Feed the PWM output (uo[2]) through the same filter to compare: with the same components, its ripple is many times larger.

## External hardware

One resistor and one capacitor (values above), and a voltmeter or oscilloscope. A second RC on uo[2] is optional, for the PWM comparison.

## Results

Designed on Robutler (https://robutler.ai). The layout is made by Tiny Tapeout's standard flow (LibreLane 3.0.14, sky130A,
sky130_fd_sc_hd cells).

| Check | Result |
|---|---|
| cocotb tests, RTL | 3 of 3 pass (ones per 256-clock frame equal X for X = 0, 1, 64, 128, 200, 255 on PDM and PWM; strobe period 256; PDM alternates every clock at X = 128) |
| cocotb tests, gate-level netlist after layout | 3 of 3 pass |
| Tiny Tapeout precheck (GitHub action) | pass |
| Magic DRC / LVS / antenna | 0 / 0 / 0 errors |
| Setup slack, 20 ns clock constraint | +12.38 ns worst (ss, 100 C, 1.60 V); +13.98 ns (tt, 25 C, 1.80 V); +14.69 ns (ff, -40 C, 1.95 V) |
| Hold slack | +0.107 ns worst (ff, -40 C, 1.95 V); +0.31 ns (tt, 25 C, 1.80 V); +0.83 ns (ss, 100 C, 1.60 V) |

| Area | Value |
|---|---|
| Die (micro tile) | 70.38 x 51.68 um (3,637 um2), core 2,999 um2 |
| Standard cells | 209 placed, 1,864 um2, 62.2 % of the core |
| Flip-flops | 27 (8 value, 8 accumulator, 8 frame counter, PDM, PWM, strobe) |

The filter ripple figures in "How to test" are calculated from the pulse spacing at a 10 MHz clock, not measured.

## Figures

![pdm block diagram](images/pdm-block-diagram.svg)

*Block diagram, drawn from src/project.v.*

![pdm gate level schematic](images/pdm-gate-level-schematic.svg)

*Gate-level schematic generated from src/project.v with yosys (generic gates) and netlistsvg. The layout uses sky130 standard cells; this view shows the same logic.*

![pdm vs pwm waveform](images/pdm-vs-pwm-waveform.svg)

*PDM (uo[0]) and PWM (uo[2]) for X = 1, 64, 128 and 255, two 256-clock frames each. Gate-level netlist after layout, functional simulation (Icarus Verilog, sky130 functional cell models), 10 MHz clock.*

![pdm rc ripple](images/pdm-rc-ripple.svg)

*Ripple after a 10 kOhm, 10 nF low-pass filter, computed exactly (discrete RC solution in 100 ns steps) on the bitstreams of the same gate-level run, with the pin taken as an ideal 0 V / 3.3 V source and the filter settled. Peak-to-peak ripple for X = 1, 64, 128, 255: PDM 3.29, 2.48, 1.65, 3.29 mV; PWM 3.29, 158.3, 211.0, 3.29 mV.*

![pdm transfer](images/pdm-transfer.svg)

*Average output for every X from 0 to 255 (the third 256-clock frame at each value, same gate-level run, 3.3 V high level). It equals 3.3 V x X / 256 for every code: each frame holds exactly X ones.*

![pdm layout](images/pdm-layout.png)

*Layout of the micro tile (70.38 x 51.68 um), rendered by Tiny Tapeout's flow (LibreLane 3.0.14) on a local run of the same sources.*
