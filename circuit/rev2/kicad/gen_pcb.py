"""Generate jerk.kicad_pcb from jerk.net: footprints, nets, placement, outline, stackup, net classes.

Board 100 x 70 mm, 4 layers: F.Cu signal, In1.Cu solid GND plane, In2.Cu signal, B.Cu signal (+GND pour after routing).
Floorplan (left -> right): Pico 2 (USB at top edge) | power + ADC shifters | reference + rectifier | integrators | A-select mux;
CAL/RST switches along the bottom, test header at the bottom edge.
Charge pump (U4) is kept in the top-left corner next to VBUS, away from the integrators.
"""
import re, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

FPLIB = '/usr/share/kicad/footprints'
X0, Y0, W, H = 100.0, 100.0, 100.0, 70.0

net_txt = open('jerk.net').read()
comps = re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', net_txt)
pinnet = {}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\)\)\s*(?=\(net |\)\s*\)\s*$)', net_txt, re.S):
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2)):
        pinnet[(r, p)] = m.group(1)

b = pcbnew.BOARD()
b.SetCopperLayerCount(4)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); nets[name] = n
    return nets[name]

fps = {}
for ref, val, fpid in comps:
    lib, name = fpid.split(':')
    fp = pcbnew.FootprintLoad(f'{FPLIB}/{lib}.pretty', name)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    b.Add(fp); fps[ref] = fp
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n: pad.SetNet(net(n))
missing = [(r, p.GetNumber()) for r, fp in fps.items() for p in fp.Pads() if p.GetNumber() and p.GetNetCode() == 0 and not r.startswith('H')]
print('pads without net:', len(missing), missing[:12])

def at(ref, x, y, rot=0, back=False):
    fp = fps[ref]
    if back: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(VECTOR2I(MM(X0 + x), MM(Y0 + y))); fp.SetOrientationDegrees(rot)

def grid(refs, x, y, cols, dx=4.2, dy=3.0, rot=0):
    for i, r in enumerate(refs):
        at(r, x + (i % cols) * dx, y + (i // cols) * dy, rot)

# --- Pico 2: pin 1 at top-left, USB overhangs the top edge slightly
at('A1', 12.39, 27.13)   # rev 2: SMD footprint origin is the module centre (THT origin was pin 1 at 3.5, 3.0)
# --- power (top-left of free area, next to VBUS pin 40)
at('U4', 30.0, 5.5)
grid(['C17', 'C16', 'C18', 'C19'], 26.0, 9.5, 2, dx=4.2, dy=2.6)
grid(['R23', 'R24', 'FB1', 'C15'], 35.5, 4.0, 1, dy=2.6)
# --- reference
at('U5', 46.0, 5.0)
grid(['R20', 'C13', 'R21', 'R22', 'C14'], 42.0, 8.5, 3, dx=4.2, dy=3.0)
# --- ADC level shifters + rectifier share U2 (OPA4171), close to Pico ADC pins (31-34, x~21, y~23-28)
at('U2', 34.0, 30.0, 90)
grid(['R11', 'R12', 'R13', 'R14', 'R15', 'R16', 'R17', 'R18', 'R19'], 25.5, 16.5, 3, dx=4.2, dy=3.0)
grid(['D3', 'D4', 'D5'], 27.0, 38.0, 3, dx=4.4)
grid(['C8', 'C9', 'C10', 'C11', 'C12', 'R25'], 25.5, 42.0, 3, dx=4.2, dy=3.0)
grid(['R9', 'D1', 'R10', 'D2'], 42.0, 21.0, 1, dy=2.6)
# --- integrators U1 (centre-right), C0G caps right next to it
at('U1', 60.0, 31.0, 90)
grid(['C1', 'C2', 'C3'], 51.0, 40.0, 3, dx=5.5)
grid(['R4', 'R1', 'R2', 'R3', 'R5', 'R6', 'R7', 'R8', 'C4', 'C5'], 50.0, 19.0, 5, dx=4.2, dy=3.0)
# --- A-select mux (right)
at('U3', 75.0, 31.0, 90)
ra = ['RA0', 'RB0', 'RA1', 'RB1', 'RA2', 'RB2', 'RA3', 'RB3', 'RA4', 'RA5', 'RB5', 'RA6', 'RB6', 'RA7']
grid(ra, 70.0, 4.0, 5, dx=4.2, dy=3.0)
grid(['C6', 'C7'], 73.0, 37.5, 2, dx=3.6)
# --- CAL / RST switches (bottom middle), near integrator sum nodes
# U6 (CAL) next to R1-R3, U7 (RST) right under C1-C3: keeps the summing nodes N1-N3 short
at('U6', 59.0, 12.0, 90); at('U7', 60.0, 47.5, 90)
grid(['C20', 'C21'], 66.5, 12.0, 1, dy=2.5); grid(['C22', 'C23'], 67.0, 46.0, 1, dy=3.0)
grid(['R26', 'R27', 'R28'], 78.0, 51.0, 3, dx=4.2, dy=3.0)
# --- test header along the bottom edge, holes in corners
at('J1', 30.0, 66.0, 90)
for r, (x, y) in zip(['H1', 'H2', 'H3', 'H4'], [(96.5, 3.5), (96.5, 66.5), (3.5, 66.5), (60.0, 3.5)]):
    at(r, x, y)

# --- outline
def seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    s.SetStart(VECTOR2I(MM(X0 + x1), MM(Y0 + y1))); s.SetEnd(VECTOR2I(MM(X0 + x2), MM(Y0 + y2))); b.Add(s)
for a in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]: seg(*a)

# --- design rules (JLC 4-layer capable: 0.09 mm; we stay conservative)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.1); ds.m_MinResolvedSpokes = 1; ds.m_MinClearance = MM(0.15); ds.m_ViasMinSize = MM(0.45); ds.m_MinThroughDrill = MM(0.25)
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass(); dflt.SetTrackWidth(MM(0.2)); dflt.SetClearance(MM(0.2)); dflt.SetViaDiameter(MM(0.6)); dflt.SetViaDrill(MM(0.3))
pw = pcbnew.NETCLASS('Power'); pw.SetTrackWidth(MM(0.4)); pw.SetClearance(MM(0.2)); pw.SetViaDiameter(MM(0.7)); pw.SetViaDrill(MM(0.35))
ns.SetNetclass('Power', pw)
for n in ['/VBUS', '/+5VA', '/-5V', '/3V3', '/CPOUT', '/CP+', '/CP-', '/GND', '/AGND']:
    ns.SetNetclassPatternAssignment(n, 'Power')
b.SynchronizeNetsAndNetClasses(True)

# --- solid GND plane on In1 (exported to the router as a plane)
def zone(layer, netname, prio=0):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(netname)); z.SetAssignedPriority(prio)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        ol.Append(MM(X0 + x), MM(Y0 + y))
    z.SetMinThickness(MM(0.2)); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    b.Add(z); return z
zone(pcbnew.In1_Cu, '/GND')

# --- 1 mm keep-out strip for tracks and vias along every edge (the router otherwise hugs the edge)
ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]
for x1, y1, x2, y2 in [(0, 0, W, 1.0), (0, H - 1.0, W, H), (0, 0, 1.0, H), (W - 1.0, 0, W, H)]:
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetLayerSet(ls)
    k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowCopperPour(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    o = k.Outline(); o.NewOutline()
    for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]: o.Append(MM(X0 + x), MM(Y0 + y))
    b.Add(k)


# --- pre-route (locked): VBUS into U4 pad 6 (0.5 mm pitch WSON) via a 0.2 mm stub and a via; router does the rest
def prerouted(netname, layer, pts, w):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(layer); t.SetWidth(MM(w)); t.SetNet(net(netname)); t.SetLocked(True)
        t.SetStart(VECTOR2I(MM(X0 + x1), MM(Y0 + y1))); t.SetEnd(VECTOR2I(MM(X0 + x2), MM(Y0 + y2))); b.Add(t)
u4 = fps['U4'].GetPosition(); ux, uy = pcbnew.ToMM(u4.x) - X0, pcbnew.ToMM(u4.y) - Y0
prerouted('/VBUS', pcbnew.F_Cu, [(ux + 0.95, uy + 0.25), (ux + 1.9, uy + 0.25), (ux + 2.6, uy + 0.95)], 0.2)
v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(MM(X0 + ux + 2.6), MM(Y0 + uy + 0.95))); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
v.SetNet(net('/VBUS')); v.SetLocked(True); b.Add(v)

# --- keep tracks and vias out from under the exposed-gold art on the back
sys.path.insert(0, '../art'); import to_kicad
_ko = to_kicad.add_keepout(b); print('gold keepout (board mm):', _ko and [round(v, 1) for v in _ko])

# Title block (shown in KiCad's PCB editor and on PDF plots); date = the day this rev was ordered
tb = b.GetTitleBlock(); tb.SetTitle('Chaotic jerk circuit: saddle-focus benchmark board'); tb.SetDate('2027-01-02'); tb.SetRevision('rev 2')
tb.SetCompany('Marty Kube'); tb.SetComment(0, 'open hardware (CERN-OHL-S-2.0)'); b.SetTitleBlock(tb)
pcbnew.SaveBoard('jerk.kicad_pcb', b)
print('saved', len(fps), 'footprints,', len(nets), 'nets')
