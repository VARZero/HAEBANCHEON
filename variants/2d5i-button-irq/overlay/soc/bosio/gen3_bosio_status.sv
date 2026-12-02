// Existing system/status AXI-Lite endpoint, with one active-low GPI.
// No new fabric port, address window, counter or output GPIO is introduced.
module gen3_bosio_status(
    input wire clk,reset_n,input or_bo_axi_pkg::al_req_t req,output or_bo_axi_pkg::al_rsp_t rsp,
    output logic sensor_enable,input wire sensor_ready,sensor_error,input wire [1:0] projection_irq,
    input wire button_n,output wire button_irq
);
    import or_bo_axi_pkg::*;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) logic button_meta,button_middle,button_level;
    always_ff @(posedge clk or negedge reset_n)
        if(!reset_n)begin button_meta<=1;button_middle<=1;button_level<=1;end
        else begin button_meta<=button_n;button_middle<=button_meta;button_level<=button_middle;end
    wire button_pressed=~button_level;
    logic button_previous,button_pending,button_enable;
    wire button_edge=button_pressed && !button_previous;
    assign button_irq=button_pending && button_enable;
    logic aw_pending,w_pending,bvalid,rvalid;
    logic [4:0] address;logic [31:0] data,rdata;logic [3:0] strb;logic [1:0] bresp,rresp,sticky;
    wire button_ack=aw_pending && w_pending && address==5'h14 && strb[0] && data[0];
    always_comb begin
        rsp='0;rsp.awready=reset_n && !aw_pending && !bvalid;rsp.wready=reset_n && !w_pending && !bvalid;
        rsp.bvalid=bvalid;rsp.bresp=bresp;rsp.arready=reset_n && !rvalid;rsp.rvalid=rvalid;rsp.rdata=rdata;rsp.rresp=rresp;
    end
    always_ff @(posedge clk) begin
        if(!reset_n) begin
            aw_pending<=0;w_pending<=0;bvalid<=0;rvalid<=0;sensor_enable<=0;sticky<=0;
            address<=0;data<=0;strb<=0;bresp<=0;rresp<=0;rdata<=0;
            button_previous<=0;button_pending<=0;button_enable<=0;
        end else begin
            button_previous<=button_pressed;
            // A newly sampled press wins over W1C on the same clock.
            button_pending<=(button_pending && !button_ack)||button_edge;
            sticky<=sticky|projection_irq;
            if(req.awvalid && rsp.awready) begin aw_pending<=1;address<=req.awaddr[4:0];end
            if(req.wvalid && rsp.wready) begin w_pending<=1;data<=req.wdata;strb<=req.wstrb;end
            if(aw_pending && w_pending) begin
                aw_pending<=0;w_pending<=0;bvalid<=1;bresp<=OKAY;
                case(address)
                    0: if(strb[0]) sensor_enable<=data[0];
                    16: if(strb[0]) sticky<=(sticky&~data[1:0])|projection_irq;
                    20: ; // button_pending is acknowledged by button_ack above.
                    24: if(strb[0]) button_enable<=data[0];
                    default:bresp<=SLVERR;
                endcase
            end
            if(bvalid && req.bready) bvalid<=0;
            if(req.arvalid && rsp.arready) begin
                rvalid<=1;rresp<=OKAY;
                case(req.araddr[4:0])
                    0:rdata<={31'b0,sensor_enable};
                    4:rdata<={30'b0,sensor_error,sensor_ready};
                    8:rdata<=32'h41584931;
                    12:rdata<={31'b0,button_pressed};
                    16:rdata<={30'b0,sticky};
                    20:rdata<={31'b0,button_pending};
                    24:rdata<={31'b0,button_enable};
                    default:begin rdata<=0;rresp<=SLVERR;end
                endcase
            end
            if(rvalid && req.rready) rvalid<=0;
        end
    end
endmodule
