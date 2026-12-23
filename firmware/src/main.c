// OpenSwitch 8:2 firmware, STM32F072CBT6, bare metal.
#include "logic.h"
#include "stm32f072xb.h"

// ---- pins (must match U10 in the schematic) ----
typedef struct { GPIO_TypeDef *port; uint8_t pin; } Pin;
#define PIN(p, n) ((Pin){GPIO##p, n})
static const Pin LED[INPUTS] = {{GPIOF, 0}, {GPIOF, 1}, {GPIOA, 0}, {GPIOA, 2}, {GPIOB, 5}, {GPIOB, 4}, {GPIOB, 3}, {GPIOA, 15}};
static const Pin SNS_A[3] = {{GPIOA, 6}, {GPIOA, 7}, {GPIOB, 0}};
static const Pin MUX_A[3] = {{GPIOB, 1}, {GPIOB, 2}, {GPIOB, 10}};
static const Pin EXT_A[3] = {{GPIOB, 8}, {GPIOB, 9}, {GPIOC, 14}};
#define VID_EN_N PIN(B, 11)
#define AUD_EN_N PIN(B, 12)
#define LED_MAN PIN(B, 6)
#define EXT_OVR_N PIN(B, 7)
#define BTN PIN(C, 13)
// 74HCT4051 / DG4051 address equals the input number: channel k carries input k + 1.

enum { IN = 0, OUT = 1, AF = 2, ANALOG = 3 };
static void mode(Pin p, uint32_t m) { p.port->MODER = (p.port->MODER & ~(3u << p.pin * 2)) | m << p.pin * 2; }
static void pull_up(Pin p) { p.port->PUPDR = (p.port->PUPDR & ~(3u << p.pin * 2)) | 1u << p.pin * 2; }
static void put(Pin p, bool high) { p.port->BSRR = high ? 1u << p.pin : 1u << (p.pin + 16); }
static bool get(Pin p) { return p.port->IDR >> p.pin & 1; }
static void put3(const Pin p[3], uint32_t v) { for (int i = 0; i < 3; i++) put(p[i], v >> i & 1); }

static volatile uint32_t now_ms;
static volatile uint8_t led_on, led_dim;
static volatile Press press;
static Button button;
static Selector sel;

void SysTick_Handler(void) {
    uint32_t t = ++now_ms;
    uint8_t lit = led_on | (t % 8 == 0 ? led_dim : 0);  // selected input full, other live inputs 1/8
    for (int i = 0; i < INPUTS; i++) put(LED[i], lit >> i & 1);
    Press p = button_tick(&button, !get(BTN));
    if (p != PRESS_NONE) press = p;
}

// ---- serial port on EXT (115200 8N1) ----
static void tx(const char *s) { for (; *s; s++) { while (!(USART1->ISR & USART_ISR_TXE)) {} USART1->TDR = (uint8_t)*s; } }
static void report(void) {
    static const char *const name[] = {"AUTO", "MANUAL", "EXTERNAL"};
    char in[] = "IN0 ", mask[] = " ACTIVE=00\r\n";
    in[2] = (char)('1' + sel.selected);
    for (int i = 0; i < 2; i++) mask[8 + i] = "0123456789ABCDEF"[sel.active >> (4 - 4 * i) & 15];
    tx(in); tx(name[sel.mode]); tx(mask);
}
static void serial_poll(void) {
    if (USART1->ISR & USART_ISR_ORE) USART1->ICR = USART_ICR_ORECF;
    if (!(USART1->ISR & USART_ISR_RXNE)) return;
    char c = (char)USART1->RDR;
    if (c >= '1' && c <= '8') selector_manual(&sel, (uint8_t)(c - '1'));
    else if (c == 'A' || c == 'a') selector_auto(&sel);
    else if (c != '?') return;
    report();
}

// ---- routing: audio is muted around the video change, video is off while the address moves ----
static enum { ROUTE_IDLE, ROUTE_MUTED, ROUTE_SETTLING } route;
static int8_t routed = NO_INPUT;
static uint32_t route_at;
static void route_poll(void) {
    uint32_t waited = now_ms - route_at;
    if (route != ROUTE_MUTED && routed != sel.selected) {
        put(AUD_EN_N, true); route = ROUTE_MUTED; route_at = now_ms;
    } else if (route == ROUTE_MUTED && waited >= 5) {
        routed = sel.selected;
        put(VID_EN_N, true); put3(MUX_A, (uint32_t)routed); put(VID_EN_N, false);
        route = ROUTE_SETTLING; route_at = now_ms;
        report();
    } else if (route == ROUTE_SETTLING && waited >= 50) {
        put(AUD_EN_N, false); route = ROUTE_IDLE;
    }
}

// EXT_A0..2 are read while OVR is held low, and show the current input otherwise.
// A driver must pull OVR low before it drives them; the 1k series resistors cover the overlap.
static void ext_poll(void) {
    static bool was_override;
    bool override = !get(EXT_OVR_N);
    if (override != was_override) {
        was_override = override;
        for (int i = 0; i < 3; i++) mode(EXT_A[i], override ? IN : OUT);
        if (override) { uint32_t t = now_ms; while (now_ms - t < 2) {} }  // let the lines settle
    }
    uint8_t a = 0;
    if (override) for (int i = 0; i < 3; i++) a |= (uint8_t)(get(EXT_A[i]) << i);
    selector_external(&sel, override, a);
    if (!override) put3(EXT_A, (uint32_t)sel.selected);
}

static void poll(void) {
    IWDG->KR = 0xAAAA;
    Press p = press;
    if (p != PRESS_NONE) {
        press = PRESS_NONE;
        if (p == PRESS_SHORT) selector_next(&sel); else selector_auto(&sel);
    }
    ext_poll(); serial_poll(); route_poll();
    led_on = (uint8_t)(1u << sel.selected);
    led_dim = sel.active;
    put(LED_MAN, sel.mode != MODE_AUTO);
}
static void wait_ms(uint32_t ms) { uint32_t t = now_ms; while (now_ms - t < ms) poll(); }

// ---- sync detection: COMP1 (Y) and COMP2 (composite) against a swept DAC threshold ----
enum { EDGES = 48, WINDOW_MS = 5 };
static uint16_t edge_y[EDGES], edge_cv[EDGES];

static void capture_arm(DMA_Channel_TypeDef *ch, volatile uint32_t *ccr, uint16_t *buf) {
    ch->CCR = 0;
    ch->CPAR = (uint32_t)ccr; ch->CMAR = (uint32_t)buf; ch->CNDTR = EDGES;
    (void)*ccr;  // drop a stale capture
    ch->CCR = DMA_CCR_MINC | DMA_CCR_PSIZE_0 | DMA_CCR_MSIZE_0 | DMA_CCR_PL_1 | DMA_CCR_EN;
}
// Threshold in mV below the 1.65 V bias. Sync tips sit 0.2 V to 0.9 V below it, depending on picture content.
static bool sync_at(uint32_t mv_below) {
    DAC->DHR12R1 = (1650 - mv_below) * 4095 / 3300;
    uint32_t t = now_ms;
    while (now_ms - t < 1) {}  // DAC and comparator settle
    capture_arm(DMA1_Channel4, &TIM2->CCR4, edge_y);
    capture_arm(DMA1_Channel6, &TIM3->CCR1, edge_cv);
    t = now_ms;
    while (now_ms - t < WINDOW_MS && (DMA1_Channel4->CNDTR || DMA1_Channel6->CNDTR)) poll();
    size_t ny = EDGES - DMA1_Channel4->CNDTR, ncv = EDGES - DMA1_Channel6->CNDTR;
    return sync_line_period(edge_y, ny) || sync_line_period(edge_cv, ncv);
}
static bool input_has_sync(uint8_t input) {
    static uint8_t last[INPUTS];  // threshold step that worked last time
    enum { STEPS = 16 };
    put3(SNS_A, input);
    wait_ms(20);  // the 100 nF / 47k coupling needs four time constants
    for (uint32_t i = 0; i < STEPS; i++) {
        uint8_t step = (uint8_t)((last[input] + i) % STEPS);
        if (sync_at(100 + 50u * step)) { last[input] = step; return true; }
    }
    return false;
}

// ---- start-up ----
static void bootloader_if_held(void) {
    RCC->AHBENR |= RCC_AHBENR_GPIOCEN;
    pull_up(BTN);
    for (volatile int i = 0; i < 20000; i++) {}
    if (get(BTN)) return;
    // ST's USB DFU loader in system memory (AN2606: STM32F07x at 0x1FFFC800)
    RCC->APB2ENR |= RCC_APB2ENR_SYSCFGEN;
    SYSCFG->CFGR1 = (SYSCFG->CFGR1 & ~SYSCFG_CFGR1_MEM_MODE) | SYSCFG_CFGR1_MEM_MODE_0;
    const uint32_t *rom = (const uint32_t *)0x1FFFC800;
    __set_MSP(rom[0]);
    ((void (*)(void))rom[1])();
}
static void clock_48mhz(void) {  // HSI/2 x 12: 1 % accurate, good enough for the UART
    FLASH->ACR = FLASH_ACR_PRFTBE | FLASH_ACR_LATENCY;
    RCC->CFGR = RCC_CFGR_PLLMUL12;
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY)) {}
    RCC->CFGR |= RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_PLL) {}
}
static void pins_init(void) {
    RCC->AHBENR |= RCC_AHBENR_GPIOAEN | RCC_AHBENR_GPIOBEN | RCC_AHBENR_GPIOCEN | RCC_AHBENR_GPIOFEN | RCC_AHBENR_DMA1EN;
    put(VID_EN_N, true); put(AUD_EN_N, true);
    mode(VID_EN_N, OUT); mode(AUD_EN_N, OUT); mode(LED_MAN, OUT);
    for (int i = 0; i < INPUTS; i++) mode(LED[i], OUT);
    for (int i = 0; i < 3; i++) { mode(SNS_A[i], OUT); mode(MUX_A[i], OUT); mode(EXT_A[i], OUT); pull_up(EXT_A[i]); }
    pull_up(EXT_OVR_N); pull_up(BTN);
    mode(PIN(A, 1), ANALOG); mode(PIN(A, 3), ANALOG); mode(PIN(A, 4), ANALOG);
    GPIOA->AFR[1] |= 1u << 4 | 1u << 8;  // PA9, PA10: AF1 USART1
    mode(PIN(A, 9), AF); mode(PIN(A, 10), AF); pull_up(PIN(A, 10));
}
static void uart_init(void) {
    RCC->APB2ENR |= RCC_APB2ENR_USART1EN;
    USART1->BRR = TIMER_HZ / 115200;
    USART1->CR1 = USART_CR1_TE | USART_CR1_RE | USART_CR1_UE;
}
static void sense_init(void) {
    RCC->APB1ENR |= RCC_APB1ENR_DACEN | RCC_APB1ENR_TIM2EN | RCC_APB1ENR_TIM3EN;
    RCC->APB2ENR |= RCC_APB2ENR_SYSCFGEN;
    SYSCFG->CFGR1 |= SYSCFG_CFGR1_TIM3_DMA_RMP;  // TIM3_CH1 to DMA channel 6; TIM2_CH4 stays on 4
    DAC->CR = DAC_CR_EN1;
    // COMPx: minus = DAC1 (INSEL 100), high speed, medium hysteresis; COMP1 to TIM2_IC4, COMP2 to TIM3_IC1
    COMP->CSR = COMP_CSR_COMP1INSEL_2 | COMP_CSR_COMP1OUTSEL_2 | COMP_CSR_COMP1HYST_1 | COMP_CSR_COMP1EN |
                COMP_CSR_COMP2INSEL_2 | COMP_CSR_COMP2OUTSEL_2 | COMP_CSR_COMP2OUTSEL_1 | COMP_CSR_COMP2HYST_1 | COMP_CSR_COMP2EN;
    TIM2->CCMR2 = TIM_CCMR2_CC4S_0 | 3u << TIM_CCMR2_IC4F_Pos;  // 8-clock filter: 170 ns
    TIM2->CCER = TIM_CCER_CC4E | TIM_CCER_CC4P;                 // falling edge: start of sync
    TIM2->DIER = TIM_DIER_CC4DE;
    TIM3->CCMR1 = TIM_CCMR1_CC1S_0 | 3u << TIM_CCMR1_IC1F_Pos;
    TIM3->CCER = TIM_CCER_CC1E | TIM_CCER_CC1P;
    TIM3->DIER = TIM_DIER_CC1DE;
    TIM2->CR1 = TIM3->CR1 = TIM_CR1_CEN;
}

int main(void) {
    bootloader_if_held();
    clock_48mhz();
    pins_init(); uart_init(); sense_init();
    selector_init(&sel);
    SysTick_Config(TIMER_HZ / 1000);
    IWDG->KR = 0xCCCC; IWDG->KR = 0x5555; IWDG->PR = 4; IWDG->RLR = 1250;  // 2 s at 40 kHz / 64
    for (uint8_t input = 0;; input = (uint8_t)((input + 1) % INPUTS)) {
        bool found = input_has_sync(input);
        uint8_t before = sel.active;
        selector_scan(&sel, input, found);
        if (sel.active != before) report();
    }
}
