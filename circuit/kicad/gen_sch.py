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

parts = []   # dicts: ref, lib, name, unit, x, y, value, fp, lcsc, nets{pin:net}
def P(ref, lib, name, x, y, value, fp='', nets=None, unit=1, lcsc='', note=''):
    g = 2.54; x = round(x/g)*g; y = round(y/g)*g
    parts.append(dict(ref=ref, lib=lib, name=name, unit=unit, x=x, y=y, value=value, fp=fp, nets=nets or {}, lcsc=lcsc, note=note))
texts = []
def T(x, y, s, size=2.0): texts.append((x, y, s, size))

R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'
SO14 = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'; SO16 = 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'
def R(ref, x, y, val, a, b, lcsc='', tol='0.1%'): P(ref, 'Device', 'R', x, y, f'{val} {tol}', R0603, {'1': a, '2': b}, lcsc=lcsc)
def C(ref, x, y, val, a, b, fp=C0603, lcsc=''): P(ref, 'Device', 'C', x, y, val, fp, {'1': a, '2': b}, lcsc=lcsc)
OPA = dict(lib='Amplifier_Operational', name='TL074')

# ---------------- core: three integrators + inverter (U1) ----------------
T(20, 20, 'Jerk core:  dz/dt = -(1/RC)[A z + y + x - 2 max(x,0) + V0]   =>   x\'\'\' = -A x\'\' - x\' + |x| - 1   (V0 = 1 V unit, RC = 20k x 47n)', 2.2)
P('U1', **OPA, x=75, y=50, value='OPA4171AIDR', fp=SO14, unit=1, nets={'3': 'GND', '2': 'N1', '1': 'Z'}, lcsc='C46269')
C('C1', 75, 35, '47n C0G 1%', 'N1', 'Z', C1206, 'C1864482')
R('R1', 32, 45, '20k', 'YP', 'N1'); R('R2', 42, 45, '20k', 'X', 'N1'); R('R3', 52, 45, '10k', 'HW', 'N1'); R('R4', 22, 45, '49.9k', 'VREF', 'N1')
P('U1', **OPA, x=110, y=50, value='OPA4171AIDR', fp=SO14, unit=2, nets={'5': 'GND', '6': 'N2', '7': 'YM'}, lcsc='C46269')
C('C2', 110, 35, '47n C0G 1%', 'N2', 'YM', C1206, 'C1864482'); R('R5', 92, 45, '20k', 'Z', 'N2')
P('U1', **OPA, x=160, y=50, value='OPA4171AIDR', fp=SO14, unit=3, nets={'10': 'GND', '9': 'N3', '8': 'X'}, lcsc='C46269')
C('C3', 160, 35, '47n C0G 1%', 'N3', 'X', C1206, 'C1864482'); R('R6', 142, 45, '20k', 'YM', 'N3')
P('U1', **OPA, x=210, y=50, value='OPA4171AIDR', fp=SO14, unit=4, nets={'12': 'GND', '13': 'N4', '14': 'YP'}, lcsc='C46269')
R('R7', 192, 45, '10k', 'YM', 'N4'); R('R8', 210, 35, '10k', 'N4', 'YP')
P('U1', **OPA, x=250, y=50, value='OPA4171AIDR', fp=SO14, unit=5, nets={'4': '+5VA', '11': '-5V'}, lcsc='C46269')
C('C4', 262, 45, '100n', '+5VA', 'GND'); C('C5', 270, 45, '100n', '-5V', 'GND')

# ---------------- A select: 8 precision resistors + mux (U3) ----------------
T(20, 85, 'A select: R(A) = 20k/A, Z -> 74HCT4051 -> U1A sum node', 2.0)
AV = [('35.7k', 0.560), ('35.2k', 0.568), ('34.4k', 0.581), ('33.2k', 0.602), ('32.8k', 0.610), ('32.4k', 0.617), ('31.6k', 0.633), ('24.9k', 0.803)]
for i, (v, a) in enumerate(AV):
    R(f'RA{i}', 25 + 14*i, 100, v, 'Z', f'MX{i}')
mx = {'13': 'MX0', '14': 'MX1', '15': 'MX2', '12': 'MX3', '1': 'MX4', '5': 'MX5', '2': 'MX6', '4': 'MX7',
      '3': 'N1', '11': 'SEL0', '10': 'SEL1', '9': 'SEL2', '6': 'GND', '7': '-5V', '8': 'GND', '16': '+5VA'}
P('U3', 'Analog_Switch', 'CD4051B', 160, 115, '74HCT4051', SO16, mx, lcsc='TBD')
C('C6', 185, 100, '100n', '+5VA', 'GND'); C('C7', 195, 100, '100n', '-5V', 'GND')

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
P('U2', **OPA, x=270, y=175, value='OPA4171AIDR', fp=SO14, unit=5, nets={'4': '+5VA', '11': '-5V'}, lcsc='C46269')
C('C11', 282, 170, '100n', '+5VA', 'GND'); C('C12', 290, 170, '100n', '-5V', 'GND')

# ---------------- reference ----------------
T(20, 215, 'Reference: LM4040 2.5 V; V0 = 2.5*20k/49.9k = 1.002 V; VB = 1.10 V', 2.0)
R('R20', 40, 235, '4.7k', '+5VA', 'VREF', tol='1%')
P('U5', 'Reference_Voltage', 'LM4040DBZ-2.5', 60, 245, 'LM4040AIM3-2.5', 'Package_TO_SOT_SMD:SOT-23', {'1': 'VREF', '2': 'GND'}, lcsc='C111866')
C('C13', 75, 245, '100n', 'VREF', 'GND')
R('R21', 95, 235, '15k', 'VREF', 'VB', tol='1%'); R('R22', 95, 255, '11.8k', 'VB', 'GND', tol='1%')
C('C14', 108, 255, '100n', 'VB', 'GND')

# ---------------- power ----------------
T(150, 215, 'Power: VBUS -> ferrite -> +5VA; LM27761 -> -5V rail (~ -4.5 V; TODO check FB divider, TI SNVSA85 Eq. 5)', 2.0)
P('FB1', 'Device', 'FerriteBead', 160, 240, '600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VBUS', '2': '+5VA'}, lcsc='TBD')
C('C15', 172, 240, '10u', '+5VA', 'GND', C0805)
P('#FLG1', 'power', 'PWR_FLAG', 180, 232, 'PWR_FLAG', '', {'1': '+5VA'})
P('U4', 'Regulator_SwitchedCapacitor', 'LM27761', 220, 250, 'LM27761DSGR', 'Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
  {'1': 'VBUS', '6': 'VBUS', '8': 'CP+', '7': 'CP-', '2': 'GND', '9': 'GND', '4': '-5V', '5': 'VFB', '3': 'CPOUT'}, lcsc='C129351')
C('C16', 195, 245, '2.2u', 'VBUS', 'GND', C0805); C('C17', 200, 262, '1u', 'CP+', 'CP-', C0805)
C('C18', 245, 262, '2.2u', 'CPOUT', 'GND', C0805); C('C19', 255, 250, '2.2u', '-5V', 'GND', C0805)
R('R23', 265, 245, '270k', '-5V', 'VFB', tol='1%'); R('R24', 275, 255, '100k', 'VFB', 'GND', tol='1%')

# ---------------- Pico 2 + test header + holes ----------------
R('R25', 320, 140, '0R', 'AGND', 'GND', tol='')  # Pico AGND tied to GND at one point
pico = {'31': 'ADC0', '32': 'ADC1', '34': 'ADC2', '33': 'AGND', '4': 'SEL0', '5': 'SEL1', '6': 'SEL2',
        '40': 'VBUS', '36': '3V3', '3': 'GND', '8': 'GND', '13': 'GND', '18': 'GND', '23': 'GND', '28': 'GND', '38': 'GND'}
P('A1', 'MCU_Module', 'RaspberryPi_Pico', 340, 100, 'Raspberry Pi Pico 2', 'Module:RaspberryPi_Pico_Common_THT', pico, lcsc='hand-solder')
T(310, 50, 'Raspberry Pi Pico 2 on headers: USB power + 3-channel ADC stream; GP2-4 = A select', 2.0)
P('J1', 'Connector_Generic', 'Conn_01x10', 340, 175, 'Scope/test', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical',
  {'1': 'X', '2': 'YM', '3': 'Z', '4': 'YP', '5': 'HW', '6': 'VREF', '7': '+5VA', '8': '-5V', '9': 'GND', '10': 'GND'})
for i in range(4):
    P(f'H{i+1}', 'Mechanical', 'MountingHole', 320 + 10*i, 210, 'M3', 'MountingHole:MountingHole_3.2mm_M3')

# ---------------- emit ----------------
def fmt(v): return f'{v:.4f}'.rstrip('0').rstrip('.')
out = [f'(kicad_sch (version 20250114) (generator "gen_sch.py") (generator_version "9.0") (uuid "{ROOT}") (paper "A2")',
       '(title_block (title "Chaotic jerk circuit: saddle-focus benchmark board") (rev "v0") (comment 1 "x\'\'\' = -A x\'\' - x\' + |x| - 1; open hardware (CERN-OHL-S)"))',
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
    props = [('Reference', p['ref'], 0, -4), ('Value', p['value'], 0, 4), ('Footprint', p['fp'], 0, 0), ('Datasheet', '', 0, 0), ('Description', '', 0, 0)]
    if p['lcsc']: props.append(('LCSC', p['lcsc'], 0, 0))
    ps = ' '.join(f'(property "{k}" "{v}" (at {fmt(p["x"]+dx)} {fmt(p["y"]+dy)} 0) (effects (font (size 1.27 1.27)){"" if k in ("Reference","Value") else hide}))' for k, v, dx, dy in props)
    upins = pins.get(p['unit'], []) + pins.get(0, [])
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
        just = 'right' if rot == 180 else 'left'
        out.append(f'(label "{net}" (at {fmt(bx)} {fmt(by)} {rot}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U(ref, p["unit"], "l", n)}"))')
for x, y, s, sz in texts:
    out.append(f'(text "{s}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) (effects (font (size {sz} {sz})) (justify left bottom)) (uuid "{U("t", x, y)}"))')
out.append(f'(sheet_instances (path "/" (page "1")))')
out.append(')')
open('jerk.kicad_sch', 'w').write('\n'.join(out) + '\n')
open('jerk.kicad_pro', 'w').write('{"meta": {"filename": "jerk.kicad_pro", "version": 3}, "schematic": {}, "board": {}}\n') if not __import__('os').path.exists('jerk.kicad_pro') else None
print(len(parts), 'symbol units written')
