module status_plic_top(
 input wire clk,reset_n,button_n,input wire [5:0] legacy_irq,
 input or_bo_axi_pkg::al_req_t status_req,plic_req,
 output or_bo_axi_pkg::al_rsp_t status_rsp,plic_rsp,
 output wire sensor_enable,m_irq,s_irq
);
 wire button_irq;
 gen3_bosio_status status(.clk,.reset_n,.req(status_req),.rsp(status_rsp),.sensor_enable,
   .sensor_ready(1'b1),.sensor_error(1'b0),.projection_irq(legacy_irq[5:4])
`ifdef BUTTON_NEW
   ,.button_n,.button_irq
`endif
 );
`ifdef BUTTON_NEW
 or_storage_plic #(.SOURCES(7)) plic(.clk,.reset_n,.req(plic_req),.rsp(plic_rsp),.sources({button_irq,legacy_irq}),.m_irq,.s_irq);
`else
 assign button_irq=1'b0;
 or_storage_plic #(.SOURCES(6)) plic(.clk,.reset_n,.req(plic_req),.rsp(plic_rsp),.sources(legacy_irq),.m_irq,.s_irq);
`endif
endmodule
