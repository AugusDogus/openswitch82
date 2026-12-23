#include <assert.h>
#include <stdio.h>
#include "../src/logic.h"

static void edges(uint16_t *e, size_t n, uint32_t period) { for (size_t i = 0; i < n; i++) e[i] = (uint16_t)(60000 + i * period); }

static void sync_accepts_console_and_hd_rates(void) {
    uint16_t e[48];
    const uint32_t hz[] = {15734, 15625, 31469, 45000, 67500};  // 240p/480i, 576i, 480p, 720p, 1080p
    for (size_t i = 0; i < 5; i++) { edges(e, 48, TIMER_HZ / hz[i]); assert(sync_line_period(e, 48) == TIMER_HZ / hz[i]); }
}
static void sync_rejects_out_of_band_noise_and_silence(void) {
    uint16_t e[48];
    edges(e, 48, TIMER_HZ / 10000); assert(!sync_line_period(e, 48));
    edges(e, 48, TIMER_HZ / 90000); assert(!sync_line_period(e, 48));
    uint32_t r = 1, t = 0;
    for (size_t i = 0; i < 48; i++) { r = r * 1103515245u + 12345u; t += 700 + (r >> 16) % 2500; e[i] = (uint16_t)t; }
    assert(!sync_line_period(e, 48));
    edges(e, 48, 3050); assert(!sync_line_period(e, 5)); assert(!sync_line_period(e, 0));
}
static void sync_survives_vertical_interval(void) {
    uint16_t e[48]; uint32_t t = 0;
    for (size_t i = 0; i < 48; i++) { t += i >= 20 && i < 30 ? 1525 : 3050; e[i] = (uint16_t)t; }  // 10 half-lines
    assert(sync_line_period(e, 48) == 3050);
}
static void selector_follows_newest_and_falls_back(void) {
    Selector s; selector_init(&s); assert(s.selected == 0 && s.mode == MODE_AUTO);
    selector_scan(&s, 2, true); assert(s.selected == 2);
    selector_scan(&s, 5, true); assert(s.selected == 5);
    selector_scan(&s, 2, true); assert(s.selected == 5);         // still on is not newly on
    selector_scan(&s, 5, false); selector_scan(&s, 5, false); assert(s.selected == 5);  // brief dropout
    selector_scan(&s, 5, false); assert(s.selected == 2);
    for (int i = 0; i < 3; i++) selector_scan(&s, 2, false);
    assert(s.selected == 2 && s.active == 0);                    // nothing on: stay put
    selector_scan(&s, 9, true); assert(s.active == 0);
}
static void selector_manual_holds_until_auto(void) {
    Selector s; selector_init(&s);
    selector_scan(&s, 3, true); selector_next(&s); assert(s.selected == 4 && s.mode == MODE_MANUAL);
    selector_scan(&s, 6, true); assert(s.selected == 4);
    selector_auto(&s); assert(s.selected == 6);
    selector_manual(&s, 7); selector_next(&s); assert(s.selected == 0);
    selector_manual(&s, 8); assert(s.selected == 0);
}
static void selector_external_wins_and_releases(void) {
    Selector s; selector_init(&s); selector_scan(&s, 1, true);
    selector_external(&s, true, 6); assert(s.selected == 6 && s.mode == MODE_EXTERNAL);
    selector_next(&s); selector_auto(&s); selector_scan(&s, 4, true); assert(s.selected == 6);
    selector_external(&s, false, 0); assert(s.selected == 4 && s.mode == MODE_AUTO);
    selector_manual(&s, 2); selector_external(&s, false, 0); assert(s.selected == 2 && s.mode == MODE_MANUAL);
}
static Press hold(Button *b, bool down, int ms) { Press p = PRESS_NONE; while (ms--) { Press q = button_tick(b, down); if (q) { assert(!p); p = q; } } return p; }
static void button_short_long_bounce(void) {
    Button b = {0};
    assert(hold(&b, true, 5) == PRESS_NONE && hold(&b, false, 50) == PRESS_NONE);
    assert(hold(&b, true, 100) == PRESS_NONE && hold(&b, false, 50) == PRESS_SHORT);
    assert(hold(&b, true, 2000) == PRESS_LONG && hold(&b, false, 50) == PRESS_NONE);
    assert(hold(&b, true, 100) == PRESS_NONE && hold(&b, false, 50) == PRESS_SHORT);
}
int main(void) {
    sync_accepts_console_and_hd_rates(); sync_rejects_out_of_band_noise_and_silence(); sync_survives_vertical_interval();
    selector_follows_newest_and_falls_back(); selector_manual_holds_until_auto(); selector_external_wins_and_releases();
    button_short_long_bounce(); puts("7 tests passed");
}
