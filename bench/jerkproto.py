"""Host side of the Pico 2 protocol (firmware/PROTOCOL.md), plus a fake board for testing without hardware."""
import os, re, struct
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
    """The real firmware compiled for this PC (firmware/hosttest), running a simulated board.
    speed 1 = real time; larger is faster, as far as the PC can manage."""
    def __init__(self, seed=0, speed=1, stall=0, ramp=False):
        import subprocess, tempfile
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'firmware', 'hosttest')
        subprocess.run(['make', '-s', '-C', here], check=True)
        self.log = tempfile.NamedTemporaryFile('a')        # every switch change with its true reading index
        env = dict(os.environ, MOCK_SEED=str(seed + 1), MOCK_SPEED=str(speed), MOCK_STALL=str(stall))
        if ramp: env['MOCK_RAMP'] = '1'
        self.proc = subprocess.Popen([os.path.join(here, 'jerk_host')], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.log, bufsize=0, env=env)

    def write(self, line): self.proc.stdin.write((line + '\n').encode())
    def read(self):
        import select
        return os.read(self.proc.stdout.fileno(), 65536) if select.select([self.proc.stdout], [], [], 0.05)[0] else b''
    def close(self):
        self.proc.stdin.close()
        try: self.proc.wait(5)
        except Exception: self.proc.kill()
