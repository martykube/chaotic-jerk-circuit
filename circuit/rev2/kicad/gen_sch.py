"""Generate the jerk-circuit KiCad 9 schematic (net-label style) from a Python netlist.
Every pin gets a short wire stub and a local label; unused pins get no-connect flags.
Run:  python3 gen_sch.py  ->  jerk.kicad_sch ; then kicad-cli sch erc / export netlist to verify."""
import re, uuid
SYM = '/usr/share/kicad/symbols/'
NS = uuid.UUID('6b1d0000-0000-4000-8000-00000000cafe')
def U(*k): return str(uuid.uuid5(NS, '/'.join(map(str, k))))
PROJ = 'jerk'; ROOT = U('root')

def block(s, start):
    d = 0; j = start
    while True:
        c = s[j]; d += c == '('; d -= c == ')'; j += 1
        if d == 0: return s[start:j]
_cache = {}
def libsym(lib, name):
    """Return (flattened symbol text named 'lib:name', pins dict unit->[(num,name,type,x,y,ang)])."""
    key = (lib, name)
    if key in _cache: return _cache[key]
    s = open(SYM + lib + '.kicad_sym').read()
    blk = block(s, s.index(f'(symbol "{name}"\n') if f'(symbol "{name}"\n' in s else s.index(f'(symbol "{name}"'))
    ext = re.search(r'\(extends "([^"]+)"\)', blk)
    if ext:
        parent = ext.group(1)
        pblk = block(s, s.index(f'(symbol "{parent}"'))
        # child's properties override parent's
        props = dict(re.findall(r'\(property "([^"]+)" ("(?:[^"\\]|\\.)*")', blk))
        pblk = re.sub(r'\(property "([^"]+)" ("(?:[^"\\]|\\.)*")',
                      lambda m: f'(property "{m.group(1)}" {props.get(m.group(1), m.group(2))}', pblk)
        pblk = pblk.replace(f'(symbol "{parent}_', f'(symbol "{name}_')
        blk = pblk.replace(f'(symbol "{parent}"', f'(symbol "{name}"', 1)
    text = blk.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    pins = {}
    for m in re.finditer(r'\(symbol "' + re.escape(name) + r'_(\d+)_(\d+)"', blk):
        sub = block(blk, m.start()); unit = int(m.group(1))
        for p in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s+\(length [\d.]+\)(?:\s+\(hide yes\))?\s+\(name "([^"]*)".*?\(number "([^"]*)"', sub, re.S):
            pins.setdefault(unit, []).append((p.group(6), p.group(5), p.group(1), float(p.group(2)), float(p.group(3)), int(p.group(4))))
    _cache[key] = (text, pins); return text, pins

def body_box(lib, name, unit):
    """Body extents (x0, y0, x1, y1) in schematic orientation (y down) from the unit's graphics (+ common unit 0)."""
    text, _ = libsym(lib, name); xs, ys = [], []
    for m in re.finditer(r'\(symbol "[^"]*_(\d+)_\d+"', text):
        if int(m.group(1)) not in (0, unit): continue
        sub = block(text, m.start())
        sub = re.sub(r'\(pin .*?\(number "[^"]*"[^)]*\)[^)]*\)\)', '', sub, flags=re.S)
        for q in re.finditer(r'\((?:start|end|xy|center) ([-\d.]+) ([-\d.]+)\)', sub): xs.append(float(q.group(1))); ys.append(-float(q.group(2)))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None

def field_spots(lib, name, unit, upins, nets, ref, value):
    """Reference above the body, value below, each at the first spot clear of vertical pin stubs + labels on that side."""
    bb = body_box(lib, name, unit)
    if bb is None: return None
    x0, y0, x1, y1 = bb; cw = 1.1                     # approx char width (mm) at 1.27 font
    bands = []                                          # x-ranges blocked above (side -1) / below (+1)
    for n, nm, typ, px, py, ang in upins:
        if ang in (90, 270):
            sd = 1 if ang == 90 else -1               # pin direction 90 = points up, so it sits below the body
            bands.append((sd, px - 2.8, px + 2.8))   # stub + pin number + label
    def free(sd, xa, xb): return not any(b[0] == sd and b[1] < xb and xa < b[2] for b in bands)
    def pick(sd, txt):
        w = len(txt) * cw; y = (y0 - 1.6) if sd < 0 else (y1 + 2.6)
        for xa, j in (((x0 + x1) / 2 - w / 2, ''), (x0, ' (justify left)'), (x1 - w, ' (justify right)'), (x1 + 1.0, ' (justify left)')):
            xb = xa + w
            if free(sd, xa, xb):
                ax = {'': (x0 + x1) / 2, ' (justify left)': xa, ' (justify right)': x1}[j]
                return ax, y, j
        return None
    r = pick(-1, ref) or pick(1, ref); v = pick(1, value) or pick(-1, value)
    if r and v and abs(r[1] - v[1]) < 1: v = (v[0], v[1] + 1.8, v[2])
    return r, v

parts = []   # dicts: ref, lib, name, unit, x, y, value, fp, lcsc, nets{pin:net}
SX, SY = 1.45, 1.2   # spread the layout so labels and fields don't collide (positions only; nets unchanged)
def P(ref, lib, name, x, y, value, fp='', nets=None, unit=1, lcsc='', note=''):
    g = 2.54; x = round(x*SX/g)*g; y = round(y*SY/g)*g
    parts.append(dict(ref=ref, lib=lib, name=name, unit=unit, x=x, y=y, value=value, fp=fp, nets=nets or {}, lcsc=lcsc, note=note))
texts = []
def T(x, y, s, size=2.0): texts.append((x*SX, y*SY, s, size))

R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'
SO14 = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'; SO16 = 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'
LCSC = {'100k 0.1%': 'C860056', '49.9k 0.1%': 'C705780', '249k 0.1%': 'C705752', '178k 0.1%': 'C2441185', '160k 0.1%': 'C2692871',
  '120k 0.1%': 'C136959', '75k 0.1%': 'C723587', '71.5k 0.1%': 'C278547', '68.1k 0.1%': 'C861521', '54.9k 0.1%': 'C728593', '51.1k 0.1%': 'C849796',
  '10k 0.1%': 'C95204', '5.1k 0.1%': 'C328432', '2k 0.1%': 'C728588', '20k 0.1%': 'C328424', '4.7k 1%': 'C23162', '15k 1%': 'C177614', '11.8k 1%': 'C22861', '1k 1%': 'C21190', '220k 1%': 'C22961', '100k 1%': 'C25803',
  '0R ': 'C21189', '100n': 'C14663', '4.7n': 'C343870', '1u': 'C91186', '4.7u': 'C7472969', '10u': 'C15850'}
def R(ref, x, y, val, a, b, lcsc='', tol='0.1%'): P(ref, 'Device', 'R', x, y, f'{val} {tol}', R0603, {'1': a, '2': b}, lcsc=lcsc or LCSC.get(f'{val} {tol}', 'TBD'))
def C(ref, x, y, val, a, b, fp=C0603, lcsc=''): P(ref, 'Device', 'C', x, y, val, fp, {'1': a, '2': b}, lcsc=lcsc or LCSC.get(val, 'TBD'))
OPA = dict(lib='Amplifier_Operational', name='TL074')

# ---------------- core: three integrators + inverter (U1) ----------------
T(20, 20, 'Jerk core:  dz/dt = -(1/RC)[A z + y + x - 2 max(x,0) + V0]   =>   x\'\'\' = -A x\'\' - x\' + |x| - 1   (V0 = 1 V unit, RC = 100k x 47n = 4.7 ms)', 2.2)
P('U1', **OPA, x=75, y=50, value='OPA4171AIDR', fp=SO14, unit=1, nets={'3': 'GND', '2': 'N1', '1': 'Z'}, lcsc='C46269')
C('C1', 75, 35, '47n C0G 1%', 'N1', 'Z', C1206, 'C1864482')
R('R1', 32, 45, '100k', 'YP', 'S1'); R('R2', 42, 45, '100k', 'X', 'S2'); R('R3', 52, 45, '49.9k', 'HW', 'S3'); R('R4', 20, 45, '249k', 'VREF', 'N1')
P('U1', **OPA, x=110, y=50, value='OPA4171AIDR', fp=SO14, unit=2, nets={'5': 'GND', '6': 'N2', '7': 'YM'}, lcsc='C46269')
C('C2', 110, 35, '47n C0G 1%', 'N2', 'YM', C1206, 'C1864482'); R('R5', 92, 45, '100k', 'Z', 'N2')
P('U1', **OPA, x=160, y=50, value='OPA4171AIDR', fp=SO14, unit=3, nets={'10': 'GND', '9': 'N3', '8': 'X'}, lcsc='C46269')
C('C3', 160, 35, '47n C0G 1%', 'N3', 'X', C1206, 'C1864482'); R('R6', 142, 45, '100k', 'YM', 'N3')
P('U1', **OPA, x=210, y=50, value='OPA4171AIDR', fp=SO14, unit=4, nets={'12': 'GND', '13': 'N4', '14': 'YP'}, lcsc='C46269')
R('R7', 192, 45, '10k', 'YM', 'N4'); R('R8', 210, 35, '10k', 'N4', 'YP')
P('U1', **OPA, x=250, y=50, value='OPA4171AIDR', fp=SO14, unit=5, nets={'4': '+5VA', '11': '-5V'}, lcsc='C46269')
C('C4', 262, 45, '100n', '+5VA', 'GND'); C('C5', 270, 45, '100n', '-5V', 'GND')

# ---------------- A select: 8 precision resistors + mux (U3) ----------------
T(20, 85, 'A select: R(A) = 100k/A, Z -> 74HC4051 -> U1A sum node (AOFF disables)', 2.0)
AV = [('160k', '5.1k'), ('100k', '75k'), ('100k', '71.5k'), ('100k', '68.1k'), ('160k', None), ('100k', '54.9k'), ('160k', '2k'), ('120k', None)]
for i, (va, vb) in enumerate(AV):
    if vb is None: R(f'RA{i}', 25 + 14*i, 100, va, 'Z', f'MX{i}')
    else:
        R(f'RA{i}', 25 + 14*i, 95, va, 'Z', f'MA{i}'); R(f'RB{i}', 25 + 14*i, 116, vb, f'MA{i}', f'MX{i}')
mx = {'13': 'MX0', '14': 'MX1', '15': 'MX2', '12': 'MX3', '1': 'MX4', '5': 'MX5', '2': 'MX6', '4': 'MX7',
      '3': 'N1', '11': 'SEL0', '10': 'SEL1', '9': 'SEL2', '6': 'AOFF', '7': '-5V', '8': 'GND', '16': '3V3'}
P('U3', 'Analog_Switch', 'CD4051B', 160, 115, '74HC4051', SO16, mx, lcsc='C507180')
C('C6', 185, 100, '100n', '3V3', 'GND'); C('C7', 195, 100, '100n', '-5V', 'GND')

# ---------------- |x| via precision half-wave (U2A) ----------------
T(215, 85, '|x| term: HW = -max(X,0), precision half-wave', 2.0)
P('U2', **OPA, x=245, y=110, value='OPA4171AIDR', fp=SO14, unit=1, nets={'3': 'GND', '2': 'N5', '1': 'O5'}, lcsc='C46269')
R('R9', 225, 100, '10k', 'X', 'N5'); R('R10', 245, 95, '10k', 'N5', 'HW')
P('D1', 'Diode', '1N4148W', 268, 100, '1N4148W', 'Diode_SMD:D_SOD-123', {'2': 'O5', '1': 'N5'}, lcsc='C81598')
P('D2', 'Diode', '1N4148W', 268, 120, '1N4148W', 'Diode_SMD:D_SOD-123', {'2': 'HW', '1': 'O5'}, lcsc='C81598')

# ---------------- ADC level shifters (U2B-D) + clamps ----------------
T(20, 150, 'ADC level shift: out = 1.65 V - 0.5*in; 1k + BAT54S clamp; 4.7n anti-alias', 2.0)
for k, (unit, sig, inp, n, out, adc, pins) in enumerate([
        (2, 'X', 'X', 'N6', 'AO0', 'ADC0', ('5', '6', '7')),
        (3, 'YM', 'YM', 'N7', 'AO1', 'ADC1', ('10', '9', '8')),
        (4, 'Z', 'Z', 'N8', 'AO2', 'ADC2', ('12', '13', '14'))]):
    x0 = 45 + 85*k
    P('U2', **OPA, x=x0, y=175, value='OPA4171AIDR', fp=SO14, unit=unit, nets={pins[0]: 'VB', pins[1]: n, pins[2]: out}, lcsc='C46269')
    R(f'R{11+3*k}', x0-20, 168, '20k', inp, n); R(f'R{12+3*k}', x0, 160, '10k', n, out)
    R(f'R{13+3*k}', x0+20, 168, '1k', out, adc, tol='1%')
    P(f'D{3+k}', 'Diode', 'BAT54S', x0+35, 185, 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', {'1': 'GND', '2': '3V3', '3': adc}, lcsc='C408389')
    C(f'C{8+k}', x0+50, 185, '4.7n', adc, 'GND')
P('U2', **OPA, x=280, y=175, value='OPA4171AIDR', fp=SO14, unit=5, nets={'4': '+5VA', '11': '-5V'}, lcsc='C46269')
C('C11', 295, 170, '100n', '+5VA', 'GND'); C('C12', 305, 170, '100n', '-5V', 'GND')

# ---------------- reference ----------------
T(20, 215, 'Reference: LM4040 2.5 V; V0 = 2.5 V*100k/249k = 1.004 V; VB = 2.5*11.8k/26.8k = 1.10 V', 2.0)
R('R20', 40, 235, '4.7k', '+5VA', 'VREF', tol='1%')
P('U5', 'Reference_Voltage', 'LM4040DBZ-2.5', 60, 245, 'LM4040AIM3-2.5', 'Package_TO_SOT_SMD:SOT-23', {'1': 'VREF', '2': 'GND'}, lcsc='C111866')
C('C13', 75, 245, '100n', 'VREF', 'GND')
R('R21', 95, 235, '15k', 'VREF', 'VB', tol='1%'); R('R22', 95, 255, '11.8k', 'VB', 'GND', tol='1%')
C('C14', 108, 255, '100n', 'VB', 'GND')

# ---------------- power ----------------
T(150, 215, 'Power: VBUS -> ferrite -> +5VA; LM27761 -> net -5V, regulated to -3.9 V (VOUT = -1.22*(R23+R24)/R24 = -3.9 V, TI SNVSA85 Eq. 5)', 2.0)
P('FB1', 'Device', 'FerriteBead', 160, 240, '600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VBUS', '2': '+5VA'}, lcsc='C1017')
C('C15', 180, 240, '10u', '+5VA', 'GND', C0805)
P('#FLG1', 'power', 'PWR_FLAG', 188, 232, 'PWR_FLAG', '', {'1': '+5VA'})
P('U4', 'Regulator_SwitchedCapacitor', 'LM27761', 220, 250, 'LM27761DSGR', 'Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
  {'1': 'VBUS', '6': 'VBUS', '8': 'CP+', '7': 'CP-', '2': 'GND', '9': 'GND', '4': '-5V', '5': 'VFB', '3': 'CPOUT'}, lcsc='C129351')
C('C16', 195, 245, '4.7u', 'VBUS', 'GND', C0805); C('C17', 200, 262, '1u', 'CP+', 'CP-', C0805)
C('C18', 245, 262, '4.7u', 'CPOUT', 'GND', C0805); C('C19', 255, 250, '4.7u', '-5V', 'GND', C0805)
R('R23', 265, 245, '220k', '-5V', 'VFB', tol='1%'); R('R24', 275, 255, '100k', 'VFB', 'GND', tol='1%')


# ---------------- calibration + reset switches (U6, U7: 74HC4053) ----------------
T(20, 280, 'CAL (U6): R1-R3 to GND instead of N1, with AOFF high -> U1A ramps on VREF only; fit Z, YM, X ramps -> C1, C2, C3', 2.0)
T(20, 286, 'RST (U7): shorts C1-C3 -> all integrators at 0; release = known initial state for every run', 2.0)
sw3 = {'7': '-5V', '8': 'GND', '16': '3V3', '6': 'GND'}
P('U6', 'Analog_Switch', 'CD4053B', 60, 315, '74HC4053', SO16, dict(sw3, **{'11': 'CAL', '10': 'CAL', '9': 'CAL',
  '14': 'S1', '12': 'N1', '13': 'GND', '15': 'S2', '2': 'N1', '1': 'GND', '4': 'S3', '5': 'N1', '3': 'GND'}), lcsc='C507178')
P('U7', 'Analog_Switch', 'CD4053B', 160, 315, '74HC4053', SO16, dict(sw3, **{'11': 'RST', '10': 'RST', '9': 'RST',
  '14': 'N1', '13': 'Z', '15': 'N2', '1': 'YM', '4': 'N3', '3': 'X'}), lcsc='C507178')
C('C20', 85, 305, '100n', '3V3', 'GND'); C('C21', 92, 305, '100n', '-5V', 'GND')
C('C22', 185, 305, '100n', '3V3', 'GND'); C('C23', 192, 305, '100n', '-5V', 'GND')
R('R26', 230, 300, '100k', 'CAL', 'GND', tol='1%'); R('R27', 240, 300, '100k', 'RST', 'GND', tol='1%'); R('R28', 250, 300, '100k', 'AOFF', 'GND', tol='1%')
T(220, 290, 'Pull-downs: default = running (CAL, RST, AOFF low)', 1.6)

# ---------------- Pico 2 + test header + holes ----------------
R('R25', 320, 140, '0R', 'AGND', 'GND', tol='')  # Pico AGND tied to GND at one point
pico = {'31': 'ADC0', '32': 'ADC1', '34': 'ADC2', '33': 'AGND', '4': 'SEL0', '5': 'SEL1', '6': 'SEL2', '7': 'CAL', '9': 'RST', '10': 'AOFF',
        '40': 'VBUS', '36': '3V3', '3': 'GND', '8': 'GND', '13': 'GND', '18': 'GND', '23': 'GND', '28': 'GND', '38': 'GND'}
P('A1', 'MCU_Module', 'RaspberryPi_Pico', 340, 100, 'Raspberry Pi Pico 2', 'Module:RaspberryPi_Pico_Common_SMD', pico, lcsc='C41407547')
T(310, 50, 'Pico 2: USB power, 3-ch ADC; GP2-4 A select, GP5 CAL, GP6 RST, GP7 AOFF', 2.0)
P('J1', 'Connector_Generic', 'Conn_01x10', 340, 175, 'Scope/test', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical',
  {'1': 'X', '2': 'YM', '3': 'Z', '4': 'YP', '5': 'HW', '6': 'VREF', '7': '+5VA', '8': '-5V', '9': 'GND', '10': 'GND'}, lcsc='C492409')
for i in range(4):
    P(f'H{i+1}', 'Mechanical', 'MountingHole', 320 + 10*i, 210, 'M3', 'MountingHole:MountingHole_3.2mm_M3')

# ---------------- emit ----------------
def fmt(v): return f'{v:.4f}'.rstrip('0').rstrip('.')
out = [f'(kicad_sch (version 20250114) (generator "gen_sch.py") (generator_version "9.0") (uuid "{ROOT}") (paper "A2")',
       '(title_block (title "Chaotic jerk circuit: saddle-focus benchmark board") (date "2027-01-02") (rev "rev 2") (comment 1 "x\'\'\' = -A x\'\' - x\' + |x| - 1; open hardware (CERN-OHL-S)"))',
       '(lib_symbols']
seen = set()
for p in parts:
    k = (p['lib'], p['name'])
    if k not in seen:
        seen.add(k); out.append(libsym(*k)[0])
out.append(')')
nc_types = {'no_connect'}
for p in parts:
    text, pins = libsym(p['lib'], p['name'])
    sid = U(p['ref'], p['unit'])
    hide = ' (hide yes)'
    upins = pins.get(p['unit'], []) + pins.get(0, [])
    # two-pin vertical parts (R, C, ferrite): reference and value beside the body, clear of the pin stubs and labels
    side = len(upins) == 2 and all(a in (90, 270) for *_, a in upins)
    below = len(upins) == 3 and any(a == 90 for *_, a in upins)   # small 3-pin part (BAT54S) with a pin hanging below: both fields above
    rdx, rdy, vdx, vdy, j = ((2.0, -0.8, 2.0, 1.6, ' (justify left)') if side else
                             (0, -6.5, 0, -4.2, '') if below else (0, -4, 0, 4, ''))
    if p['name'] == 'FerriteBead': rdx = vdx = 3.2                   # diagonal body is wider than a resistor
    if p['ref'].startswith('#FLG'): rdx, rdy, vdx, vdy = 0, -5.6, 0, -3.6   # label hangs below the flag, so text goes above
    rj = vj = j
    if not side and not below and not p['ref'].startswith(('#', 'H')):
        fs = field_spots(p['lib'], p['name'], p['unit'], upins, p['nets'], p['ref'], p['value'])
        if fs and fs[0] and fs[1]:
            (rx, ry, rj), (vx, vy, vj) = fs; rdx, rdy, vdx, vdy = rx, ry, vx, vy
    props = [('Reference', p['ref'], rdx, rdy), ('Value', p['value'], vdx, vdy), ('Footprint', p['fp'], 0, 0), ('Datasheet', '', 0, 0), ('Description', '', 0, 0)]
    if p['lcsc']: props.append(('LCSC', p['lcsc'], 0, 0))
    ps = ' '.join(f'(property "{k}" "{v}" (at {fmt(p["x"]+dx)} {fmt(p["y"]+dy)} 0) (effects (font (size 1.27 1.27)){rj if k == "Reference" else vj if k == "Value" else ""}{"" if k in ("Reference","Value") else hide}))' for k, v, dx, dy in props)
    pinuu = ' '.join(f'(pin "{n}" (uuid "{U(p["ref"], p["unit"], "pin", n)}"))' for n, *_ in upins)
    ref = p['ref']; isflag = ref.startswith('#')
    out.append(f'(symbol (lib_id "{p["lib"]}:{p["name"]}") (at {fmt(p["x"])} {fmt(p["y"])} 0) (unit {p["unit"]}) (exclude_from_sim no) (in_bom {"no" if isflag or ref.startswith("H") else "yes"}) (on_board {"no" if isflag else "yes"}) (dnp no) (uuid "{sid}") {ps} {pinuu} '
               f'(instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit {p["unit"]})))))')
    done = set()
    for n, nm, typ, px, py, ang in upins:
        ax, ay = p['x'] + px, p['y'] - py
        if (ax, ay) in done: continue   # stacked GND pins on the Pico
        done.add((ax, ay))
        net = p['nets'].get(n)
        if net is None:
            if typ not in nc_types: out.append(f'(no_connect (at {fmt(ax)} {fmt(ay)}) (uuid "{U(ref, p["unit"], "nc", n)}"))')
            continue
        d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]   # outward = opposite of pin direction
        bx, by = ax + 2.54*d[0], ay + 2.54*d[1]
        out.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(bx)} {fmt(by)})) (stroke (width 0) (type default)) (uuid "{U(ref, p["unit"], "w", n)}"))')
        rot = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[d]
        just = 'right' if rot in (180, 270) else 'left'   # 270 (pin below): text runs downward, away from the part
        out.append(f'(label "{net}" (at {fmt(bx)} {fmt(by)} {rot}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U(ref, p["unit"], "l", n)}"))')
for x, y, s, sz in texts:
    out.append(f'(text "{s}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) (effects (font (size {sz} {sz})) (justify left bottom)) (uuid "{U("t", x, y)}"))')
out.append(f'(sheet_instances (path "/" (page "1")))')
out.append(')')
open('jerk.kicad_sch', 'w').write('\n'.join(out) + '\n')
open('jerk.kicad_pro', 'w').write('{"meta": {"filename": "jerk.kicad_pro", "version": 3}, "schematic": {}, "board": {}}\n') if not __import__('os').path.exists('jerk.kicad_pro') else None
print(len(parts), 'symbol units written')
