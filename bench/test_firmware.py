#!/usr/bin/env python3
"""Tests the real firmware code (compiled for this PC) against a simulated jerk board. No hardware."""
import sys, time
import numpy as np
from capture import Board, A_NOMINAL
from jerkproto import FakeDevice, Parser, codes_to_volts, parse_state

RC = 100e3 * 47e-9; FAILED = []


def check(name, ok, note=''):
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note else ''), flush=True); FAILED.extend([] if ok else [name])


def board(**kw):
    b = Board.__new__(Board); b.dev = FakeDevice(**kw); b.p = Parser(); b.pending = []; return b


def log(b, tag='PIN'): return [l.split() for l in open(b.dev.log.name) if l.startswith(tag)]


def state(b): return parse_state(b.ask('STATE'))


def attempt(name, f):
    try: return f()
    except Exception as e: check(name, False, f'{type(e).__name__}: {e}')


def rates():
    b = board()
    s = state(b); check('power-up: setting 4, circuit running', (s['sel'], s['cal'], s['rst'], s['aoff']) == ('4', '0', '0', '0') and log(b)[-1][1] == '4')
    for fs in (1000, 5000, 20000, 50000):
        s = parse_state(b.ask(f'RATE {fs}')); check(f'RATE {fs}', abs(float(s['fs']) - fs) < 1e-3 and float(s['raw']) <= 5e5 + 1, f"D={s['D']}")
    for bad in ('SEL 8', 'SEL', 'CAL 2', 'RST', 'AOFF 7', 'RATE 0', 'RATE 5000 5000', 'RATE 1 1', 'NONSENSE', 'x' * 300):
        try: b.ask(bad, timeout=1); check(f'rejects {bad[:20]!r}', False)
        except RuntimeError: check(f'rejects {bad[:20]!r}', True)
        except TimeoutError: check(f'rejects {bad[:20]!r}', False, 'no reply')
    b.close()


def switches():
    """Every switch, while streaming: right pins, and a timestamp matching the true reading index."""
    b = board(speed=3); b.ask('RATE 5000'); rng = np.random.default_rng(0)
    cmds = [(c, int(v)) for c, v in zip(rng.choice(['SEL', 'CAL', 'RST', 'AOFF'], 400), rng.integers(0, 8, 400))]
    cmds = [f'{c} {v if c == "SEL" else v & 1}' for c, v in cmds]
    codes, have, ev, st, fl = b.record(60000, [(0.2 + 0.008 * i, c) for i, c in enumerate(cmds)], 60)
    pins, want = 4, [4]
    for c in cmds:
        k, v = c.split(); bit = dict(CAL=3, RST=4, AOFF=5).get(k)
        pins = (pins & ~7) | int(v) if bit is None else (pins & ~(1 << bit)) | int(v) << bit; want.append(pins)
    check('one event per command, right pattern', list(ev['pins']) == want, f'{len(ev)} events')
    pl = np.array([list(map(int, l[1:])) for l in log(b)]); at = np.round(ev['frame'] * 96).astype(int)
    near = [np.abs(pl[pl[:, 0] == p, 1] - a).min() for p, a in zip(ev['pins'], at)]
    check('switch timestamps', max(near) <= 1, f'worst error {max(near)} readings, 96 per frame')
    check('nothing lost', have.all() and fl == 0 and len(codes) == 60000); b.close()


def settings():
    """Each setting must give the right A, fitted from the data: checks channel order, signs, scale and the switch."""
    b = board(speed=20); b.ask('RATE 5000'); worst = 0
    for sel in range(8):
        b.set(sel=sel, cal=0, aoff=0, rst=1); time.sleep(.05)
        codes, have, ev, st, fl = b.record(60000, [(0.02, 'RST 0')], 60)
        x, ym, z = codes_to_volts(codes[20000:]).T; y = -ym; w = 10; dt = 1 / 5000 / RC
        dz = z[2 * w:] - z[:-2 * w]; I = lambda q: np.convolve(q, np.r_[.5, np.ones(2 * w - 1), .5], 'valid') * dt   # z' integrated
        a = -np.linalg.lstsq(I(z)[:, None], dz - I(np.abs(x) - 1 - y), rcond=None)[0][0]
        worst = max(worst, abs(a - A_NOMINAL[sel])); good = have.all() and fl == 0 and x.std() > .1
        if not good: check(f'setting {sel} data', False, f'missing {(~have).sum()}, flags {fl}, X spread {x.std():.2f} V')
    check('all 8 settings give the right A', worst < .01, f'worst error {worst:.4f}'); b.close()


def calibration():
    b = board(); b.ask('RATE 50000')
    b.set(aoff=1, cal=1, rst=1); time.sleep(.2)
    codes, have, ev, st, fl = b.record(7500, [(0.02, 'RST 0')])
    i = int(ev['frame'][ev['pins'] == 0b101100][0]); z = codes_to_volts(codes)[:, 2]
    slope = np.polyfit(np.arange(400) / 50000, z[i + 20:i + 420], 1)[0] * RC
    check('calibration ramp', abs(slope + 1.004) < .01 and have.all(), f'slope {slope:.3f}, expected -1.004'); b.close()


def stalls():
    """The PC side can't see a stall inside the Pico, so every surviving frame must still carry its true index."""
    b = board(ramp=True, stall=.002, speed=5, seed=3); b.ask('RATE 5000'); codes, have, ev, st, fl = b.record(150000, (), 60)
    i = np.arange(150000)[have]; want = (i[:, None] + [0, 1000, 2000]) % 4096 * 16
    check('Pico falls behind: loss is flagged', (~have).any() and fl & 1, f'{(~have).sum()} frames lost')
    check('Pico falls behind: the rest are in the right place', (codes[have] == want).all(), f'{(codes[have] != want).any(1).sum()} wrong'); b.close()


def stopping():
    b = board(speed=5); b.ask('RATE 5000')
    for _ in range(30): b.ask('RUN'); time.sleep(.02); b.ask('STOP', 'DONE')
    codes, have, ev, st, fl = b.record(20000, (), 30); check('30 quick starts and stops, then a clean run', have.all() and fl == 0)
    check('DMA stopped safely (chip erratum E5)', not log(b, 'E5'), f"{len(log(b, 'E5'))} unsafe stops")
    for what, cmds in (('while streaming', ['SEL 2', 'CAL 1', 'RST 1', 'AOFF 1', 'RUN']), ('while idle', ['SEL 2', 'RST 1'])):
        b = board()
        for c in cmds: b.dev.write(c)
        t = time.time()
        while time.time() - t < .3: b.dev.read()
        b.dev.proc.stdin.close(); t = time.time()
        while b.dev.proc.poll() is None and time.time() - t < 3: b.dev.read()
        ok = b.dev.proc.poll() == 0; b.dev.proc.kill()
        check(f'laptop disconnects {what}: stops, circuit runs on', ok and log(b)[-1][1] == '2', f'stopped {ok}, switches left at {int(log(b)[-1][1]):06b}')


if __name__ == '__main__':
    for f in (rates, switches, settings, calibration, stalls, stopping): attempt(f.__name__, f)
    sys.exit(f'{len(FAILED)} FAILED: {FAILED}' if FAILED else 0)
