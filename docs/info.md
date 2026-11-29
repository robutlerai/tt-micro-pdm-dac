## How it works

This micro tile is a first-order sigma-delta modulator: it turns an 8-bit number into a 1-bit stream whose density of ones is proportional to that number. With an RC low-pass filter, the stream becomes an analog voltage, so the tile works as a simple DAC (digital-to-analog converter).

The tile counts clocks in frames of 256. At the end of each frame it latches the 8-bit value X from `ui_in` and pulses `STROBE` (uo[1]) high for one clock. On every clock, an 8-bit accumulator adds X, and the carry out is the PDM (pulse-density modulation) output on uo[0]. Over any 256 consecutive clocks there are exactly X ones, so the average output level is X / 256 of the output high level. Compared with PWM (pulse-width modulation), the ones are spread as evenly as possible, so the ripple after filtering is much smaller. For comparison, uo[2] carries the same value as PWM: high for the first X clocks of each frame. uo[3] is the inverse of uo[0]. All four outputs come straight from flip-flops.

| Pin | Signal |
|---|---|
| ui[7:0] | X, the value to convert (latched once per frame) |
| uo[0] | PDM output |
| uo[1] | STROBE: one clock high per 256-clock frame |
| uo[2] | PWM output of the same value |
| uo[3] | inverted PDM output |
| uo[7:4] | 0 |

While `rst_n` is low every register is 0, so `uo_out` reads 0x08 (only the inverted PDM output is high). After reset X is 0 until the first `STROBE`, 256 clocks later.

## How to test

### On the demo board, with a meter

1. Select the project and run its clock at 10 MHz from the RP2040 (demo board MicroPython SDK):

   ```python
   tt.reset_project(True)
   tt.clock_project_PWM(10_000_000)
   tt.reset_project(False)
   tt.ui_in.value = 128          # X
   ```

   X takes effect at the next `STROBE`, at most 256 clocks (25.6 us) later.
2. Connect a 10 kOhm resistor from the uo[0] output pin to a 100 nF capacitor to ground, and measure the capacitor voltage with a high-impedance meter (10 MOhm or more). It settles within a few milliseconds (the time constant is 1 ms) at about V_OH x X / 256, where V_OH is the output high level of the pin, 3.3 V on the demo board:

   | X | Expected voltage (V_OH = 3.3 V) |
   |---|---|
   | 0 | 0 V |
   | 16 | 0.206 V |
   | 64 | 0.825 V |
   | 128 | 1.650 V |
   | 192 | 2.475 V |
   | 255 | 3.287 V |

   The steps between codes are 12.9 mV. Measure V_OH itself with X = 255 and scale by it, since the pin's high level under the meter's load is not exactly 3.3 V.
3. Move the same RC to uo[2] (PWM) to compare: the average is the same, the ripple is much larger (see the filter table below and the ripple figure).

### On the demo board, without a meter

Clock the tile by hand and count the ones per frame; the count equals X for every X:

```python
tt.clock_project_stop()
tt.reset_project(True)
for _ in range(3):
    tt.clock_project_once()
tt.reset_project(False)
tt.ui_in.value = 200

def next_strobe():
    while True:
        tt.clock_project_once()
        if int(tt.uo_out.value) & 0b10:
            return

next_strobe()          # X latched here
next_strobe()          # start of a whole frame with X in place
ones = 0
for _ in range(256):
    tt.clock_project_once()
    ones += int(tt.uo_out.value) & 1
print(ones)            # 200
```

### Filter values

At a 10 MHz clock:

| R | C | Corner frequency | Worst-case ripple | Use |
|---|---|---|---|---|
| 10 kOhm | 100 nF | 160 Hz | about 0.3 mV | steady DC levels |
| 10 kOhm | 10 nF | 1.6 kHz | about 3 mV | slowly changing signals |

The worst case is X = 1 or X = 255: one pulse (or one gap) per frame, 25.6 us apart at 10 MHz. Values near X = 128 toggle every clock and give almost no ripple. These ripple figures are calculated from the pulse spacing, not measured.

## External hardware

One resistor and one capacitor (values above), and a voltmeter or oscilloscope. A second RC on uo[2] is optional, for the PWM comparison. Without them, the RP2040 alone can count the pulses.

## Results

Designed with REDA on Robutler (https://robutler.ai): synthesis, floorplan, power grid, placement, clock tree, routing,
extraction, timing, DRC and LVS are REDA's own (sky130A, sky130_fd_sc_hd cells), and the GDS is submitted as it came out of
REDA. Tiny Tapeout's precheck is Tiny Tapeout's own.

| Check | Result |
|---|---|
| cocotb tests, RTL | 6 of 6 pass (reset state; ones per frame equal X for X = 0, 1, 64, 128, 200, 255 and then for every X from 0 to 255, on PDM and PWM; strobe period 256; PDM alternates every clock at X = 128; every output bit on every clock equal to a register model over 4,977 clocks with X changing mid-frame) |
| cocotb tests, gate-level netlist of REDA's layout | 6 of 6 pass, the same tests |
| cocotb tests, gate level with REDA's SDF delays at ss, tt and ff | 6 of 6 pass at each corner |
| Tiny Tapeout precheck (tt-support-tools 21568ef7, local run) | pass, 17 checks, 0 failures, 0 errors; Magic DRC count 0 |
| DRC (REDA) | clean, 436 of 436 rule records evaluated |
| LVS (REDA) | match, certified, 1,320 devices |
| Routing | 168 of 168 nets, top layer met3, antenna clean |
| Timing (REDA), 10 ns clock, ss, tt and ff corners, extracted parasitics with crosstalk | met at all three: worst setup +5.524 ns (ss, inputs 2 ns late), worst hold +0.095 ns (ff) |

Timing was run with REDA's timing engine on the routed netlist and its extracted parasitics with crosstalk, at three
corners of the sky130_fd_sc_hd cells, once with the inputs changing at the clock edge and once with them changing 2 ns
after it. One extraction (the kit's nominal wire resistance and capacitance) serves all three corners; the corner sets the
cells' process, supply and temperature. Setup and hold are met at every corner at 10 ns, without a hold-repair step.

| Corner | Setup slack | Hold slack | Setup, inputs 2 ns late | Hold, inputs 2 ns late |
|---|---|---|---|---|
| ss, 100 C, 1.60 V | +5.610 ns | +0.380 ns | +5.524 ns | +0.529 ns |
| tt, 25 C, 1.80 V | +7.828 ns | +0.194 ns | +7.380 ns | +0.267 ns |
| ff, -40 C, 1.95 V | +8.602 ns | +0.095 ns | +7.602 ns | +0.168 ns |

The gate-level tests were also run with the timed cell models and an SDF that REDA wrote for each corner (cell delays,
setup and hold checks, and the wire delays from the extraction, without crosstalk). Icarus applied all of it except the
wire delays between the pins and the first or last cell (0.7 ps at most) and the edge-specific delay arcs of the 3 xnor2 cells, which
the cell models declare without an edge.

`ui_in` is read once per 256-clock frame, so a value that changes near a frame boundary is taken at that boundary or at
the next one.

| Area | Value |
|---|---|
| Die (micro tile) | 70.38 x 51.68 um (3,637 um2), core 64.86 x 46.24 um (2,999 um2), 17 rows |
| Standard cells | 151 after synthesis (1,160 um2); 443 placed instances with taps, decaps and fill; logic, flops and clock buffers 1,210 um2, 40.3 % of the core |
| Flip-flops | 27 (8 value, 8 accumulator, 8 frame counter, PDM, PWM, strobe) |
| Power grid | met2 VPWR and VGND pairs at each end of the core, four met3 stripes as the power pins |

## Figures

![pdm block diagram](images/pdm-block-diagram.svg)

*Block diagram, drawn from src/project.v.*

![pdm gate level schematic](images/pdm-gate-level-schematic.svg)

*Gate-level schematic generated from src/project.v with yosys (generic gates) and netlistsvg. The layout uses sky130 standard cells; this view shows the same logic.*

![pdm vs pwm waveform](images/pdm-vs-pwm-waveform.svg)

*PDM (uo[0]) and PWM (uo[2]) for X = 1, 64, 128 and 255, two 256-clock frames each, 10 MHz clock. The bitstreams are the tile's exact outputs: the gate-level test checks REDA's netlist against the same register model clock by clock.*

![pdm rc ripple](images/pdm-rc-ripple.svg)

*Ripple after a 10 kOhm, 10 nF low-pass filter, computed exactly (discrete RC solution in 100 ns steps) on the same bitstreams, with the pin taken as an ideal 0 V / 3.3 V source and the filter settled. Peak-to-peak ripple for X = 1, 64, 128, 255: PDM 3.29, 2.48, 1.65, 3.29 mV; PWM 3.29, 158.3, 211.0, 3.29 mV.*

![pdm transfer](images/pdm-transfer.svg)

*Average output for every X from 0 to 255 (one 256-clock frame at each value, 3.3 V high level). It equals 3.3 V x X / 256 for every code: each frame holds exactly X ones, which the gate-level test checks for all 256 codes.*

![pdm layout](images/pdm-layout.png)

*Layout of the micro tile (70.38 x 51.68 um) as REDA made it, in REDA's layout view.*
