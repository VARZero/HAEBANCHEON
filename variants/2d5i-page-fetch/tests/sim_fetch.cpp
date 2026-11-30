#include "Vtb_fetch.h"
#include "verilated.h"
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <unordered_map>

static constexpr uint32_t VA=0x40000000, ROOT=0x80000000, TABLE=0x80001000;
static constexpr uint32_t PA=0x90000000, PB=0xa0000000, PC=0xb0000000;
static constexpr uint32_t SATP=0x80080000;
static void require(bool value,const char* message) {if(!value) throw std::runtime_error(message);}
static uint32_t data(uint32_t address) {return address ^ 0x3a55c00c;}
static uint32_t pte(uint32_t address,uint32_t flags=0x4b) {return ((address>>12)<<10)|flags;}
struct Counts {uint64_t cycles=0,lookups=0,pt_reads=0,packets=0,words=0;};
struct Bus {
    bool pending=false; int delay=0; uint32_t address=0;
    std::array<uint32_t,3> words{}; uint8_t fault=0;
};
struct Sim {
    Vtb_fetch top;
    Counts count;
    Bus phys,pt;
    std::unordered_map<uint32_t,uint32_t> table;
    uint32_t random=1, fault_word=0xffffffff;
    bool allow_phys=true,allow_pt=true,release_phys=true,release_pt=true;
    bool held_phys=false,held_pt=false,held_result=false;
    uint32_t held_address=0,held_pt_address=0;
    std::array<uint32_t,3> held_words{};uint32_t held_causes=0;
    unsigned cases=0;
    uint32_t rng() {random^=random<<13;random^=random>>17;random^=random<<5;return random;}
    explicit Sim(uint32_t seed) {
        random=seed?seed:1;
        top.clk=0;top.reset_n=0;top.valid=0;top.tlb_flush=0;top.result_ready=0;
        top.pc=VA;top.satp=SATP;top.privilege=1;top.sum=0;top.mxr=0;top.word_mask=3;
        for(int n=0;n<4;n++) tick();top.reset_n=1;
        table[ROOT+0x400]=pte(TABLE,1);map(0,PA);map(1,PB);
    }
    void map(unsigned page,uint32_t address,uint32_t flags=0x4b) {table[TABLE+page*4]=pte(address,flags);}
    void tick() {
        top.clk=0;
        top.physical_ready=allow_phys && !phys.pending && (rng()%4!=0);
        top.pt_ready=allow_pt && !pt.pending && (rng()%4!=0);
        top.physical_response_valid=phys.pending && phys.delay==0 && release_phys;
        top.pt_response_valid=pt.pending && pt.delay==0 && release_pt;
        for(int n=0;n<3;n++)top.physical_instructions[n]=phys.words[n];
        top.physical_fault=phys.fault;top.pt_data=pt.words[0];top.pt_fault=pt.fault;
        top.eval();
        if(top.reset_n) {
            if(held_phys) require(top.physical_valid && top.physical_pc==held_address,"physical request changed under backpressure");
            if(held_pt) require(top.pt_valid && top.pt_address==held_pt_address,"page-table request changed under backpressure");
            if(held_result && !top.tlb_flush) {
                require(top.result_valid && top.causes==held_causes,"held result changed");
                for(int n=0;n<3;n++)require(top.instructions[n]==held_words[n],"held instruction changed");
            }
        }
        held_phys=top.reset_n && top.physical_valid && !top.physical_ready;held_address=top.physical_pc;
        held_pt=top.reset_n && top.pt_valid && !top.pt_ready;held_pt_address=top.pt_address;
        held_result=top.reset_n && top.result_valid && !top.result_ready && !top.tlb_flush;
        held_causes=top.causes;for(int n=0;n<3;n++)held_words[n]=top.instructions[n];
        bool new_phys=top.physical_valid && top.physical_ready;
        bool new_pt=top.pt_valid && top.pt_ready;
        uint32_t address=top.physical_pc,pt_address=top.pt_address;
        if(top.lookup)count.lookups++;
        if(top.physical_response_valid && top.physical_response_ready)phys.pending=false;
        if(top.pt_response_valid && top.pt_response_ready)pt.pending=false;
        if(phys.delay>0)phys.delay--;if(pt.delay>0)pt.delay--;
        if(new_phys) {
            count.packets++;
#ifdef REFERENCE
            int words=3;
#else
            int words=(address&0xfff)==0xffc?1:2;
#endif
            count.words+=words;phys.pending=true;phys.address=address;
            phys.delay=2+words*2+(rng()%3);phys.fault=7;
            for(int n=0;n<words;n++) {
                phys.words[n]=data(address+n*4);
                if(address+n*4!=fault_word)phys.fault&=~(1<<n);
            }
        }
        if(new_pt) {
            count.pt_reads++;pt.pending=true;pt.address=pt_address;pt.delay=3+(rng()%4);
            auto it=table.find(pt_address);pt.words[0]=it==table.end()?0:it->second;
            pt.fault=pt_address<ROOT || pt_address>=ROOT+0x10000;
        }
        top.clk=1;top.eval();top.clk=0;top.eval();count.cycles++;
        if(!top.reset_n){phys={};pt={};held_phys=held_pt=held_result=false;}
    }
    template<class Predicate>void until(Predicate predicate,const char* message) {
        for(int n=0;n<4000;n++){top.eval();if(predicate())return;tick();}
        throw std::runtime_error(message);
    }
    void start(uint32_t address,uint8_t mask=3) {
        top.pc=address;top.word_mask=mask;top.valid=1;top.result_ready=0;
        until([&]{return top.ready;},"request not accepted");tick();top.valid=0;
    }
    void finish(uint32_t first,uint32_t second,uint8_t c0=0,uint8_t c1=0,uint8_t mask=3) {
        until([&]{return top.result_valid;},"result timeout");
        require((top.causes&31)==c0,"lane 0 exception mismatch");
        if(!c0 && top.instructions[0]!=data(first)) {
            fprintf(stderr,"case=%u lane0 got=%08x expected=%08x pc=%08x satp=%08x\n",cases,top.instructions[0],data(first),top.pc,top.satp);
            require(false,"lane 0 address/data mismatch");
        }
        if(mask&2) {
            require(((top.causes>>5)&31)==c1,"lane 1 exception mismatch");
            if(!c1)require(top.instructions[1]==data(second),"lane 1 address/data mismatch");
        }
        for(int n=0;n<3;n++)tick(); // Exercise held-result backpressure.
        top.result_ready=1;tick();top.result_ready=0;cases++;
    }
    void fetch(uint32_t address,uint32_t first,uint32_t second,uint8_t c0=0,uint8_t c1=0,uint8_t mask=3) {
        start(address,mask);finish(first,second,c0,c1,mask);
    }
    void flush() {top.tlb_flush=1;tick();top.tlb_flush=0;held_result=false;}
    void defaults() {top.satp=SATP;top.privilege=1;top.sum=0;top.mxr=0;map(0,PA);map(1,PB);flush();}
    void run() {
        auto before=count;
        fetch(VA,PA,PA+4);auto initial=count;
        fetch(VA+8,PA+8,PA+12);fetch(VA+0x200,PA+0x200,PA+0x204);fetch(VA+0x40,PA+0x40,PA+0x44);
        require(count.lookups==initial.lookups && count.pt_reads==initial.pt_reads,"same-page sequential/redirect did not reuse translation");
        require(initial.pt_reads-before.pt_reads==2,"cold translation did not read two levels");
        fetch(VA+0xffc,PA+0xffc,PB); // Deliberately noncontiguous physical pages.
        map(1,PB,0);flush();fetch(VA+0xffc,PA+0xffc,0,0,12);
        map(0,PA,0);map(1,PB);flush();fetch(VA+0xffc,0,PB,12,0);
        defaults();fault_word=PA+4;fetch(VA,PA,0,0,1);fault_word=0xffffffff;
        auto lookups=count.lookups;fetch(VA+0xffc,PA+0xffc,0,0,0,1);
        require(count.lookups==lookups,"single lane translated unrequested page");
        // No execute permission and Svade A=0 faults cannot be cached as success.
        map(0,PA,0x43);flush();fetch(VA,0,0,12,12);
        map(0,PA,0x0b);flush();fetch(VA,0,0,12,12);
        defaults();fetch(VA,PA,PA+4);
        top.privilege=0;fetch(VA,0,0,12,12); // S -> U must not hit S-only page.
        map(0,PA,0x5b);flush();fetch(VA,PA,PA+4);
        top.privilege=1;top.sum=1;fetch(VA,0,0,12,12); // SUM never grants S execution of U pages.
        defaults();fetch(VA,PA,PA+4);
        lookups=count.lookups;top.mxr=1;fetch(VA,PA,PA+4);
        require(count.lookups==lookups+1,"MXR context incorrectly reused");
        top.sum=1;lookups=count.lookups;fetch(VA,PA,PA+4);
        require(count.lookups==lookups+1,"SUM context incorrectly reused");
        top.satp=SATP|0x00400000;lookups=count.lookups;fetch(VA,PA,PA+4);
        require(count.lookups==lookups+1,"ASID context incorrectly reused");
        table[ROOT+0x2000+0x400]=pte(ROOT+0x3000,1);
        table[ROOT+0x3000]=pte(PC);top.satp=0x80080002;fetch(VA,PC,PC+4);
        // Later scheduler requests/CSR inputs cannot change an accepted packet.
        defaults();start(VA);top.pc=VA+0x1000;top.satp=0;top.privilege=3;
        finish(PA,PA+4);defaults();
        defaults();fetch(VA,PA,PA+4);map(0,PC);flush();fetch(VA,PC,PC+4);
        // Flush a result already held at the consumer: revoke and replay.
        start(VA);until([&]{return top.result_valid;},"held result timeout");
        map(0,PB);flush();finish(PB,PB+4);
        // Flush a physical request that cannot yet be accepted: hold/drain/replay.
        allow_phys=false;start(VA);until([&]{return top.physical_valid;},"physical request timeout");
        tick();map(0,PC);flush();for(int n=0;n<4;n++)tick();allow_phys=true;finish(PC,PC+4);
        // Flush an outstanding physical response, which must not be published.
        release_phys=false;start(VA);until([&]{return phys.pending;},"physical response timeout");
        map(0,PA);flush();for(int n=0;n<4;n++)tick();release_phys=true;finish(PA,PA+4);
        // Flush pending PTE reads and a stalled PTE request, retaining the tag.
        defaults();release_pt=false;start(VA);until([&]{return pt.pending;},"PTE response timeout");
        map(0,PC);flush();release_pt=true;finish(PC,PC+4);
        defaults();allow_pt=false;start(VA);until([&]{return top.pt_valid;},"PTE request timeout");
        tick();map(0,PB);flush();for(int n=0;n<4;n++)tick();allow_pt=true;finish(PB,PB+4);
        // Invalidate after the first half of a split packet: replay both halves.
        defaults();start(VA+0xffc);
        until([&]{return phys.pending && phys.address==PB;},"split response timeout");
        release_phys=false;map(0,PC);map(1,PA);flush();release_phys=true;finish(PC+0xffc,PA);
        // Flush lasting several clocks must not release a stale response.
        top.tlb_flush=1;for(int n=0;n<5;n++)tick();top.tlb_flush=0;
        require(!top.ready || !top.result_valid,"flush state invalid");fetch(VA,PC,PC+4);
        // A superpage is conservatively cached per 4 KiB and still maps correctly.
        table[ROOT+0x400]=pte(PA);flush();fetch(VA+0x1ffc,PA+0x1ffc,PA+0x2000);
        top.privilege=3;fetch(0x12345ffc,0x12345ffc,0x12346000);
        top.privilege=1;top.satp=0;fetch(0xfffffffc,0xfffffffc,0);
        // Reset while transport is outstanding must return to an idle frontend.
        release_phys=false;start(0x1000);until([&]{return phys.pending;},"reset setup timeout");
        top.reset_n=0;tick();tick();top.reset_n=1;release_phys=true;fetch(0x2000,0x2000,0x2004);
        printf("PASS FETCH_PAGE cases=%u cycles=%llu lookups=%llu pte_reads=%llu\n",cases,
          (unsigned long long)count.cycles,(unsigned long long)count.lookups,(unsigned long long)count.pt_reads);
    }
    void perf() {
        count={};
#ifdef REFERENCE
        constexpr int width=3;const char* name="reference-3d5i";
#else
        constexpr int width=2;const char* name="candidate-2d5i";
#endif
        for(int i=0;i<96;i+=width) {
            top.pc=VA+i*4;top.valid=1;top.result_ready=0;top.word_mask=3;
            until([&]{return top.ready;},"perf accept timeout");tick();top.valid=0;
            until([&]{return top.result_valid;},"perf result timeout");
            for(int n=0;n<width;n++)require(top.instructions[n]==data(PA+(i+n)*4),"perf instruction mismatch");
            require(top.causes==0,"perf fetch fault");top.result_ready=1;tick();top.result_ready=0;
        }
        printf("PERF {\"configuration\":\"%s\",\"instructions\":96,\"cycles\":%llu,\"lookups\":%llu,\"pte_reads\":%llu,\"physical_packets\":%llu,\"physical_words\":%llu}\n",name,
          (unsigned long long)count.cycles,(unsigned long long)count.lookups,(unsigned long long)count.pt_reads,
          (unsigned long long)count.packets,(unsigned long long)count.words);
    }
};
int main(int argc,char**argv) {
    Verilated::commandArgs(argc,argv);
    try {
        uint32_t seed=argc>2?std::strtoul(argv[2],nullptr,0):1;
        Sim sim(seed);
        if(argc>1 && std::string(argv[1])=="perf")sim.perf();
#ifndef REFERENCE
        else sim.run();
#endif
        return 0;
    } catch(const std::exception& error){fprintf(stderr,"FAIL FETCH_PAGE: %s\n",error.what());return 1;}
}
