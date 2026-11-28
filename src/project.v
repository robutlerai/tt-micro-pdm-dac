/*
 * Copyright (c) 2026 Robutler
 * SPDX-License-Identifier: Apache-2.0
 *
 * First-order sigma-delta (pulse-density) DAC micro tile.
 *
 * Every 256 clocks (one frame) the 8-bit value on ui_in is latched into X, and uo_out[1] pulses high for one
 * clock (the strobe). Each clock, an 8-bit accumulator adds X; its carry is the pulse-density output on
 * uo_out[0], whose average is X / 256 of VDD. An external RC low-pass filter on uo_out[0] turns it into an
 * analog voltage. uo_out[2] gives the same value as plain PWM (high for the first X clocks of each frame) for
 * comparison, and uo_out[3] is the inverse of the PDM output. docs/info.md has the filter values.
 */

`default_nettype none

module tt_um_robutler_pdm_dac (
    input  wire [7:0] ui_in,   // Dedicated inputs
    output wire [7:0] uo_out,  // Dedicated outputs
    input  wire       clk,     // clock
    input  wire       rst_n    // reset_n - low to reset
);

  reg [7:0] x;       // latched input value
  reg [7:0] acc;     // sigma-delta accumulator
  reg [7:0] frame;   // position in the 256-clock frame
  reg       pdm;
  reg       pwm;
  reg       strobe;

  wire [8:0] sum = {1'b0, acc} + {1'b0, x};

  always @(posedge clk) begin
    if (!rst_n) begin
      x      <= 8'd0;
      acc    <= 8'd0;
      frame  <= 8'd0;
      pdm    <= 1'b0;
      pwm    <= 1'b0;
      strobe <= 1'b0;
    end else begin
      frame  <= frame + 8'd1;
      strobe <= (frame == 8'hFF);
      if (frame == 8'hFF) x <= ui_in;
      acc    <= sum[7:0];
      pdm    <= sum[8];
      pwm    <= (frame < x);
    end
  end

  assign uo_out = {4'b0000, ~pdm, pwm, strobe, pdm};

endmodule
