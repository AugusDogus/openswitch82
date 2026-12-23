#include "logic.h"

enum { LOST_SCANS = 3, DEBOUNCE_MS = 10, LONG_MS = 800, MIN_EDGES = 16 };

// Median by selection: n is small and this runs a few times per scan.
static uint16_t median(const uint16_t *edge, size_t periods) {
    for (size_t i = 0; i < periods; i++) {
        uint16_t p = (uint16_t)(edge[i + 1] - edge[i]);
        size_t below = 0, equal = 0;
        for (size_t j = 0; j < periods; j++) {
            uint16_t q = (uint16_t)(edge[j + 1] - edge[j]);
            below += q < p;
            equal += q == p;
        }
        if (below <= periods / 2 && below + equal > periods / 2) return p;
    }
    return 0;
}

uint16_t sync_line_period(const uint16_t *edge, size_t n) {
    if (n < MIN_EDGES) return 0;
    size_t periods = n - 1, regular = 0;
    uint16_t line = median(edge, periods);
    if (line < LINE_MIN_TICKS || line > LINE_MAX_TICKS) return 0;
    uint16_t tolerance = line / 32;
    for (size_t i = 0; i < periods; i++) {
        uint16_t p = (uint16_t)(edge[i + 1] - edge[i]);
        regular += p >= line - tolerance && p <= line + tolerance;
    }
    // Vertical sync may break a few lines in the window, picture content breaks most of them.
    return regular * 4 >= periods * 3 ? line : 0;
}

void selector_init(Selector *s) { *s = (Selector){.mode = MODE_AUTO}; }

static void follow_newest(Selector *s) {
    if (s->mode != MODE_AUTO || s->active == 0) return;
    int8_t best = NO_INPUT;
    for (int8_t i = 0; i < INPUTS; i++)
        if ((s->active >> i & 1) && (best == NO_INPUT || s->since[i] > s->since[best])) best = i;
    s->selected = best;
}

void selector_scan(Selector *s, uint8_t input, bool has_sync) {
    if (input >= INPUTS) return;
    uint8_t bit = (uint8_t)(1u << input);
    if (has_sync) {
        s->misses[input] = 0;
        if (s->active & bit) return;
        s->active |= bit;
        s->since[input] = ++s->clock;
    } else {
        if (!(s->active & bit) || ++s->misses[input] < LOST_SCANS) return;
        s->active &= (uint8_t)~bit;
    }
    follow_newest(s);
}

void selector_manual(Selector *s, uint8_t input) {
    if (s->mode == MODE_EXTERNAL || input >= INPUTS) return;
    s->mode = MODE_MANUAL;
    s->selected = (int8_t)input;
}

void selector_next(Selector *s) { selector_manual(s, (uint8_t)((s->selected + 1) % INPUTS)); }

void selector_auto(Selector *s) {
    if (s->mode == MODE_EXTERNAL) return;
    s->mode = MODE_AUTO;
    follow_newest(s);
}

void selector_external(Selector *s, bool override, uint8_t input) {
    if (override) {
        s->mode = MODE_EXTERNAL;
        s->selected = (int8_t)(input % INPUTS);
    } else if (s->mode == MODE_EXTERNAL) {
        s->mode = MODE_AUTO;
        follow_newest(s);
    }
}

Press button_tick(Button *b, bool level_down) {
    b->bounce = level_down == b->down ? 0 : (uint8_t)(b->bounce + 1);
    if (b->bounce >= DEBOUNCE_MS) {
        b->bounce = 0;
        b->down = level_down;
        if (!level_down) {
            bool was_short = !b->reported;
            b->held_ms = 0;
            b->reported = false;
            return was_short ? PRESS_SHORT : PRESS_NONE;
        }
    }
    if (b->down && !b->reported && ++b->held_ms >= LONG_MS) {
        b->reported = true;
        return PRESS_LONG;
    }
    return PRESS_NONE;
}
