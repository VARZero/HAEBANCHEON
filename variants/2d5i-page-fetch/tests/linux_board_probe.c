#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static volatile uint32_t memory[16384];
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) {perror("clock_gettime");exit(1);}
    return (uint64_t)t.tv_sec*1000000000u+(uint32_t)t.tv_nsec;
}
__attribute__((noinline)) static uint32_t alu(uint32_t count,uint32_t x) {
    for(uint32_t i=0;i<count;i++) {x^=x<<13;x^=x>>17;x^=x<<5;}
    return x;
}
__attribute__((noinline)) static uint32_t loads(uint32_t count,uint32_t x) {
    for(uint32_t i=0;i<count;i++) {
        uint32_t j=(i*509u)&16383u;
        x^=memory[j];memory[j]=x+i;x=(x<<3)|(x>>29);
    }
    return x;
}
static void fill_code(void *p,unsigned value) {
    uint32_t *code=p;
    code[1023]=(value<<20)|0x513; /* addi a0,zero,value at page+4092 */
    code[1024]=0x00150513;      /* addi a0,a0,1 on next page */
    code[1025]=0x00008067;      /* ret */
    if(mprotect(p,8192,PROT_READ|PROT_EXEC)) {perror("mprotect");exit(2);}
    __asm__ volatile("fence.i":::"memory");
}
static void *allocate_code(void) {
    void *p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) {perror("mmap");exit(3);}
    return p;
}
static void translations(void) {
    void *p=allocate_code();fill_code(p,7);
    unsigned (*f)(void)=(void *)((char *)p+4092);
    if(f()!=8) {puts("FAIL PAGE_BOUNDARY");exit(4);}
    /* Both backing allocations are live before replacing the old VA. Thus
       the new execute mapping cannot reuse the old physical pages. Linux's
       SFENCE must revoke the CPU's retained execute translation. */
    for(unsigned n=0;n<4;n++) {
        void *q=allocate_code();fill_code(q,17+n);
        if(mremap(q,8192,8192,MREMAP_MAYMOVE|MREMAP_FIXED,p)!=p) {perror("mremap");exit(5);}
        __asm__ volatile("fence.i":::"memory");
        if(f()!=18+n) {puts("FAIL EXECUTE_REMAP_SFENCE");exit(6);}
    }
    if(munmap(p,8192)) {perror("munmap");exit(7);}
    puts("PASS PAGE_BOUNDARY_EXECUTE_AND_FOUR_PHYSICAL_REMAPS");
}
int main(void) {
    if(sysconf(_SC_PAGESIZE)!=4096) return 8;
    translations();
    for(unsigned sample=0;sample<3;sample++) {
        uint64_t begin=now();uint32_t result=alu(20000,17+sample);
        uint64_t ns=now()-begin;
        printf("BENCH alu sample=%u iterations=20000 ns=%llu checksum=%08x\n",sample,(unsigned long long)ns,result);
    }
    for(unsigned sample=0;sample<3;sample++) {
        for(unsigned i=0;i<16384;i++)memory[i]=i*0x10203u;
        uint64_t begin=now();uint32_t result=loads(20000,17+sample);
        uint64_t ns=now()-begin;
        printf("BENCH memory64k sample=%u iterations=20000 ns=%llu checksum=%08x\n",sample,(unsigned long long)ns,result);
    }
    puts("PASS LINUX_BOARD_PROBE");return 0;
}
