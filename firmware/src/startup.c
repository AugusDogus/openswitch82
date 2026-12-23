// Vector table and C runtime start for STM32F072CB.
#include <stdint.h>
extern uint32_t _estack, _sidata, _sdata, _edata, _sbss, _ebss;
int main(void);
void SysTick_Handler(void);
void Reset_Handler(void) {
    uint32_t *from = &_sidata;
    for (uint32_t *to = &_sdata; to < &_edata;) *to++ = *from++;
    for (uint32_t *to = &_sbss; to < &_ebss;) *to++ = 0;
    main();
    for (;;) {}
}
static void Fault_Handler(void) { for (;;) {} }  // the watchdog resets the board
typedef void (*Handler)(void);
__attribute__((section(".vectors"), used)) static const Handler vectors[48] = {
    (Handler)&_estack, Reset_Handler, Fault_Handler, Fault_Handler, [11] = Fault_Handler, [14] = Fault_Handler, [15] = SysTick_Handler,
};
