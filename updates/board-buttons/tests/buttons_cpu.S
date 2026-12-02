.section .text
.global _start
_start:
    li t0, 0x1000c000
    lw t1, 0(t0)
    li t2, 0x42544e31
    bne t1,t2,fail
    lw t1,4(t0)
    li t2,5
    bne t1,t2,fail
    lw t1,12(t0)
    li t2,1
    bne t1,t2,fail
    lw t1,16(t0)
    bne t1,t2,fail
    sw t2,24(t0)
    li t3,0x0c000000
    sw t2,28(t3)
    li t4,128
    li t3,0x0c002000
    sw t4,0(t3)
    li t3,0x0c200004
1:
    lw t4,0(t3)
    beqz t4,1b
    li t5,7
    bne t4,t5,fail
    sw t2,16(t0)
    sw t4,0(t3)
    lw t1,16(t0)
    bnez t1,fail
    lw t1,12(t0)
    bne t1,t2,fail
    li t0,0x80000f00
    li t1,0x600d600d
    sw t1,0(t0)
2:  j 2b
fail:
    li t0,0x80000f00
    li t1,0xbad
    sw t1,0(t0)
3:  j 3b
