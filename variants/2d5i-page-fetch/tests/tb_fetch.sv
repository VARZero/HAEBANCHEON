`timescale 1ns/1ps
module tb_fetch (
    input logic clk,reset_n,tlb_flush,valid,result_ready,
    input logic [1:0] word_mask,privilege,
    input logic [31:0] pc,satp,
    input logic sum,mxr,
    output wire ready,result_valid,
    output wire [95:0] instructions,
    output wire [14:0] causes,
    output wire physical_valid,physical_response_ready,
    output wire [31:0] physical_pc,
    input logic physical_ready,physical_response_valid,
    input logic [95:0] physical_instructions,
    input logic [2:0] physical_fault,
    output wire pt_valid,pt_response_ready,
    output wire [31:0] pt_address,
    input logic pt_ready,pt_response_valid,
    input logic [31:0] pt_data,
    input logic pt_fault,
    output wire lookup,
    output wire [2:0] debug_state
);
`ifdef REFERENCE
    rv32_fetch_mmu #(.PT_BASE(32'h80000000),.PT_LIMIT(32'h80010000)) dut (.*);
    assign debug_state=0;
`else
    wire [63:0] words;
    wire [9:0] faults;
    rv32_fetch_mmu #(.PT_BASE(32'h80000000),.PT_LIMIT(32'h80010000)) dut (
        .instructions(words),.causes(faults),.*);
    assign instructions={32'b0,words};
    assign causes={5'b0,faults};
    assign debug_state=3'(dut.state);
`endif
    assign lookup=dut.walker.valid && dut.walker.ready;
endmodule
