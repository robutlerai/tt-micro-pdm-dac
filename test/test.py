# SPDX-FileCopyrightText: © 2026 Robutler
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())  # 10 MHz
    dut.ui_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1


async def wait_strobe(dut):
    while True:
        await FallingEdge(dut.clk)
        if int(dut.uo_out.value) & 0b10:
            return


async def frame_counts(dut):
    """Count PDM and PWM high clocks over one full frame, starting right after a strobe."""
    pdm = pwm = 0
    for _ in range(256):
        await FallingEdge(dut.clk)
        v = int(dut.uo_out.value)
        pdm += v & 1
        pwm += (v >> 2) & 1
        assert ((v >> 3) & 1) == 1 - (v & 1), "uo_out[3] must be the inverse of uo_out[0]"
        assert v >> 4 == 0
    return pdm, pwm


@cocotb.test()
async def test_density_equals_input(dut):
    await reset(dut)
    for x in (0, 1, 64, 128, 200, 255):
        dut.ui_in.value = x
        await wait_strobe(dut)   # x is latched at this frame boundary
        await wait_strobe(dut)   # measure a whole frame with x in place
        pdm, pwm = await frame_counts(dut)
        dut._log.info(f"x={x}: PDM ones per frame {pdm}, PWM ones per frame {pwm}")
        assert pdm == x
        assert pwm == x


@cocotb.test()
async def test_strobe_period(dut):
    await reset(dut)
    await wait_strobe(dut)
    n = 0
    while True:
        await FallingEdge(dut.clk)
        n += 1
        if int(dut.uo_out.value) & 0b10:
            break
    assert n == 256


@cocotb.test()
async def test_pdm_spreads_pulses(dut):
    """For x = 128 the PDM output alternates every clock, while PWM is one block of 128."""
    await reset(dut)
    dut.ui_in.value = 128
    await wait_strobe(dut)
    await wait_strobe(dut)
    bits = []
    for _ in range(16):
        await FallingEdge(dut.clk)
        bits.append(int(dut.uo_out.value) & 1)
    assert all(bits[i] != bits[i + 1] for i in range(15)), bits


class Model:
    """The tile's registers, clock by clock, from src/project.v."""

    def __init__(self):
        self.x = self.acc = self.frame = self.pdm = self.pwm = self.strobe = 0

    def clock(self, ui):
        s = self.acc + self.x
        self.strobe, self.pwm, self.pdm = int(self.frame == 0xFF), int(self.frame < self.x), s >> 8
        if self.frame == 0xFF:
            self.x = ui
        self.frame, self.acc = (self.frame + 1) & 0xFF, s & 0xFF

    def uo(self):
        return ((1 - self.pdm) << 3) | (self.pwm << 2) | (self.strobe << 1) | self.pdm


@cocotb.test()
async def test_reset_state(dut):
    """In reset every register is 0: uo_out reads 0x08 (only the inverted PDM output high)."""
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())
    dut.ui_in.value = 0x5A
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3)
    await FallingEdge(dut.clk)
    assert int(dut.uo_out.value) == 0x08, f"uo_out in reset {int(dut.uo_out.value):#04x}"


@cocotb.test()
async def test_matches_model(dut):
    """Every output bit, every clock, equals the register model, through value changes in mid-frame."""
    await reset(dut)  # rst_n rises at a falling edge after 5 rising edges in reset
    m = Model()
    seq = [1, 64, 128, 255, 0, 200, 37]
    n = 0
    for i, x in enumerate(seq):
        dut.ui_in.value = x
        for _ in range(600 + 37 * i):  # change X at a different point in each frame
            await FallingEdge(dut.clk)
            if n:
                assert int(dut.uo_out.value) == m.uo(), f"clock {n}: uo_out {int(dut.uo_out.value):#04x}, model {m.uo():#04x}"
            m.clock(x)
            n += 1
    dut._log.info(f"{n} clocks equal to the model")


@cocotb.test()
async def test_transfer_all_codes(dut):
    """Ones per 256-clock frame equal X for every X from 0 to 255, on PDM and on PWM."""
    await reset(dut)
    bad = []
    for x in range(256):
        dut.ui_in.value = x
        await wait_strobe(dut)
        await wait_strobe(dut)
        pdm, pwm = await frame_counts(dut)
        if pdm != x or pwm != x:
            bad.append((x, pdm, pwm))
    assert not bad, f"codes off: {bad[:8]}"
