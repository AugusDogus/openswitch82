// Hardware-free decision logic: sync classification, input selection, button. Host-tested in test/.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { INPUTS = 8, NO_INPUT = -1 };

// Line rates accepted as video sync: 14.5 kHz to 70 kHz (240p to 1080p60), timer at 48 MHz.
#define TIMER_HZ 48000000u
#define LINE_MIN_TICKS (TIMER_HZ / 70000u)
#define LINE_MAX_TICKS (TIMER_HZ / 14500u)

// Line period in ticks if the falling-edge timestamps look like horizontal sync, else 0.
uint16_t sync_line_period(const uint16_t *edge, size_t n);

typedef enum { MODE_AUTO, MODE_MANUAL, MODE_EXTERNAL } Mode;

typedef struct {
    Mode mode;
    int8_t selected;               // 0..7, always a valid input
    uint8_t active;                // debounced: bit n set while input n carries sync
    uint8_t misses[INPUTS];        // consecutive scans without sync
    uint32_t since[INPUTS];        // activation order, larger is newer
    uint32_t clock;
} Selector;

void selector_init(Selector *s);
void selector_scan(Selector *s, uint8_t input, bool has_sync);  // one scan result
void selector_next(Selector *s);                                // manual: next input
void selector_manual(Selector *s, uint8_t input);
void selector_auto(Selector *s);
void selector_external(Selector *s, bool override, uint8_t input);

typedef enum { PRESS_NONE, PRESS_SHORT, PRESS_LONG } Press;
typedef struct { uint16_t held_ms; uint8_t bounce; bool down, reported; } Button;
Press button_tick(Button *b, bool level_down);  // call every 1 ms
