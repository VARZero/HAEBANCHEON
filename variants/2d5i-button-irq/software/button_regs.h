#ifndef HAEBANCHEON_BUTTON_IRQ_REGS_H
#define HAEBANCHEON_BUTTON_IRQ_REGS_H
#define HAEBANCHEON_STATUS_BASE       0x10004000u
#define HAEBANCHEON_BUTTON_LEVEL      0x0cu
#define HAEBANCHEON_BUTTON_PENDING    0x14u /* bit 0, W1C; a new edge wins */
#define HAEBANCHEON_BUTTON_ENABLE     0x18u /* bit 0; reset value 0 */
#define HAEBANCHEON_BUTTON_PLIC_ID    7u
#define HAEBANCHEON_BUTTON_MASK       1u
/* Use ordered, uncached MMIO accessors. Software debounce is required for keys. */
#endif
