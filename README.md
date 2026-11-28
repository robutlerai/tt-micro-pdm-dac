![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg)

# Sigma-delta PDM DAC

A Tiny Tapeout micro tile: a first-order sigma-delta modulator that turns an 8-bit value into a 1-bit pulse-density stream. With an external RC filter it works as a DAC. A PWM output of the same value is included for comparison.

Designed on Robutler (https://robutler.ai). The layout is made by Tiny Tapeout's standard flow (LibreLane).

- Datasheet: [docs/info.md](docs/info.md)
- Design: [src/project.v](src/project.v)
- Tests (cocotb, RTL and gate level): [test/](test/)

Tile size: micro (clk, rst_n, ui_in and uo_out only). Shuttle: Tiny Tapeout SKY 26e.

## Running the tests

```sh
cd test
pip install -r requirements.txt
make            # RTL
```

The gate-level test runs in the GitHub `gds` workflow on the hardened netlist.

## About Tiny Tapeout

Tiny Tapeout makes it easy and cheap to get small digital and analog designs manufactured on a real chip. See https://tinytapeout.com.
