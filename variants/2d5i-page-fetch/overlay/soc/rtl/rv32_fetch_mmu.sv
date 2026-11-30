`timescale 1ns/1ps
// Two decoded RV32 instructions; the physical transport remains 96 bits.
// Transport contract: return min(2, words left in this 4 KiB physical page).
// Never concatenate physical pages without translating the next virtual page.
module rv32_fetch_mmu #(
    parameter logic [31:0] PT_BASE=32'h20000, PT_LIMIT=32'h30000
) (
    input logic clk,reset_n,tlb_flush,
    input logic valid,
    output wire ready,
    input logic [1:0] word_mask,
    input logic [31:0] pc,satp,
    input logic [1:0] privilege,
    input logic sum,mxr,
    output wire result_valid,
    input logic result_ready,
    output wire [63:0] instructions,
    output wire [9:0] causes,
    output wire physical_valid,
    input logic physical_ready,
    output wire [31:0] physical_pc,
    input logic physical_response_valid,
    output wire physical_response_ready,
    input logic [95:0] physical_instructions,
    input logic [2:0] physical_fault,
    output wire pt_valid,
    input logic pt_ready,
    output wire [31:0] pt_address,
    input logic pt_response_valid,
    output wire pt_response_ready,
    input logic [31:0] pt_data,
    input logic pt_fault
);
    typedef enum logic [2:0] {IDLE,XLATE,XLATE_WAIT,PHYS_REQ,PHYS_WAIT,DONE,RESTART} state_t;
    state_t state;
    logic [31:0] base,context_satp,pa;
    logic [1:0] context_priv,mask;
    logic context_sum,context_mxr,index,restart_pending;
    logic [63:0] words;
    logic [9:0] faults;

    // A successful execute translation, not a prediction or a cached fault.
    // A conservative 4 KiB tag also works for Sv32 4 MiB superpages.
    logic page_valid;
    logic [19:0] page_vpn,page_ppn;
    logic [31:0] page_satp;
    logic [1:0] page_priv;
    logic page_sum,page_mxr;
    wire page_hit=page_valid && !tlb_flush && page_vpn==pc[31:12] &&
        page_satp==satp && page_priv==privilege && page_sum==sum && page_mxr==mxr;
    wire bare=privilege==3 || !satp[31];
    wire saved_bare=context_priv==3 || !context_satp[31];
    wire [31:0] lane_va=base+{29'b0,index,2'b0};
    wire pair=!index && mask[1] && lane_va[11:0]!=12'hffc;
    wire restart=restart_pending || tlb_flush;
    wire x_ready,x_valid,x_fault;
    wire [4:0] x_cause;
    wire [31:0] x_address;

    assign ready=reset_n && state==IDLE && !tlb_flush;
    assign physical_valid=reset_n && state==PHYS_REQ;
    assign physical_pc=pa;
    assign physical_response_ready=reset_n && state==PHYS_WAIT;
    // SFENCE revokes a held result as well as in-flight translations. The
    // original tagged request is replayed after outstanding responses drain.
    assign result_valid=reset_n && state==DONE && !restart;
    assign instructions=words;
    assign causes=faults;

    rv32_sv32 #(.PT_BASE(PT_BASE),.PT_LIMIT(PT_LIMIT)) walker (
        .clk(clk),.reset_n(reset_n),.flush(tlb_flush),
        .valid(state==XLATE && !restart),.ready(x_ready),
        .virtual_address(lane_va),.satp(context_satp),.privilege(context_priv),
        .access_type(2'd0),.sum(context_sum),.mxr(context_mxr),
        .result_valid(x_valid),.result_ready(state==XLATE_WAIT),
        .physical_address(x_address),.fault(x_fault),.cause(x_cause),
        .request_valid(pt_valid),.request_ready(pt_ready),.request_address(pt_address),
        .response_valid(pt_response_valid),.response_ready(pt_response_ready),
        .response_data(pt_data),.response_fault(pt_fault));

    always_ff @(posedge clk) begin
        if(!reset_n) begin
            state<=IDLE; base<=0; context_satp<=0; pa<=0; context_priv<=3;
            context_sum<=0; context_mxr<=0; index<=0; mask<=0;
            words<=0; faults<=0; restart_pending<=0;
            page_valid<=0; page_vpn<=0; page_ppn<=0; page_satp<=0;
            page_priv<=0; page_sum<=0; page_mxr<=0;
        end else begin
            case(state)
                IDLE: if(valid && ready) begin
                    base<=pc; context_satp<=satp; context_priv<=privilege;
                    context_sum<=sum; context_mxr<=mxr; mask<=word_mask;
                    index<=0; words<=0; faults<=0; restart_pending<=0;
                    if(bare || page_hit) begin
                        pa<=bare?pc:{page_ppn,pc[11:0]}; state<=PHYS_REQ;
                    end else state<=XLATE;
                end
                XLATE: if(restart) state<=RESTART;
                    else if(x_ready) state<=XLATE_WAIT;
                XLATE_WAIT: if(x_valid) begin
                    if(restart) state<=RESTART;
                    else if(x_fault) begin
                        faults[index*5+:5]<=x_cause;
                        if(index || !mask[1]) state<=DONE;
                        else begin index<=1; state<=XLATE; end
                    end else begin
                        page_valid<=1; page_vpn<=lane_va[31:12]; page_ppn<=x_address[31:12];
                        page_satp<=context_satp; page_priv<=context_priv;
                        page_sum<=context_sum; page_mxr<=context_mxr;
                        pa<=x_address; state<=PHYS_REQ;
                    end
                end
                // A stalled physical request is never withdrawn on SFENCE.
                PHYS_REQ: if(physical_ready) state<=PHYS_WAIT;
                PHYS_WAIT: if(physical_response_valid) begin
                    if(restart) state<=RESTART;
                    else begin
                        words[index*32+:32]<=physical_instructions[31:0];
                        faults[index*5+:5]<=physical_fault[0]?5'd1:5'd0;
                        if(pair) begin
                            words[63:32]<=physical_instructions[63:32];
                            faults[9:5]<=physical_fault[1]?5'd1:5'd0;
                        end
                        if(index || !mask[1] || pair) state<=DONE;
                        else begin
                            index<=1;
                            if(saved_bare) begin pa<=base+4; state<=PHYS_REQ; end
                            else state<=XLATE;
                        end
                    end
                end
                DONE: if(restart) state<=RESTART;
                    else if(result_ready) state<=IDLE;
                RESTART: begin
                    index<=0; words<=0; faults<=0; restart_pending<=0;
                    if(saved_bare) begin pa<=base; state<=PHYS_REQ; end
                    else state<=XLATE;
                end
                default: state<=IDLE;
            endcase
            if(tlb_flush) begin
                page_valid<=0;
                if(state!=IDLE) restart_pending<=1;
            end
        end
    end
`ifndef SYNTHESIS
    always @(posedge clk) if(reset_n && valid && ready) begin
        assert(word_mask==2'b01 || word_mask==2'b11) else $fatal(1,"fetch mask must be a nonempty prefix");
        assert(pc[1:0]==0) else $fatal(1,"RV32IMA fetch PC must be word aligned");
    end
`endif
endmodule
