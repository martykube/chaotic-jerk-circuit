"""Host side of the Pico 2 protocol (firmware/PROTOCOL.md), plus a fake board for testing without hardware."""
import struct, time, re
import numpy as np

MAGIC = b'\xa5\x5a'
NCH = 3
VID, PID = 0x2E8A, 0x000A


def codes_to_volts(codes):
    """Board-node volts from 16-bit frame values: ADC V = v/65536*3.3, node V = (1.65 - ADC V)/0.5."""
    return (1.65 - np.asarray(codes, float) / 65536.0 * 3.3) / 0.5


def volts_to_codes(v):
    adc = np.clip(1.65 - 0.5 * np.asarray(v, float), 0.0, 3.3 * 4095 / 4096)
    return np.round(np.floor(adc / 3.3 * 4096) * 16).astype(np.uint16)


def parse_state(text):
    return dict(re.findall(r'(\w+)=(\S+)', text))


class Parser:
    """Incremental packet parser; resyncs on the magic bytes."""
    def __init__(self):
        self.buf = bytearray()
        self.bad = 0

    def feed(self, data):
        self.buf += data
        out = []
        while True:
            i = self.buf.find(MAGIC)
            if i < 0:
                self.bad += max(0, len(self.buf) - 1); del self.buf[:-1]; break
            if i:
                self.bad += i; del self.buf[:i]
            if len(self.buf) < 8: break
            typ, flags, n, seq = self.buf[2], self.buf[3], *struct.unpack_from('<HH', self.buf, 4)
            if len(self.buf) < 8 + n: break
            pay = bytes(self.buf[8:8 + n]); del self.buf[:8 + n]
            out.append(decode(chr(typ), flags, seq, pay))
        return out


def decode(typ, flags, seq, pay):
    p = dict(type=typ, flags=flags, seq=seq)
    if typ == 'D':
        first, n = struct.unpack_from('<QH', pay, 0)
        p.update(first=first, frames=np.frombuffer(pay, '<u2', n * NCH, 12).reshape(n, NCH))
    elif typ == 'E':
        raw, rpf, pins, code, stream = struct.unpack_from('<QIBBB', pay, 0)
        p.update(raw=raw, raw_per_frame=rpf, pins=pins, code=chr(code), streaming=stream,
                 sel=pins & 7, cal=pins >> 3 & 1, rst=pins >> 4 & 1, aoff=pins >> 5 & 1)
    else:
        p['text'] = pay.decode('ascii', 'replace')
    return p


def encode(typ, payload, flags=0, seq=0):
    return MAGIC + struct.pack('<BBHH', ord(typ), flags, len(payload), seq & 0xffff) + payload


class Device:
    """A real board on a serial port."""
    def __init__(self, port=None):
        import serial, serial.tools.list_ports
        if port is None:
            ports = [p for p in serial.tools.list_ports.comports() if p.vid == VID and p.pid == PID
                     and (p.product or '').startswith('Chaotic Jerk')]
            if not ports: raise SystemExit('no Chaotic Jerk board found (is the firmware flashed?)')
            if len(ports) > 1: raise SystemExit('several boards: pass --port ' + ' '.join(p.device for p in ports))
            port = ports[0].device
        self.ser = serial.Serial(port, timeout=0.05)
        self.ser.reset_input_buffer()

    def write(self, line): self.ser.write((line + '\n').encode())
    def read(self): return self.ser.read(max(1, self.ser.in_waiting))
    def close(self): self.ser.close()


class FakeDevice:
    """Simulates the firmware: jerk ODE x''' = -A x'' - x' + |x| - 1 in units of RC, RST/CAL/AOFF honoured.
    Wall-clock paced so the host code sees realistic timing."""
    RC = 100e3 * 47e-9
    A = [0.605, 0.571, 0.583, 0.595, 0.625, 0.645, 0.617, 0.833]

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.out = bytearray(); self.seq = 0
        self.pins = 4; self.fs = 5000.0; self.D = 32
        self.stream = False; self.nout = 0; self.state = np.array([-1.0, 0.0, 0.0]) + 0.1 * self.rng.standard_normal(3)
        self.uid = 'FA4E00000000BEEF'

    def _pkt(self, typ, pay, flags=0):
        self.out += encode(typ, pay, flags, self.seq); self.seq += 1

    def _text(self, s): self._pkt('T', s.encode())

    def _statestr(self):
        p = self.pins
        return (f'STATE fw=fake id={self.uid} sel={p & 7} cal={p >> 3 & 1} rst={p >> 4 & 1} aoff={p >> 5 & 1} '
                f'fs={self.fs:.6f} D={self.D} raw={self.fs * 3 * self.D:.3f} div=0 stream={int(self.stream)} '
                f'overflow=0 qdrop=0')

    def _event(self, code):
        raw = int(self.nout * 3 * self.D) if self.stream else 0
        self._pkt('E', struct.pack('<QIBBBB', raw, 3 * self.D, self.pins, ord(code), int(self.stream), 0))

    def write(self, line):
        w = line.split(); c = w[0].upper(); v = int(w[1]) if len(w) > 1 else None
        bit = dict(CAL=3, RST=4, AOFF=5)
        if c in ('ID', 'STATE'): self._text(self._statestr())
        elif c == 'SEL': self.pins = (self.pins & ~7) | v; self._event('S')
        elif c in bit: self.pins = (self.pins & ~(1 << bit[c])) | (v << bit[c]); self._event(c[0])
        elif c == 'RATE': self.fs = float(v); self.D = int(w[2]) if len(w) > 2 else max(1, int(500000 / (3 * v))); self._text(self._statestr())
        elif c == 'RUN':
            self.nrun = v or 0; self.nout = 0; self.stream = True; self.t0 = time.time()
            self._text(self._statestr()); self._event('G')
        elif c == 'STOP':
            self.stream = False; self._text(f'DONE frames={self.nout} overflow=0 qdrop=0')

    def _advance(self, nframes):
        """Plain floats, not numpy: a 3-number RK4 step is several times faster this way, so it keeps up with real time."""
        dt = 1.0 / self.fs / self.RC / 4
        rst, cal = self.pins >> 4 & 1, self.pins >> 3 & 1
        a = 0.0 if self.pins >> 5 & 1 else self.A[self.pins & 7]
        if rst: f = lambda x, y, z: (-50.0 * x, -50.0 * y, -50.0 * z)      # caps shorted, decay to 0
        elif cal: f = lambda x, y, z: (y, z, -1.004)                       # only VREF drives integrator 1
        else: f = lambda x, y, z: (y, z, -a * z - y + abs(x) - 1.0)
        clip = lambda v: min(4.9, max(-3.8, v))
        x, y, z = map(float, self.state)
        out = np.empty((nframes, 3)); h = dt / 2; w = dt / 6
        for k in range(nframes):
            for _ in range(4):
                a1, b1, c1 = f(x, y, z)
                a2, b2, c2 = f(x + h * a1, y + h * b1, z + h * c1)
                a3, b3, c3 = f(x + h * a2, y + h * b2, z + h * c2)
                a4, b4, c4 = f(x + dt * a3, y + dt * b3, z + dt * c3)
                x = clip(x + w * (a1 + 2 * a2 + 2 * a3 + a4))
                y = clip(y + w * (b1 + 2 * b2 + 2 * b3 + b4))
                z = clip(z + w * (c1 + 2 * c2 + 2 * c3 + c4))
            out[k] = x, -y, z                                               # board nodes X, YM = -y, Z
        self.state = np.array([x, y, z])
        return out + 0.002 * self.rng.standard_normal(out.shape)

    def read(self):
        time.sleep(0.01)
        if self.stream:
            due = int((time.time() - self.t0) * self.fs)
            if self.nrun: due = min(due, self.nrun)
            while self.nout < due:
                n = min(64, due - self.nout)
                v = volts_to_codes(self._advance(n))
                self._pkt('D', struct.pack('<QHH', self.nout, n, 0) + v.astype('<u2').tobytes())
                self.nout += n
            if self.nrun and self.nout >= self.nrun:
                self.stream = False; self._text(f'DONE frames={self.nout} overflow=0 qdrop=0')
        b = bytes(self.out); self.out.clear(); return b

    def close(self): pass
