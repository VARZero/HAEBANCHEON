"""Run the pinned L1 regression with both original and page-limited fetches."""
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get('BUILD_ROOT', '/var/tmp/oryukdo-2d5i'))
PROJECT = BUILD / 'project'
RESULTS = BUILD / 'results'


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    source = (PROJECT / 'soc/tests/tb_l1.sv').read_text()
    for candidate in (False, True):
        name = 'l1-page' if candidate else 'l1-default'
        text = source
        if candidate:
            text = text.replace('or_l1_cpu #(', 'or_l1_cpu #(.FETCH_WORDS(2),.PAGE_LIMIT(1),')
            old = 'for(int i=0;i<3;i++)assert(!if_fault[i] && if_data[32*i+:32]==ram.mem[((addr-32\'h80000000)>>2)+i])else $fatal(1,"fetch mismatch %x",addr);'
            new = '''for(int i=0;i<3;i++)begin
   if(i<((addr[11:0]==12'hffc)?1:2))begin
    assert(!if_fault[i] && if_data[32*i+:32]==ram.mem[((addr-32'h80000000)>>2)+i])else $fatal(1,"fetch mismatch %x lane %0d",addr,i);
   end else assert(if_fault[i] && if_data[32*i+:32]==0)else $fatal(1,"unrequested lane not padded");
  end'''
            assert old in text
            text = text.replace(old, new)
            # Observe accepted *word* lookups, including cache hits. Bus reads
            # alone cannot detect a speculative hit across a virtual page.
            text = text.replace('int cycles=0,checks=0,start_reads;', '''int cycles=0,checks=0,start_reads,fetch_lookups=0;
 always @(posedge clk)if(reset_n && dut.instruction_cache.valid && dut.instruction_cache.ready)begin
  assert(dut.pc[31:12]==if_address[31:12])else $fatal(1,"lookup crossed physical page");
  fetch_lookups<=fetch_lookups+1;
 end''')
            text = text.replace('task automatic fetch(input logic [31:0] addr,input bit hold_response=0);', 'task automatic fetch(input logic [31:0] addr,input bit hold_response=0);\n  int before_lookups;before_lookups=fetch_lookups;')
            text = text.replace('if(!hold_response)begin', '''assert(fetch_lookups-before_lookups==((addr[11:0]==12'hffc)?1:2))else $fatal(1,"wrong lookup count");
  if(!hold_response)begin''')
            text = text.replace('PASS L1_16K_2WAY', 'PASS L1_PAGE_2WORDS')
        tb = BUILD / (name + '.sv')
        tb.write_text(text)
        sources = ['soc/bosio/or_bo_axi_pkg.sv', 'soc/bosio/or_l1_cache.sv',
                   'soc/bosio/or_l1_cpu.sv', 'soc/tests/axi_ram_model.sv', str(tb)]
        with (RESULTS / (name + '-build.log')).open('w') as log:
            subprocess.run(['verilator', '--binary', '--timing', '--assert', '-j', '2',
                            '-Wno-TIMESCALEMOD', '--top-module', 'tb_l1', '--Mdir',
                            str(BUILD / name)] + sources, cwd=PROJECT, stdout=log,
                           stderr=subprocess.STDOUT, check=True)
        for seed in (1, 7, 23):
            result = subprocess.run([str(BUILD / name / 'Vtb_l1'), f'+seed={seed}',
                                     f'+verilator+seed+{seed}'], cwd=PROJECT,
                                    capture_output=True, text=True, check=True)
            (RESULTS / f'{name}-seed{seed}.log').write_text(result.stdout)
            print(result.stdout, end='', flush=True)


if __name__ == '__main__':
    main()
