`timescale 1ns/1ps
module tb_button_irq;
 import or_bo_axi_pkg::*;
 logic clk=0,reset_n=0,button_n=1;always #5 clk=~clk;
 logic [5:0] legacy_irq=0;
 al_req_t q[2];al_rsp_t p[2];wire sensor_enable,m_irq,s_irq;
 status_plic_top dut(.clk,.reset_n,.button_n,.legacy_irq,.status_req(q[0]),.plic_req(q[1]),.status_rsp(p[0]),.plic_rsp(p[1]),.sensor_enable,.m_irq,.s_irq);
 int checks=0;
 task automatic read_reg(int dev,logic[31:0] address,logic[31:0] expected,logic[1:0] response=OKAY);
  @(negedge clk);q[dev].araddr=address;q[dev].arvalid=1;
  do @(posedge clk);while(!p[dev].arready);
  @(negedge clk);q[dev].arvalid=0;
  while(!p[dev].rvalid)@(negedge clk);
  repeat(3)begin
   assert(p[dev].rvalid && p[dev].rdata==expected && p[dev].rresp==response)else $fatal(1,"read dev=%0d address=%h got=%h expected=%h resp=%h",dev,address,p[dev].rdata,expected,p[dev].rresp);
   @(negedge clk);
  end
  q[dev].rready=1;@(negedge clk);q[dev].rready=0;checks++;
 endtask
 task automatic write_reg(int dev,logic[31:0] address,logic[31:0] value,logic[3:0] mask=15,logic[1:0] response=OKAY,int skew=0);
  @(negedge clk);q[dev].awaddr=address;q[dev].awvalid=1;
  if(!skew)begin q[dev].wdata=value;q[dev].wstrb=mask;q[dev].wvalid=1;end
  do @(posedge clk);while(!p[dev].awready);
  @(negedge clk);q[dev].awvalid=0;
  if(skew)begin repeat(skew)@(negedge clk);q[dev].wdata=value;q[dev].wstrb=mask;q[dev].wvalid=1;@(negedge clk);end
  q[dev].wvalid=0;
  while(!p[dev].bvalid)@(negedge clk);
  repeat(3)begin assert(p[dev].bvalid&&p[dev].bresp==response)else $fatal(1,"write response address=%h",address);@(negedge clk);end
  q[dev].bready=1;@(negedge clk);q[dev].bready=0;checks++;
 endtask
 task automatic settle(input logic released);@(negedge clk);button_n=released;repeat(6)@(negedge clk);endtask
 initial begin
  q[0]='0;q[1]='0;repeat(5)@(negedge clk);reset_n=1;repeat(5)@(negedge clk);
  read_reg(0,8,32'h41584931);read_reg(0,4,1);read_reg(0,12,0);read_reg(0,20,0);read_reg(0,24,0);
  write_reg(0,0,1,1,OKAY,3);assert(sensor_enable);read_reg(0,0,1);
  legacy_irq[5:4]=3;repeat(3)@(negedge clk);legacy_irq=0;read_reg(0,16,3);write_reg(0,16,1);read_reg(0,16,2);
  settle(0);read_reg(0,12,1);read_reg(0,20,1);assert(!dut.button_irq);checks++;
  write_reg(0,24,1,2);read_reg(0,24,0);write_reg(0,24,1);assert(dut.button_irq);checks++;
  write_reg(0,20,1,2);read_reg(0,20,1);write_reg(0,20,1);read_reg(0,20,0);assert(!dut.button_irq);
  repeat(20)@(negedge clk);read_reg(0,20,0); // Holding a key never repeats.
  settle(1);read_reg(0,12,0);read_reg(0,20,0); // Release does not interrupt.
  settle(0);read_reg(0,20,1);settle(1);
  // W1C and a newly synchronized press coincide on the fourth rising edge.
  @(negedge clk);button_n=0;repeat(2)@(negedge clk);
  q[0].awaddr=20;q[0].awvalid=1;q[0].wdata=1;q[0].wstrb=1;q[0].wvalid=1;
  @(negedge clk);q[0].awvalid=0;q[0].wvalid=0;
  assert(dut.status.button_ack&&dut.status.button_edge)else $fatal(1,"W1C/edge collision was not exercised");
  @(negedge clk);assert(dut.status.button_ack==0&&dut.status.button_pending==1)else $fatal(1,"W1C lost simultaneous edge");
  q[0].bready=1;@(negedge clk);q[0].bready=0;checks++;read_reg(0,20,1);
  // Enable and claim source 7 in M context; clear device before completing.
  write_reg(1,'h1c,1);write_reg(1,'h2000,'h80);repeat(4)@(negedge clk);
  assert(m_irq&&!s_irq);checks++;read_reg(1,'h200004,7);read_reg(1,'h200004,0);
  write_reg(0,20,1);write_reg(1,'h200004,7);repeat(6)@(negedge clk);assert(!m_irq);checks++;
  // The existing sources 1..6 and their IDs remain unchanged.
  write_reg(1,'h2000,'h7e);
  for(int id=1;id<=6;id++)begin
   write_reg(1,4*id,1);legacy_irq=6'(1<<(id-1));repeat(5)@(negedge clk);
   read_reg(1,'h200004,32'(id));legacy_irq=0;write_reg(1,'h200004,32'(id));repeat(4)@(negedge clk);assert(!m_irq);checks++;
  end
  // S context can own and complete the same new source.
  write_reg(1,'h2080,'h80);settle(1);settle(0);repeat(5)@(negedge clk);
  assert(s_irq&&!m_irq);checks++;read_reg(1,'h201004,7);write_reg(0,20,1);write_reg(1,'h201004,7);
  repeat(5)@(negedge clk);assert(!s_irq);checks++;
  write_reg(0,12,1,15,SLVERR);write_reg(0,28,1,15,SLVERR);read_reg(0,28,0,SLVERR);
  @(negedge clk);reset_n=0;repeat(5)@(negedge clk);assert(!m_irq&&!s_irq&&!dut.button_irq);button_n=1;reset_n=1;repeat(6)@(negedge clk);
  read_reg(0,20,0);read_reg(0,24,0);read_reg(0,0,0);
  $display("PASS_BUTTON_IRQ_STATUS_PLIC checks=%0d sync W1C-collision held-key byte-mask AXI-backpressure M-S-claim legacy-IDs reset",checks);$finish;
 end
 initial begin #200000;$fatal(1,"test timeout");end
endmodule
