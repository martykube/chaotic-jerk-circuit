"""Layout metrics from the routed board (system python3 with KiCad's pcbnew). Writes site/pcb.json."""
import json, math, collections, pcbnew
b = pcbnew.LoadBoard('../kicad/jerk.kicad_pcb'); mm = pcbnew.ToMM
L = {pcbnew.F_Cu: 'F.Cu', pcbnew.In1_Cu: 'In1.Cu', pcbnew.In2_Cu: 'In2.Cu', pcbnew.B_Cu: 'B.Cu'}
length = collections.defaultdict(lambda: collections.defaultdict(float)); vias = collections.Counter(); ntr = 0
for t in b.GetTracks():
    n = t.GetNetname().lstrip('/')
    if isinstance(t, pcbnew.PCB_VIA): vias[n] += 1
    else: length[n][L[t.GetLayer()]] += mm(t.GetLength()); ntr += 1
sens = ['N1', 'N2', 'N3', 'N4', 'N5'] + [f'MX{i}' for i in range(8)] + ['S1', 'S2', 'S3']
u4 = b.FindFootprintByReference('U4').GetPosition()
def mind(net):
    d = 1e9
    for t in b.GetTracks():
        if t.GetNetname().lstrip('/') != net or isinstance(t, pcbnew.PCB_VIA): continue
        for p in (t.GetStart(), t.GetEnd()): d = min(d, math.hypot(mm(p.x - u4.x), mm(p.y - u4.y)))
    return d
fpd = lambda a, c: math.hypot(*(mm(getattr(b.FindFootprintByReference(a).GetPosition(), k) - getattr(b.FindFootprintByReference(c).GetPosition(), k)) for k in 'xy'))
out = dict(
    tracks=ntr, vias=sum(vias.values()), footprints=len(b.GetFootprints()), nets=b.GetNetCount(),
    layer_len={l: round(sum(v.get(l, 0) for v in length.values()), 1) for l in L.values()},
    sensitive={n: dict(len=round(sum(length[n].values()), 1), layers={k: round(v, 1) for k, v in length[n].items()}, vias=vias[n],
                       d_chargepump=round(mind(n), 1)) for n in sens},
    signal={n: round(sum(length[n].values()), 1) for n in ['X', 'YM', 'Z', 'YP', 'HW', 'VREF', 'ADC0', 'ADC1', 'ADC2']},
    dist={'U4-U1': round(fpd('U4', 'U1'), 1), 'U4-U3': round(fpd('U4', 'U3'), 1), 'U4-C1': round(fpd('U4', 'C1'), 1)},
    zones=[(L.get(z.GetLayer(), z.GetLayer()), z.GetNetname().lstrip('/'), round(z.GetFilledArea() / 1e12 if hasattr(z, 'GetFilledArea') else 0, 1)) for z in b.Zones()])
json.dump(out, open('../doc/site/pcb.json', 'w'), indent=1); print(json.dumps(out, indent=1))
