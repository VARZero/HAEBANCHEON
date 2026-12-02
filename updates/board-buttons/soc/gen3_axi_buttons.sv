// Five independent active-low physical inputs, synchronized into fabric_clk.
// A state change requires DEBOUNCE_CYCLES consecutive differing samples.
module gen3_axi_buttons #(
    parameter int BUTTONS=5,
    parameter int CLOCK_HZ=100_000_000,
    parameter int DEBOUNCE_CYCLES=2_000_000,
    parameter logic [31:0] BASE=32'h1000c000,
    parameter int COUNT_BITS=DEBOUNCE_CYCLES<=1?1:$clog2(DEBOUNCE_CYCLES)
)(
    input wire clk,reset_n,
    input wire [BUTTONS-1:0] buttons_n,
    input or_bo_axi_pkg::al_req_t req,
    output or_bo_axi_pkg::al_rsp_t rsp,
    output wire irq
);
    // Do not infer shift RAM or feed any other logic from the first two stages.
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) logic [BUTTONS-1:0] sync_meta,sync_middle,sync_level;
    always_ff @(posedge clk or negedge reset_n)
        if(!reset_n) begin sync_meta<='1;sync_middle<='1;sync_level<='1;end
        else begin sync_meta<=buttons_n;sync_middle<=sync_meta;sync_level<=sync_middle;end

    logic [BUTTONS-1:0] level,press_pending,release_pending,press_enable,release_enable;
    logic [COUNT_BITS-1:0] count[BUTTONS];
    wire [BUTTONS-1:0] raw_pressed=~sync_level;
    logic [BUTTONS-1:0] pressed,released;
    always_comb begin
        pressed='0;released='0;
        for(int n=0;n<BUTTONS;n++)
            if(raw_pressed[n]!=level[n] && count[n]==COUNT_BITS'(DEBOUNCE_CYCLES-1)) begin
                pressed[n]=raw_pressed[n];released[n]=!raw_pressed[n];
            end
    end
    wire valid,store,error;wire [31:0] address,write_data;wire [3:0] mask;
    logic [31:0] read_data;
    wire [5:0] offset=address[5:0];
    wire writable=offset==6'h10||offset==6'h14||offset==6'h18||offset==6'h1c;
    assign error=address[31:6]!=BASE[31:6]||address[1:0]!=0||offset>6'h24||(store&&!writable);
    gen3_axil_regs bus(.clk,.reset_n,.req,.rsp,.valid,.store,.address,.write_data,.mask,.ready(1'b1),.error,.read_data);
    wire commit=valid && store && !error && mask[0];
    wire [BUTTONS-1:0] clear_press=(commit && offset==6'h10) ? write_data[BUTTONS-1:0] : '0;
    wire [BUTTONS-1:0] clear_release=(commit && offset==6'h14) ? write_data[BUTTONS-1:0] : '0;
    assign irq=|(press_pending & press_enable)|||(release_pending & release_enable);
    always_comb begin
        read_data=0;
        case(offset)
            6'h00:read_data=32'h42544e31; // BTN1, ABI version 1
            6'h04:read_data=32'(BUTTONS);
            6'h08:read_data=32'(raw_pressed);
            6'h0c:read_data=32'(level);
            6'h10:read_data=32'(press_pending);
            6'h14:read_data=32'(release_pending);
            6'h18:read_data=32'(press_enable);
            6'h1c:read_data=32'(release_enable);
            6'h20:read_data=32'(DEBOUNCE_CYCLES);
            6'h24:read_data=32'(CLOCK_HZ);
            default:;
        endcase
    end
    always_ff @(posedge clk) begin
        if(!reset_n) begin
            level<=0;press_pending<=0;release_pending<=0;press_enable<=0;release_enable<=0;
            for(int n=0;n<BUTTONS;n++)count[n]<=0;
        end else begin
            for(int n=0;n<BUTTONS;n++)
                if(raw_pressed[n]==level[n])count[n]<=0;
                else if(pressed[n]||released[n])begin level[n]<=raw_pressed[n];count[n]<=0;end
                else count[n]<=count[n]+1'b1;
            // An edge on the same clock as W1C wins over the acknowledgement.
            press_pending<=(press_pending & ~clear_press)|pressed;
            release_pending<=(release_pending & ~clear_release)|released;
            if(commit && offset==6'h18)press_enable<=write_data[BUTTONS-1:0];
            if(commit && offset==6'h1c)release_enable<=write_data[BUTTONS-1:0];
        end
    end
    initial begin
        assert(BUTTONS>=1 && BUTTONS<=8 && DEBOUNCE_CYCLES>=1 && CLOCK_HZ>=1 && BASE[5:0]==0)
            else $fatal(1,"Invalid button peripheral configuration");
    end
endmodule
