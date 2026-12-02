`timescale 1ns/1ps
module tb_buttons;
    import or_bo_axi_pkg::*;
    logic clk=0,reset_n=0;always #5 clk=~clk;
    logic [4:0] buttons_n=5'b11111;
    ax_req_t cpu_req,dma_req,masters[7],memory;ax_rsp_t replies[7],memory_reply;
    assign masters[0]=cpu_req;assign masters[1]=dma_req;
    for(genvar m=2;m<7;m++)assign masters[m]='0;
    al_req_t lite[LITE_PORTS];al_rsp_t lite_rsp[LITE_PORTS];
    wire m_irq,s_irq,button_irq;logic [5:0] old_irqs=0;
    wire snoop_valid;wire [31:0] snoop_address;
    int checks=0,collisions=0,press_edges=0,cycles=0;
    or_bo_axi_fabric #(.MASTERS(7)) fabric(.clk,.reset_n,.masters,.replies,.memory,.memory_reply,.lite,.lite_reply(lite_rsp),
        .lock_request(1'b0),.lock_grant(),.snoop_valid,.snoop_address,.snoop_ready(1'b1),.active_master(),.busy());
    gen3_axi_buttons #(.DEBOUNCE_CYCLES(8)) buttons(.clk,.reset_n,.buttons_n,.req(lite[12]),.rsp(lite_rsp[12]),.irq(button_irq));
    or_storage_plic #(.SOURCES(7)) plic(.clk,.reset_n,.sources({button_irq,old_irqs}),.req(lite[9]),.rsp(lite_rsp[9]),.m_irq,.s_irq);
    for(genvar n=0;n<LITE_PORTS;n++)if(n!=9&&n!=12)
        axi_lite_test_slave #(n) unused_device(.clk,.reset_n,.req(lite[n]),.rsp(lite_rsp[n]));
    axi_ram_model #(.WORDS(256)) ram(.clk,.reset_n,.req(memory),.rsp(memory_reply));
    always @(posedge clk)begin
        cycles<=cycles+1;if(cycles>60000)$fatal(1,"Button test timeout");
        if(reset_n && buttons.pressed[0])press_edges++;
        if(reset_n && buttons.pressed[0] && buttons.commit && buttons.offset==6'h10 && buttons.write_data[0])begin
            collisions++;#1;assert(buttons.press_pending[0])else $fatal(1,"New press lost during W1C");
        end
    end
    task automatic set_request(input int master,input ax_req_t q);if(master==0)cpu_req=q;else dma_req=q;endtask
    task automatic write_word(input logic[63:0]a,input logic[31:0]data,input logic[3:0]strb=15,input logic[1:0]expected=OKAY,input int master=0);
        ax_req_t q;bit ah=0,wh=0;int age=0;q='0;q.aw.addr=a;q.aw.size=2;q.aw.burst=1;q.aw.id=1;q.w.data=data;q.w.strb=strb;q.w.last=1;
        @(negedge clk);
        while(!ah||!wh)begin
            q.awvalid=!ah&&age>=2;q.wvalid=!wh;set_request(master,q);
            @(posedge clk);if(q.awvalid&&replies[master].awready)ah=1;if(q.wvalid&&replies[master].wready)wh=1;
            @(negedge clk);age++;
        end
        q.awvalid=0;q.wvalid=0;set_request(master,q);
        wait(replies[master].bvalid);repeat(3)begin @(negedge clk);assert(replies[master].bvalid&&replies[master].b.resp==expected)else $fatal(1,"Unstable B %h",a);end
        q.bready=1;set_request(master,q);@(posedge clk);assert(replies[master].b.resp==expected)else $fatal(1,"B error %h",a);
        @(negedge clk);set_request(master,'0);checks++;
    endtask
    task automatic read_word(input logic[63:0]a,output logic[31:0]data,input logic[1:0]expected=OKAY,input int master=0);
        ax_req_t q;q='0;q.ar.addr=a;q.ar.size=2;q.ar.burst=1;q.ar.id=1;q.ar.user=15;q.arvalid=1;
        @(negedge clk);set_request(master,q);
        do @(posedge clk);while(!replies[master].arready);
        @(negedge clk);q.arvalid=0;set_request(master,q);wait(replies[master].rvalid);data=replies[master].r.data;
        repeat(4)begin @(negedge clk);assert(replies[master].rvalid&&replies[master].r.data==data&&replies[master].r.resp==expected)else $fatal(1,"Unstable R %h",a);end
        q.rready=1;set_request(master,q);@(posedge clk);assert(replies[master].r.last&&replies[master].r.id==1)else $fatal(1,"R framing");
        @(negedge clk);set_request(master,'0);checks++;
    endtask
    task automatic expect_word(input logic[63:0]a,input logic[31:0]expected);
        logic[31:0]got;read_word(a,got);assert(got==expected)else $fatal(1,"Read %h = %h expected %h",a,got,expected);
    endtask
    task automatic settle();repeat(16)@(negedge clk);endtask
    initial begin
        logic [31:0] value;int before_edges;
        cpu_req='0;dma_req='0;repeat(25)@(negedge clk);reset_n=1;settle();
        expect_word('h1000c000,'h42544e31);expect_word('h1000c004,5);expect_word('h1000c020,8);expect_word('h1000c024,100000000);
        expect_word('h1000c008,0);expect_word('h1000c00c,0);expect_word('h1000c010,0);assert(!button_irq&&!s_irq&&!m_irq);
        // Asynchronous pulse shorter than the filter cannot become a press.
        #2;buttons_n[0]=0;repeat(2)@(negedge clk);#1;buttons_n[0]=1;settle();expect_word('h1000c010,0);
        #3;buttons_n[0]=0;settle();expect_word('h1000c00c,1);expect_word('h1000c010,1);assert(!button_irq);
        before_edges=press_edges;settle();assert(press_edges==before_edges)else $fatal(1,"Held button repeated press");
        write_word('h1000c018,1);assert(button_irq);
        write_word('h0c00001c,1);write_word('h0c002080,128);repeat(4)@(negedge clk);assert(s_irq&&!m_irq);
        expect_word('h0c201004,7);assert(!s_irq);
        write_word('h1000c010,1,2);expect_word('h1000c010,1); // wrong byte lane
        write_word('h1000c010,1);expect_word('h1000c00c,1);assert(!button_irq);
        write_word('h0c201004,7);settle();assert(!s_irq);
        buttons_n[0]=1;settle();expect_word('h1000c014,1);assert(!button_irq);
        write_word('h1000c01c,1);assert(button_irq);expect_word('h0c201004,7);
        write_word('h1000c014,1);write_word('h0c201004,7);settle();assert(!s_irq);
        buttons_n=0;settle();expect_word('h1000c00c,31);expect_word('h1000c010,31);
        write_word('h1000c010,5);expect_word('h1000c010,26);write_word('h1000c010,31);
        buttons_n=31;settle();expect_word('h1000c014,31);write_word('h1000c014,31);
        write_word('h1000c000,0,15,SLVERR);read_word('h1000c028,value,DECERR);read_word('h1000c002,value,DECERR);
        read_word(64'h11000c000,value,DECERR);read_word('h1000c000,value,DECERR,1);write_word('h1000c018,31,15,DECERR,1);
        write_word('h80000000,'h12345678);expect_word('h80000000,'h12345678);
        // Old source 1 and new source 7 retain their IDs and priority rules.
        write_word('h1000c018,0);write_word('h1000c01c,0);write_word('h0c000004,1);write_word('h0c002080,130);
        old_irqs[0]=1;settle();expect_word('h0c201004,1);old_irqs[0]=0;write_word('h0c201004,1);
        // Vary phase and keep acknowledging while presses arrive. Require an
        // actual simultaneous W1C/new-edge event, rather than forcing RTL state.
        fork
            begin for(int n=0;n<150;n++)begin #2;buttons_n[0]=~buttons_n[0];repeat(13+n%7)@(negedge clk);end buttons_n[0]=1;end
            begin repeat(250)write_word('h1000c010,1);end
        join
        settle();assert(collisions>0)else $fatal(1,"No W1C/edge collision exercised");
        // Reset during an accepted AW with no W; all masks/events/queues reset.
        @(negedge clk);cpu_req='0;cpu_req.aw.addr='h1000c018;cpu_req.aw.size=2;cpu_req.awvalid=1;
        do @(posedge clk);while(!replies[0].awready);
        @(negedge clk);reset_n=0;cpu_req='0;buttons_n=31;repeat(6)@(negedge clk);reset_n=1;settle();
        expect_word('h1000c000,'h42544e31);expect_word('h1000c018,0);expect_word('h1000c010,0);expect_word('h1000c014,0);assert(!button_irq);
        $display("PASS_BUTTON_SOC checks=%0d edge_ack_collisions=%0d press_edges=%0d",checks,collisions,press_edges);$finish;
    end
endmodule
