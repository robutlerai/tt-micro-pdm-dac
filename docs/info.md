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
