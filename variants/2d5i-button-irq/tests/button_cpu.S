.section .text
.global _start
_start:
    li sp,0x80000e00
    li s0,0x80000f00
    sw zero,0(s0)
    sw zero,4(s0)
    li s1,0x10004000
    lw t0,8(s1)
    li t1,0x41584931
    bne t0,t1,fail
    lw t0,12(s1)
    li t1,1
    bne t0,t1,fail
    lw t0,20(s1)
    bne t0,t1,fail
    li t2,0x0c00001c
    sw t1,0(t2)
    li t2,0x0c002000
    li t0,128
    sw t0,0(t2)
    lla t0,handler
    csrw mtvec,t0
    li t0,0x800
    csrs mie,t0
    sw t1,24(s1)
    li t0,8
    csrs mstatus,t0
wait_irq:
    lw t0,4(s0)
    beqz t0,wait_irq
    li t1,1
    bne t0,t1,fail
    lw t0,20(s1)
    bnez t0,fail
    lw t0,12(s1)
    bne t0,t1,fail
    li t0,0x600d600d
    sw t0,0(s0)
done: j done
.balign 4
handler:
    addi sp,sp,-16
    sw t0,0(sp)
    sw t1,4(sp)
    sw t2,8(sp)
    csrr t0,mcause
    li t1,0x8000000b
    bne t0,t1,fail
    li t2,0x0c200004
    lw t0,0(t2)
    li t1,7
    bne t0,t1,fail
    lw t0,20(s1)
    li t1,1
    bne t0,t1,fail
    sw t1,20(s1)
    li t0,7
    sw t0,0(t2)
    lw t0,4(s0)
    addi t0,t0,1
    sw t0,4(s0)
    lw t0,0(sp)
    lw t1,4(sp)
    lw t2,8(sp)
    addi sp,sp,16
    mret
fail:
    li t0,0xbad
    sw t0,0(s0)
failed: j failed
