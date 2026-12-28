// Chaotic Jerk Circuit - Pico 2 (RP2350) firmware.
//
// - The ADC free-runs round-robin over ADC0..2 (X, YM, Z) near its 500 kS/s limit; DMA ping-pongs two
//   buffers; the main loop averages blocks of D raw readings per channel into one output frame.
//   Output rate fs = 48 MHz / (div+1) / (3 D). The 48 MHz ADC clock comes from the crystal (USB PLL).
// - Switch pins: GP2-4 SEL (mux), GP5 CAL, GP6 RST, GP7 AOFF.
// - Host link: USB CDC. Commands are text lines; everything sent back is a framed packet (PROTOCOL.md).
//
// MIT licence.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hardware/adc.h"
#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/irq.h"
#include "hardware/sync.h"
#include "pico/bootrom.h"
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "tusb.h"

#define FW_VERSION "0.3"
#define PIN_SEL0 2
#define PIN_CAL 5
#define PIN_RST 6
#define PIN_AOFF 7
#define PIN_LED 25
#define NCH 3
#define ADC_CLK_HZ 48000000.0
#define RAW_RATE_MAX 500000.0
#define HALF_MAX 6144            // raw readings per DMA half-buffer
#define FRAMES_PER_PKT 64
#define PKT_HDR 8
#define PKT_MAX (PKT_HDR + 12 + FRAMES_PER_PKT * NCH * 2)
#define QLEN 32

// ---------------------------------------------------------------- state
static uint16_t rawbuf[2][HALF_MAX] __attribute__((aligned(4)));
static int dma_ch[2];
static volatile uint32_t halves_done;
static uint32_t halves_processed;
static uint32_t half_len, frames_per_half;

static uint32_t cfg_fs = 5000, cfg_d = 0;       // requested rate; D = 0 means choose automatically
static uint32_t D = 32;
static double fs_actual, raw_rate;
static bool streaming;
static uint64_t run_frames, frames_out;          // run_frames == 0: until STOP
static uint8_t pins_state;                       // bits 0-2 SEL, 3 CAL, 4 RST, 5 AOFF
static uint8_t pending_flags;                    // bit0 ADC overflow, bit1 USB queue drop
static uint32_t n_overflow, n_qdrop;

// ---------------------------------------------------------------- packet queue
typedef struct { uint16_t len, off; uint8_t b[PKT_MAX]; } pkt_t;
static pkt_t q[QLEN];
static uint32_t q_head, q_tail;                  // head: next to fill, tail: next to send
static uint16_t pkt_seq;

static void dpkt_close(void);
static uint8_t *dpkt;                            // open 'D' packet payload, or NULL

static uint8_t *pkt_begin(uint8_t type, uint16_t payload_len) {
    if (dpkt) dpkt_close();                      // an open data packet occupies q[q_head]: finish it first
    if (q_head - q_tail >= QLEN) { n_qdrop++; pending_flags |= 2; return NULL; }
    pkt_t *p = &q[q_head % QLEN];
    p->b[0] = 0xA5; p->b[1] = 0x5A; p->b[2] = type; p->b[3] = pending_flags;
    p->b[4] = payload_len & 0xff; p->b[5] = payload_len >> 8;
    p->b[6] = pkt_seq & 0xff; p->b[7] = pkt_seq >> 8;
    p->len = PKT_HDR + payload_len; p->off = 0;
    return p->b + PKT_HDR;
}
static void pkt_commit(void) { q_head++; pkt_seq++; pending_flags = 0; }

static void send_text(const char *fmt, ...) {
    char s[200];
    va_list ap; va_start(ap, fmt); int n = vsnprintf(s, sizeof s, fmt, ap); va_end(ap);
    if (n < 0) return;
    if (n >= (int)sizeof s) n = sizeof s - 1;
    uint8_t *p = pkt_begin('T', (uint16_t)n);
    if (!p) return;
    memcpy(p, s, n); pkt_commit();
}

static void put_u16(uint8_t *p, uint16_t v) { p[0] = v; p[1] = v >> 8; }
static void put_u32(uint8_t *p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = v >> (8 * i); }
static void put_u64(uint8_t *p, uint64_t v) { for (int i = 0; i < 8; i++) p[i] = v >> (8 * i); }

static void usb_send(void) {
    while (q_tail != q_head && tud_cdc_connected()) {
        pkt_t *p = &q[q_tail % QLEN];
        uint32_t avail = tud_cdc_write_available();
        if (!avail) break;
        uint32_t n = p->len - p->off;
        if (n > avail) n = avail;
        p->off += tud_cdc_write(p->b + p->off, n);
        if (p->off < p->len) break;
        q_tail++;
    }
    tud_cdc_write_flush();
}

// ---------------------------------------------------------------- data frames
static uint16_t dpkt_n;

static void dpkt_close(void) {
    if (!dpkt) return;
    put_u16(dpkt + 8, dpkt_n);
    q[q_head % QLEN].len = PKT_HDR + 12 + dpkt_n * NCH * 2;
    uint8_t *h = q[q_head % QLEN].b;
    put_u16(h + 4, 12 + dpkt_n * NCH * 2);
    pkt_commit();
    dpkt = NULL;
}

static void emit_frame(const uint16_t v[NCH]) {
    if (!dpkt) {
        dpkt = pkt_begin('D', 12 + FRAMES_PER_PKT * NCH * 2);
        if (!dpkt) { frames_out++; return; }     // dropped; the frame index gap tells the host
        put_u64(dpkt, frames_out); put_u16(dpkt + 10, 0);
        dpkt_n = 0;
    }
    uint8_t *f = dpkt + 12 + dpkt_n * NCH * 2;
    for (int c = 0; c < NCH; c++) put_u16(f + 2 * c, v[c]);
    frames_out++;
    if (++dpkt_n == FRAMES_PER_PKT) dpkt_close();
}

// ---------------------------------------------------------------- ADC + DMA
static void dma_isr(void) {
    for (int i = 0; i < 2; i++) {
        if (dma_channel_get_irq0_status(dma_ch[i])) {
            dma_channel_acknowledge_irq0(dma_ch[i]);
            dma_channel_set_write_addr(dma_ch[i], rawbuf[i], false);
            dma_channel_set_trans_count(dma_ch[i], half_len, false);
            halves_done++;
        }
    }
}

static void choose_rate(void) {
    uint32_t dmax = (uint32_t)(RAW_RATE_MAX / (NCH * (double)cfg_fs));
    if (dmax < 1) dmax = 1;
    if (dmax > HALF_MAX / NCH) dmax = HALF_MAX / NCH;
    D = cfg_d ? cfg_d : dmax;
    if (!cfg_d)   // prefer a D that gives an integer ADC divider (no fractional-divider jitter)
        for (uint32_t d = dmax; d >= (dmax + 1) / 2 && d >= 1; d--) {
            double tot = (double)NCH * d * cfg_fs;
            double r = ADC_CLK_HZ / tot;
            if (r == (double)(uint32_t)r) { D = d; break; }
        }
    double div = ADC_CLK_HZ / ((double)NCH * D * cfg_fs) - 1.0;
    if (div < 95.0) div = 95.0;
    adc_set_clkdiv((float)div);
    uint32_t reg = adc_hw->div;                  // INT in 23:8, FRAC in 7:0
    raw_rate = ADC_CLK_HZ / (1.0 + reg / 256.0);
    fs_actual = raw_rate / (NCH * D);
    frames_per_half = HALF_MAX / (NCH * D);
    half_len = frames_per_half * NCH * D;
}

// RP2350 erratum E5: a channel stopped while still enabled can restart itself or its partner, so disable both first.
static void dma_stop(void) {
    for (int i = 0; i < 2; i++) hw_clear_bits(&dma_hw->ch[dma_ch[i]].al1_ctrl, DMA_CH0_CTRL_TRIG_EN_BITS);
    for (int i = 0; i < 2; i++) dma_channel_abort(dma_ch[i]);
    for (int i = 0; i < 2; i++) dma_channel_acknowledge_irq0(dma_ch[i]);
}

static void adc_start(void) {
    adc_run(false);
    dma_stop();
    adc_fifo_drain();
    adc_select_input(0);
    adc_set_round_robin(0x7);
    adc_fifo_setup(true, true, 1, false, false);
    for (int i = 0; i < 2; i++) {
        dma_channel_config c = dma_channel_get_default_config(dma_ch[i]);
        channel_config_set_transfer_data_size(&c, DMA_SIZE_16);
        channel_config_set_read_increment(&c, false);
        channel_config_set_write_increment(&c, true);
        channel_config_set_dreq(&c, DREQ_ADC);
        channel_config_set_chain_to(&c, dma_ch[1 - i]);
        dma_channel_configure(dma_ch[i], &c, rawbuf[i], &adc_hw->fifo, half_len, false);
        dma_channel_acknowledge_irq0(dma_ch[i]);
    }
    halves_done = halves_processed = 0;
    frames_out = 0;
    dpkt = NULL;
    dma_channel_start(dma_ch[0]);
    adc_run(true);
    streaming = true;
}

static void adc_stop(void) {
    adc_run(false);
    dma_stop();
    adc_fifo_drain();
    adc_set_round_robin(0);
    dpkt_close();
    streaming = false;
}

// Raw reading index right now (to within a reading); used to timestamp switch events. Call with interrupts
// off: a half-buffer that finished but whose interrupt is still waiting is counted here.
// (Ported from the Lorenz firmware: the old retry loop could not see a pending half and dated the event a half early.)
static uint64_t raw_index_now(void) {
    uint32_t h = halves_done;
    if (dma_channel_get_irq0_status(dma_ch[h & 1])) h++;
    uint32_t rem = dma_hw->ch[dma_ch[h & 1]].transfer_count & 0x0fffffff;
    return (uint64_t)h * half_len + (half_len - rem);
}

static void process(void) {
    while (halves_processed < halves_done) {
        uint32_t p = halves_processed;
        if (halves_done - p >= 2) {              // fell behind: this buffer is being overwritten
            n_overflow++; pending_flags |= 1;
            halves_processed = halves_done - 1;
            frames_out = (uint64_t)halves_processed * frames_per_half;
            dpkt_close();
            continue;
        }
        const uint16_t *b = rawbuf[p & 1];
        for (uint32_t k = 0; k < frames_per_half; k++) {
            uint32_t s[NCH] = {0};
            const uint16_t *r = b + k * NCH * D;
            for (uint32_t j = 0; j < D; j++)
                for (int c = 0; c < NCH; c++) s[c] += r[j * NCH + c] & 0x0fff;
            uint16_t v[NCH];
            for (int c = 0; c < NCH; c++) v[c] = (uint16_t)((s[c] << 4) / D);   // 16-bit: 12 bits x 16
            emit_frame(v);
            if (run_frames && frames_out >= run_frames) {
                adc_stop();
                send_text("DONE frames=%llu overflow=%lu qdrop=%lu", (unsigned long long)frames_out,
                          (unsigned long)n_overflow, (unsigned long)n_qdrop);
                return;
            }
        }
        halves_processed = p + 1;
        if (halves_done - halves_processed >= 2) { n_overflow++; pending_flags |= 1; }
    }
}

// ---------------------------------------------------------------- switches
static void apply_pins(void) {
    // GP2-4 SEL, GP5 CAL, GP6 RST, GP7 AOFF = pins_state bits 0-5: all six change on the same clock edge
    gpio_put_masked(0x3fu << PIN_SEL0, (uint32_t)(pins_state & 0x3f) << PIN_SEL0);
}

static void set_pins(uint8_t ns, char code) {
    uint32_t irq = save_and_disable_interrupts();     // the switch and its timestamp belong together
    pins_state = ns;
    apply_pins();
    uint64_t idx = streaming ? raw_index_now() : 0;
    restore_interrupts(irq);
    uint8_t *p = pkt_begin('E', 16);
    if (!p) return;
    put_u64(p, idx);
    put_u32(p + 8, NCH * D);                     // raw readings per output frame
    p[12] = pins_state; p[13] = (uint8_t)code; p[14] = streaming; p[15] = 0;
    pkt_commit();
}

// ---------------------------------------------------------------- commands
static void state_text(void) {
    char id[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    pico_get_unique_board_id_string(id, sizeof id);
    send_text("STATE fw=%s id=%s sel=%u cal=%u rst=%u aoff=%u fs=%.6f D=%lu raw=%.3f div=%lu stream=%u "
              "overflow=%lu qdrop=%lu",
              FW_VERSION, id, pins_state & 7, (pins_state >> 3) & 1, (pins_state >> 4) & 1, (pins_state >> 5) & 1,
              fs_actual, (unsigned long)D, raw_rate, (unsigned long)adc_hw->div, streaming,
              (unsigned long)n_overflow, (unsigned long)n_qdrop);
}

static void command(char *line) {
    char *cmd = strtok(line, " \t\r");
    if (!cmd) return;
    char *a1 = strtok(NULL, " \t\r"), *a2 = strtok(NULL, " \t\r");
    for (char *c = cmd; *c; c++) if (*c >= 'a' && *c <= 'z') *c -= 32;
    int v = a1 ? atoi(a1) : -1;

    if (!strcmp(cmd, "ID") || !strcmp(cmd, "STATE")) state_text();
    else if (!strcmp(cmd, "SEL") && v >= 0 && v <= 7) set_pins((pins_state & ~7) | v, 'S');
    else if (!strcmp(cmd, "CAL") && (v == 0 || v == 1)) set_pins((pins_state & ~(1 << 3)) | (v << 3), 'C');
    else if (!strcmp(cmd, "RST") && (v == 0 || v == 1)) set_pins((pins_state & ~(1 << 4)) | (v << 4), 'R');
    else if (!strcmp(cmd, "AOFF") && (v == 0 || v == 1)) set_pins((pins_state & ~(1 << 5)) | (v << 5), 'A');
    else if (!strcmp(cmd, "RATE") && v > 0 && !streaming) {
        int d = a2 ? atoi(a2) : 0;
        if (d < 0 || d > HALF_MAX / NCH || (d && ADC_CLK_HZ / ((double)NCH * d * v) > 65535)) { send_text("ERR RATE"); return; }
        cfg_fs = v; cfg_d = d;
        choose_rate(); state_text();
    } else if (!strcmp(cmd, "RUN") && !streaming) {
        run_frames = a1 ? strtoull(a1, NULL, 10) : 0;
        n_overflow = n_qdrop = 0;
        state_text();
        adc_start();
        set_pins(pins_state, 'G');               // event at frame 0 with the starting switch state
    } else if (!strcmp(cmd, "STOP")) {
        if (streaming) adc_stop();
        send_text("DONE frames=%llu overflow=%lu qdrop=%lu", (unsigned long long)frames_out,
                  (unsigned long)n_overflow, (unsigned long)n_qdrop);
    } else if (!strcmp(cmd, "BOOT")) {
        reset_usb_boot(0, 0);                    // to the UF2 bootloader, for reflashing
    } else send_text("ERR %s", cmd);
}

static void read_commands(void) {
    static char line[96];
    static uint32_t n;
    while (tud_cdc_available()) {
        int ch = tud_cdc_read_char();
        if (ch < 0) break;
        if (ch == '\n' || ch == '\r') { if (n) { line[n] = 0; command(line); n = 0; } }
        else if (n < sizeof line - 1) line[n++] = (char)ch;
    }
}

// ---------------------------------------------------------------- main
int main(void) {
    for (int p = PIN_SEL0; p <= PIN_AOFF; p++) { gpio_init(p); gpio_set_dir(p, GPIO_OUT); }
    gpio_init(PIN_LED); gpio_set_dir(PIN_LED, GPIO_OUT);
    pins_state = 4;                              // SEL 4 (A = 0.61, most robustly chaotic), running
    apply_pins();

    adc_init();
    for (int i = 0; i < NCH; i++) adc_gpio_init(26 + i);
    dma_ch[0] = dma_claim_unused_channel(true);
    dma_ch[1] = dma_claim_unused_channel(true);
    irq_set_exclusive_handler(DMA_IRQ_0, dma_isr);
    dma_channel_set_irq0_enabled(dma_ch[0], true);
    dma_channel_set_irq0_enabled(dma_ch[1], true);
    irq_set_enabled(DMA_IRQ_0, true);
    choose_rate();

    tud_init(0);
    uint32_t t_led = 0;
    while (true) {
        tud_task();
        read_commands();
        if (streaming) process();
        if (!tud_cdc_connected()) {              // laptop closed the port: stop, release CAL, RST and AOFF, keep SEL
            if (streaming) adc_stop();
            if (pins_state & ~7) set_pins(pins_state & 7, 'N');
            q_tail = q_head;                     // nobody is left to read the queue
        }
        usb_send();
        uint32_t now = to_ms_since_boot(get_absolute_time());
        if (now - t_led > (streaming ? 100u : 1000u)) { gpio_xor_mask(1u << PIN_LED); t_led = now; }
    }
}
