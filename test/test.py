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
