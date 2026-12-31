#!/usr/bin/env python3
"""Bench capture for the Chaotic Jerk Circuit (the sequence in the bench guide).

  capture.py id                        board state
  capture.py cal  --board 3            10 calibration ramps at 50 kS/s
  capture.py run  --board 3 --sel 4    5 runs of 62 s at 5 kS/s on mux channel 4
  capture.py session --board 3         calibration + 5 runs x 8 settings (~45 min, unattended)
  add --fake to any of these to exercise the whole path without hardware.

One .npz per run in data/bench/board<N>/: codes (n x 3 uint16: X, YM, Z), events, and a JSON 'meta'.
File names start with the UTC time the RUN or CAL command was sent (YYYYmmdd-HHMMSSZ); meta 'started' is that
time and 'saved' when the file was written (before 2026-12-31 the name and 'started' were the save time, local).
"""
import argparse, datetime, json, os, platform, sys, time
import numpy as np
import roomsensor
from jerkproto import Device, FakeDevice, Parser, codes_to_volts, parse_state

A_NOMINAL = {0: 0.605, 1: 0.571, 2: 0.583, 3: 0.595, 4: 0.625, 5: 0.645, 6: 0.617, 7: 0.833}
HERE = os.path.dirname(os.path.abspath(__file__))


class Board:
    def __init__(self, fake=False, port=None):
        self.dev = FakeDevice() if fake else Device(port)
        self.p = Parser()
        self.pending = []

    def packets(self, timeout=0.2):
        if self.pending:
            got, self.pending = self.pending, []
            return got
        t = time.time() + timeout
        while time.time() < t:
            got = self.p.feed(self.dev.read())
            if got: return got
        return []

    def ask(self, line, want='STATE', timeout=2.0):
        """Send a command; return the first text reply starting with `want` (events are kept)."""
        self.dev.write(line)
        t = time.time() + timeout
        skipped = []
        while time.time() < t:
            got = self.packets()
            for i, pk in enumerate(got):
                if pk['type'] == 'T' and pk['text'].startswith('ERR'): raise RuntimeError(pk['text'])
                if pk['type'] == 'T' and pk['text'].startswith(want):
                    self.pending = got[i + 1:] + self.pending   # keep what came after the reply
                    return pk['text']
                skipped.append(pk)   # replies to earlier switch commands: not needed outside a run
        raise TimeoutError(f'no {want} reply to {line!r}')

    def set(self, **kw):
        for k, v in kw.items():
            self.dev.write(f'{k.upper()} {int(v)}')

    def record(self, nframes, actions=(), timeout_pad=5.0):
        """Stream nframes. `actions` = [(seconds_after_start, command)], sent while streaming."""
        started = datetime.datetime.now().astimezone()
        st = parse_state(self.ask(f'RUN {nframes}'))
        st['started'] = started
        fs = float(st['fs'])
        chunks, firsts, events, flags, t0 = [], [], [], 0, time.time()
        todo = sorted(actions)
        done = False
        deadline = t0 + nframes / fs + timeout_pad
        while not done:
            if time.time() > deadline: self.dev.write('STOP'); raise TimeoutError('run did not finish')
            while todo and time.time() - t0 >= todo[0][0]:
                self.dev.write(todo.pop(0)[1])
            for pk in self.packets(0.05):
                if pk['type'] == 'D':
                    chunks.append(pk['frames']); firsts.append(pk['first']); flags |= pk['flags']
                elif pk['type'] == 'E':
                    events.append(pk); flags |= pk['flags']   # the firmware's flags ride on the next packet of any type
                elif pk['type'] == 'T' and pk['text'].startswith('DONE'):
                    done = True; st['done'] = pk['text']; flags |= pk['flags']
        codes = np.full((nframes, 3), 0, np.uint16)
        have = np.zeros(nframes, bool)
        for f, c in zip(firsts, chunks):
            n = min(len(c), nframes - f)
            codes[f:f + n] = c[:n]; have[f:f + n] = True
        ev = np.array([(e['raw'] / e['raw_per_frame'], e['pins'], ord(e['code'])) for e in events if e['streaming']],
                      dtype=[('frame', 'f8'), ('pins', 'u1'), ('code', 'u1')])
        return codes, have, ev, st, flags

    def close(self): self.dev.close()


def room(args):
    """Room temperature + humidity at the end of the record (SHT45, roomsensor.py); --temp overrides by hand."""
    if args.temp is not None:
        return dict(room_temp_C=args.temp, room_rh_pct=None, room_sensor='manual (--temp)')
    return roomsensor.read(fake=args.fake)


def save(outdir, kind, codes, have, ev, st, flags, args, extra):
    os.makedirs(outdir, exist_ok=True)
    now = datetime.datetime.now().astimezone()
    start = st.get('started') or now   # when RUN/CAL was sent
    meta = dict(kind=kind, board=args.board, board_uid=st.get('id'), fw=st.get('fw'), fs=float(st['fs']),
                D=int(st['D']), raw_rate=float(st['raw']), channels=['X', 'YM', 'Z'],
                channel_time_offset_s=[0.0, 1 / float(st['raw']), 2 / float(st['raw'])],
                volts='node V = (1.65 - code/65536*3.3)/0.5 (nominal; ADC gain/offset not corrected)',
                missing_frames=int((~have).sum()), flags=flags, done=st.get('done'),
                started=start.isoformat(timespec='seconds'), saved=now.isoformat(timespec='seconds'), host=platform.node(),
                notes=args.notes, session=args.session, **room(args), **extra)
    name = f"{start.astimezone(datetime.timezone.utc):%Y%m%d-%H%M%S}Z-{kind}-" + (f"sel{extra['sel']}" if 'sel' in extra else 'cal') + f"-r{extra['rep']}.npz"
    path = os.path.join(outdir, name)
    np.savez_compressed(path, codes=codes, have=have, events=ev, meta=json.dumps(meta))
    x = codes_to_volts(codes[have])
    print(f'  {name}: {len(codes)} frames, missing {meta["missing_frames"]}, '
          f'X {x[:, 0].min():+.2f}..{x[:, 0].max():+.2f} V', flush=True)
    return path


def do_cal(b, args, reps):
    """Integrator calibration: AOFF + CAL, hold RST, release it 20 ms into the run; record 150 ms at 50 kS/s."""
    b.ask(f'RATE {args.cal_fs}')
    for r in range(reps):
        b.set(aoff=1, cal=1, rst=1); time.sleep(0.2)
        nfr = int(0.15 * args.cal_fs)
        codes, have, ev, st, fl = b.record(nfr, actions=[(0.02, 'RST 0')])
        b.set(rst=1)
        save(args.out, 'cal', codes, have, ev, st, fl, args, dict(rep=r))
    b.set(cal=0, aoff=0, rst=0)


def do_runs(b, args, sel, reps):
    b.ask(f'RATE {args.fs}')
    for r in range(reps):
        b.set(sel=sel, cal=0, aoff=0, rst=1); time.sleep(0.2)
        nfr = int(args.secs * args.fs)
        codes, have, ev, st, fl = b.record(nfr, actions=[(0.05, 'RST 0')])
        save(args.out, 'run', codes, have, ev, st, fl, args,
             dict(sel=sel, A_nominal=A_NOMINAL[sel], rep=r, discard_s=2.0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['id', 'cal', 'run', 'session'])
    ap.add_argument('--board', type=int, help='the number written on the board (required except for id)')
    ap.add_argument('--sel', type=int, default=4)
    ap.add_argument('--reps', type=int)
    ap.add_argument('--secs', type=float, default=62.0)
    ap.add_argument('--fs', type=int, default=5000)
    ap.add_argument('--cal-fs', type=int, default=50000)
    ap.add_argument('--temp', type=float, help='room temperature, C, typed by hand (overrides the SHT45 reading)')
    ap.add_argument('--notes', default='')
    ap.add_argument('--session', help='session id stored in every record (default for session: <circuit>-board<N>-<UTC start>)')
    ap.add_argument('--port'); ap.add_argument('--fake', action='store_true')
    ap.add_argument('--out')
    args = ap.parse_args()
    b = Board(args.fake, args.port)
    print(b.ask('STATE'))
    if args.what == 'id': return
    if args.board is None: sys.exit('--board N is required')
    args.out = args.out or os.path.join(HERE, '..', 'data', 'bench' + ('-fake' if args.fake else ''), f'board{args.board}')
    if args.what == 'session' and not args.session:
        args.session = f"jerk-board{args.board}-{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%MZ}"
    if args.session: print('session', args.session)
    r = room(args)
    print(f"room sensor: {r['room_temp_C']} C, {r['room_rh_pct']} %RH ({r['room_sensor']})" if r['room_temp_C'] is not None
          else f"ROOM SENSOR: NONE ({r['room_sensor']}); records get room_temp_C = null", flush=True)
    t0 = time.time()
    if args.what in ('cal', 'session'): do_cal(b, args, args.reps or 10)
    if args.what == 'run': do_runs(b, args, args.sel, args.reps or 5)
    if args.what == 'session':
        for sel in range(8): do_runs(b, args, sel, args.reps or 5)
    print(f'done in {(time.time() - t0) / 60:.1f} min -> {os.path.abspath(args.out)}')
    b.close()


if __name__ == '__main__':
    main()
