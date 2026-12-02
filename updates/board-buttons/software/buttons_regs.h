#ifndef HAEBANCHEON_BUTTONS_REGS_H
#define HAEBANCHEON_BUTTONS_REGS_H
/* Device MMIO: map uncached/device memory; use ordered MMIO accessors in a driver. */
#define HB_BUTTONS_BASE          0x1000c000u
#define HB_BUTTONS_SIZE          0x28u
#define HB_BUTTONS_ID            0x00u
#define HB_BUTTONS_COUNT         0x04u
#define HB_BUTTONS_RAW           0x08u
#define HB_BUTTONS_LEVEL         0x0cu
#define HB_BUTTONS_PRESS         0x10u /* write 1 to acknowledge */
#define HB_BUTTONS_RELEASE       0x14u /* write 1 to acknowledge */
#define HB_BUTTONS_PRESS_ENABLE  0x18u
#define HB_BUTTONS_RELEASE_ENABLE 0x1cu
#define HB_BUTTONS_DEBOUNCE      0x20u
#define HB_BUTTONS_CLOCK_HZ      0x24u
#define HB_BUTTONS_MAGIC         0x42544e31u
#define HB_BUTTONS_MASK          0x1fu /* bit 0 = KEY1 ... bit 4 = KEY5; 1 = pressed */
#define HB_BUTTONS_PLIC_SOURCE   7u
#endif
