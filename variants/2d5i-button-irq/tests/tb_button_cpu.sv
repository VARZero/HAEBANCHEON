`timescale 1ns/1ps
module tb_button_cpu;
    import or_bo_axi_pkg::*;
    logic clk=0,reset_n=0;always #5 clk=~clk;
    wire bus_reset,iv,ir,irv,irr,dv,dr,ds,drv,drr,df;
    wire [31:0] ia,da,dw,dd;wire [95:0] id;wire [2:0] if_faults;wire [3:0] dm;
    wire trap,trap_interrupt,m_irq,cache_flush;wire [31:0] trap_pc;wire[4:0]cause;
    gen3_soc cpu(.clk,.reset_n,.external_m_irq(m_irq),.external_s_irq(1'b0),.uart_rx_pin(1'b1),.uart_tx_pin(),
        .ram_sync_reset_n(bus_reset),.ram_icache_flush(cache_flush),.atomic_lock(),.atomic_grant(1'b1),.reservation_invalidate(1'b0),.reservation_address(32'b0),
        .ram_if_valid(iv),.ram_if_ready(ir),.ram_if_address(ia),.ram_if_response_valid(irv),.ram_if_response_ready(irr),.ram_if_data(id),.ram_if_fault(if_faults),
        .ram_valid(dv),.ram_ready(dr),.ram_store(ds),.ram_address(da),.ram_write_data(dw),.ram_mask(dm),.ram_response_valid(drv),.ram_response_ready(drr),.ram_read_data(dd),.ram_fault(df),
        .trap,.trap_interrupt,.trap_pc,.trap_cause(cause),.trap_value(),.retire(),.retire_pc());
    ax_req_t request,masters[7],memory;ax_rsp_t response,replies[7],memory_reply;
    al_req_t lite[LITE_PORTS];al_rsp_t lite_rsp[LITE_PORTS];wire button_irq;
    assign masters[0]=request;assign response=replies[0];for(genvar m=1;m<7;m++)assign masters[m]='0;
`ifdef BUTTON_TEST_L1
    or_l1_cpu #(.CACHE_SET_BITS(8),.FETCH_WORDS(2),.PAGE_LIMIT(1)) bridge(.clk,.reset_n(bus_reset),.icache_flush(cache_flush),.invalidate(1'b0),.invalidate_address(32'b0),
        .if_valid(iv),.if_ready(ir),.if_address(ia),.if_response_valid(irv),.if_response_ready(irr),.if_data(id),.if_fault(if_faults),
        .data_valid(dv),.data_ready(dr),.data_store(ds),.data_address(da),.data_write(dw),.data_mask(dm),.data_response_valid(drv),.data_response_ready(drr),.data_read(dd),.data_fault(df),.req(request),.rsp(response));
    int mmio_reads=0,mmio_writes=0,line_fills=0;
    always @(posedge clk)if(bus_reset)begin
        if(request.arvalid && response.arready)begin
            if(request.ar.addr>=64'h10004000 && request.ar.addr<64'h10004020)begin
                assert(request.ar.len==0)else $fatal(1,"Button MMIO must remain an uncached single-beat read");
                mmio_reads<=mmio_reads+1;
            end
            if(request.ar.addr>=64'h80000000 && request.ar.addr<64'h80001000 && request.ar.len==7)line_fills<=line_fills+1;
        end
        if(request.awvalid && response.awready && request.aw.addr>=64'h10004000 && request.aw.addr<64'h10004020)begin
            assert(request.aw.len==0)else $fatal(1,"Button MMIO must remain a single-beat write");
            mmio_writes<=mmio_writes+1;
        end
    end
`else
    or_bo_cpu_axi bridge(.clk,.reset_n(bus_reset),.if_valid(iv),.if_ready(ir),.if_address(ia),.if_response_valid(irv),.if_response_ready(irr),.if_data(id),.if_fault(if_faults),
        .data_valid(dv),.data_ready(dr),.data_store(ds),.data_address(da),.data_write(dw),.data_mask(dm),.data_response_valid(drv),.data_response_ready(drr),.data_read(dd),.data_fault(df),.data_cause(),.req(request),.rsp(response));
`endif
    or_bo_axi_fabric #(.MASTERS(7)) fabric(.clk,.reset_n(bus_reset),.masters,.replies,.memory,.memory_reply,.lite,.lite_reply(lite_rsp),
        .lock_request(1'b0),.lock_grant(),.snoop_valid(),.snoop_address(),.snoop_ready(1'b1),.active_master(),.busy());
    gen3_bosio_status buttons(.clk,.reset_n(bus_reset),.button_n(1'b0),.req(lite[0]),.rsp(lite_rsp[0]),.button_irq,.sensor_enable(),.sensor_ready(1'b1),.sensor_error(1'b0),.projection_irq(2'b0));
    or_storage_plic #(.SOURCES(7)) plic(.clk,.reset_n(bus_reset),.sources({button_irq,6'b0}),.req(lite[9]),.rsp(lite_rsp[9]),.m_irq,.s_irq());
    for(genvar n=0;n<LITE_PORTS;n++)if(n!=9&&n!=0)axi_lite_test_slave #(n) endpoint(.clk,.reset_n(bus_reset),.req(lite[n]),.rsp(lite_rsp[n]));
    axi_ram_model #(.WORDS(1024)) ram(.clk,.reset_n(bus_reset),.req(memory),.rsp(memory_reply));
    int cycles=0,interrupts=0;
    initial begin repeat(25)@(negedge clk);reset_n=1;end
    always @(posedge clk)if(reset_n)begin
        cycles<=cycles+1;assert(cycles<100000)else $fatal(1,"CPU button probe timeout");
        if(trap)begin assert(trap_interrupt&&cause==11)else $fatal(1,"Unexpected CPU trap pc=%h cause=%d interrupt=%d",trap_pc,cause,trap_interrupt);interrupts<=interrupts+1;end
        if(ram.mem[960]!=0)begin
            assert(interrupts==1 && ram.mem[961]==1 && ram.mem[960]==32'h600d600d)else $fatal(1,"CPU register/PLIC checks failed");
`ifdef BUTTON_TEST_L1
            assert(mmio_reads>=6 && mmio_writes>=2 && line_fills>0)else $fatal(1,"Missing CPU/L1/MMIO coverage");
            $display("PASS_BUTTON_IRQ_RV32_L1_CPU cycles=%0d physical_mmio=10004000 claim_id=7 machine_interrupt=1 held_key=1 mmio_reads=%0d mmio_writes=%0d line_fills=%0d",cycles,mmio_reads,mmio_writes,line_fills);
`else
            $display("PASS_BUTTON_IRQ_RV32_CPU cycles=%0d physical_mmio=10004000 claim_id=7 machine_interrupt=1 held_key=1",cycles);
`endif
            $finish;
        end
    end
endmodule
