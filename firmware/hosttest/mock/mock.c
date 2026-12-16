// Simulated jerk board behind the mock SDK. Commands on stdin, packets on stdout; on stderr, the switch lines and
// true reading index after every pin write, and any DMA stop the RP2350 would get wrong (erratum E5).
// Environment: MOCK_SEED; MOCK_SPEED (1 = real time); MOCK_STALL (chance per loop that the main loop is held up for
// 13000-25000 readings); MOCK_RAMP (readings count frames instead of showing the circuit, for D = 32).
#include <math.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "mock.h"
adc_hw_t mock_adc; dma_hw_t mock_dma;
#define RC (100e3 * 47e-9)
static const double A[8] = {0.605, 0.571, 0.583, 0.595, 0.625, 0.645, 0.617, 0.833};
static double v[3] = {-1, 0, 0}, tnow, speed = 1, stall; static bool ramp;
static uint32_t pins, seed; static bool adc_on, irq_off, irq_pend[2]; static int cur; static uint64_t nread;   // pins: GP2-7 in bits 0-5
static struct { volatile uint16_t *base, *wr; uint32_t count, reload; } ch[2]; static void (*isr)(void);

static double rnd(void) { seed = seed * 1664525u + 1013904223u; return ((seed >> 8) + .5) / 16777216.0; }
static double gauss(void) { return sqrt(-2 * log(rnd())) * cos(6.283185307 * rnd()); }
static double rail(double x) { return x > 4.9 ? 4.9 : x < -3.8 ? -3.8 : x; }
static void deriv(const double *s, double *d) {
    if (pins >> 4 & 1) { for (int j = 0; j < 3; j++) d[j] = -50 * s[j]; return; }          // RST: capacitors shorted
    d[0] = s[1]; d[1] = s[2];
    if (pins >> 3 & 1) d[2] = -1.004;                                                     // CAL: only VREF drives it
    else d[2] = -(pins >> 5 & 1 ? 0 : A[pins & 7]) * s[2] - s[1] + fabs(s[0]) - 1;         // AOFF: A disconnected
}
static void ode(double dt) {
    int n = (int)ceil(dt / 1e-5); double h = dt / n / RC, a[3], m[3], b[3];
    while (n--) { deriv(v, a); for (int j = 0; j < 3; j++) m[j] = v[j] + h / 2 * a[j];
                  deriv(m, b); for (int j = 0; j < 3; j++) v[j] = rail(v[j] + h * b[j]); }
    tnow += dt;
}
static uint16_t adc_read(int c) {
    if (ramp) return (nread / 96 + 1000 * c) % 4096;
    double node = c == 1 ? -v[1] : v[c], code = (1.65 - 0.5 * node) / 3.3 * 4096 + 1.2 * gauss();
    return code < 0 ? 0 : code > 4095 ? 4095 : (uint16_t)code;
}
static void deliver(void) { if (!irq_off && (irq_pend[0] || irq_pend[1])) isr(); }
static void reading(void) {
    static int c; if (!nread) c = 0;
    ode((1 + mock_adc.div / 256.0) / 48e6);
    *ch[cur].wr++ = adc_read(c); c = (c + 1) % 3; nread++;
    mock_dma.ch[cur].transfer_count = --ch[cur].count;
    if (!ch[cur].count) { irq_pend[cur] = true; cur ^= 1; ch[cur].count = mock_dma.ch[cur].transfer_count = ch[cur].reload; deliver(); }
}
static double wall(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
void tud_init(int p) {
    char *e; seed = (e = getenv("MOCK_SEED")) ? strtoul(e, 0, 10) : 1; if ((e = getenv("MOCK_SPEED"))) speed = atof(e);
    if ((e = getenv("MOCK_STALL"))) stall = atof(e);
    ramp = getenv("MOCK_RAMP") != 0; for (int j = 0; j < 3; j++) v[j] += 0.1 * gauss();
}
static int eof;
// One pass of the main loop: let simulated time catch up with the clock, in steps of random size.
void tud_task(void) {
    static double w0 = -1, t0; double w = wall(), dt = (1 + mock_adc.div / 256.0) / 48e6;
    if (w0 < 0 || t0 + (w - w0) * speed - tnow > .5 * speed) { w0 = w; t0 = tnow; }      // PC too slow: don't chase
    double behind = t0 + (w - w0) * speed - tnow;
    if (behind < 1e-4) { struct pollfd p = {0, POLLIN, 0}; if (eof || poll(&p, 1, 1) > 0) usleep(100); return; }
    if (!adc_on) { ode(behind < .05 ? behind : .05); return; }
    int n = rnd() < stall ? 13000 + 12000 * rnd() : (rnd() < .02 ? 3000 : 400) * rnd(), due = behind / dt;
    if (n > due && n < 13000) n = due;
    while (n-- > 0) reading();
}
// With interrupts off, sometimes let the ADC run on just past the end of the half-buffer: the hard case for a timestamp.
uint32_t save_and_disable_interrupts(void) {
    irq_off = true;
    if (adc_on) { uint32_t left = ch[cur].count; int n = left < 400 ? (int)left + 6 * rnd() : 3 * rnd(); while (n-- > 0) reading(); }
    return 0;
}
void restore_interrupts(uint32_t s) { irq_off = false; deliver(); }
static void log_pins(void) { fprintf(stderr, "PIN %u %llu\n", pins, adc_on ? (unsigned long long)nread : 0ull); }
void gpio_put(int p, bool x) { if (p < 2 || p > 7) return; pins = (pins & ~(1u << (p - 2))) | (uint32_t)x << (p - 2); log_pins(); }
void gpio_put_masked(uint32_t m, uint32_t x) { pins = ((pins << 2 & ~m) | (x & m)) >> 2 & 63; log_pins(); }
void adc_run(bool on) { if (on && !adc_on) nread = 0; adc_on = on; }
void adc_set_clkdiv(float d) { mock_adc.div = (uint32_t)(d * 256 + .5f); }
int dma_claim_unused_channel(bool r) { static int n; return n++; }
void dma_channel_configure(int c, const dma_channel_config *f, volatile void *w, const volatile void *r, uint32_t n, bool t) { mock_dma.ch[c].al1_ctrl |= 1; ch[c].base = ch[c].wr = w; ch[c].count = ch[c].reload = mock_dma.ch[c].transfer_count = n; }
bool dma_channel_get_irq0_status(int c) { return irq_pend[c]; }
void dma_channel_acknowledge_irq0(int c) { irq_pend[c] = false; }
void dma_channel_start(int c) { cur = c; }
void dma_channel_set_write_addr(int c, volatile void *w, bool t) { ch[c].base = ch[c].wr = w; }
void dma_channel_set_trans_count(int c, uint32_t n, bool t) { ch[c].reload = n; if (c != cur) ch[c].count = n; }
void irq_set_exclusive_handler(int i, void (*f)(void)) { isr = f; }
absolute_time_t get_absolute_time(void) { return (uint64_t)(tnow * 1e6); } uint32_t to_ms_since_boot(absolute_time_t t) { return t / 1000; }
uint32_t time_us_32(void) { return (uint32_t)(tnow * 1e6) ^ seed; }
void pico_get_unique_board_id_string(char *s, unsigned n) { snprintf(s, n, "FA4E00000000BEEF"); }
void reset_usb_boot(uint32_t a, uint32_t b) { exit(0); }
bool tud_cdc_connected(void) { return !eof; }
static int peeked = -1;
uint32_t tud_cdc_available(void) {
    if (peeked >= 0) return 1;
    struct pollfd p = {0, POLLIN, 0};
    if (eof || poll(&p, 1, 0) <= 0) return 0;
    unsigned char c; if (read(0, &c, 1) != 1) { eof = 1; return 0; }
    peeked = c; return 1;
}
int tud_cdc_read_char(void) { int c = peeked; peeked = -1; return c; }
uint32_t tud_cdc_write_available(void) { return 4096; }
uint32_t tud_cdc_write(const void *b, uint32_t n) { return fwrite(b, 1, n, stdout); }
void tud_cdc_write_flush(void) { fflush(stdout); static int n; if (eof && !adc_on && n++ > 3) exit(0); }
void adc_init(void) {} void adc_gpio_init(int p) {} void adc_fifo_drain(void) {} void adc_select_input(int c) {} void adc_set_round_robin(int m) {}
void adc_fifo_setup(bool a, bool b, int c, bool d, bool e) {} void dma_channel_abort(int c) { if (mock_dma.ch[c].al1_ctrl & 1) fprintf(stderr, "E5 channel %d stopped while enabled\n", c); }
dma_channel_config dma_channel_get_default_config(int c) { dma_channel_config x = {0}; return x; }
void channel_config_set_transfer_data_size(dma_channel_config *c, int s) {} void channel_config_set_read_increment(dma_channel_config *c, bool b) {}
void channel_config_set_write_increment(dma_channel_config *c, bool b) {} void channel_config_set_dreq(dma_channel_config *c, int d) {}
void channel_config_set_chain_to(dma_channel_config *c, int n) {} void dma_channel_set_irq0_enabled(int c, bool b) {} void irq_set_enabled(int i, bool b) {}
void gpio_init(int p) {} void gpio_init_mask(uint32_t m) {} void gpio_set_dir(int p, int d) {} void gpio_set_dir_out_masked(uint32_t m) {} void gpio_xor_mask(uint32_t m) {}
