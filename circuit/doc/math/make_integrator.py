# Hand-drawn SVG of the inverting summing integrator, textbook style.
def zig(x0, x1, y, n=6, a=7):
    step = (x1 - x0) / (2 * n); pts = [(x0, y)]
    for k in range(2 * n): pts.append((x0 + (k + 0.5) * step, y + (a if k % 2 == 0 else -a)))
    pts.append((x1, y)); return '<polyline points="' + ' '.join(f'{p:.1f},{q:.1f}' for p, q in pts) + '"/>'
L = []; T = []
def line(*p): L.append('<polyline points="' + ' '.join(f'{a},{b}' for a, b in zip(p[::2], p[1::2])) + '"/>')
def dot(x, y): L.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="#000"/>')
def term(x, y): L.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="#fff"/>')
def txt(x, y, s, size=17, anchor='middle', style='italic'): T.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-style="{style}">{s}</text>')
def arrow(x0, y0, x1, y1): L.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" marker-end="url(#ah)"/>')
ys = [90, 145, 225]; BUS = 215; NODE = (245, 225)
for y, sub in zip(ys, ('1', '2', 'n')):
    term(40, y); line(44, y, 75, y); L.append(zig(75, 145, y)); line(145, y, BUS, y)
    txt(22, y + 6, f'v<tspan baseline-shift="sub" font-size="12">{sub}</tspan>')
    txt(110, y - 14, f'R<tspan baseline-shift="sub" font-size="12">{sub}</tspan>')
    arrow(160, y - 9, 192, y - 9); txt(176, y - 16, f'i<tspan baseline-shift="sub" font-size="11">{sub}</tspan>', 15)
T.append('<text x="22" y="190" font-size="20" text-anchor="middle">⋮</text><text x="110" y="190" font-size="20" text-anchor="middle">⋮</text>')
line(BUS, ys[0], BUS, ys[-1]); dot(BUS, ys[1]); dot(BUS, ys[-1])
line(BUS, 225, 280, 225)                                       # to the − input
dot(NODE[0], NODE[1])
# op-amp
L.append('<polygon points="280,195 280,295 370,245" fill="#fff"/>')
txt(291, 231, '−', 20, style='normal'); txt(291, 278, '+', 19, style='normal')
line(280, 265, 262, 265, 262, 300)                             # + input to ground
for w, dy in ((22, 0), (14, 6), (6, 12)): line(262 - w / 2, 300 + dy, 262 + w / 2, 300 + dy)
# output
line(370, 245, 520, 245); dot(450, 245); term(524, 245)
txt(548, 251, 'v<tspan baseline-shift="sub" font-size="12">OUT</tspan>', anchor='start')
# feedback capacitor
line(NODE[0], 225, NODE[0], 40, 339, 40); line(339, 22, 339, 58); line(353, 22, 353, 58); line(353, 40, 450, 40, 450, 245)
txt(346, 80, 'C'); txt(320, 18, '+', 15, style='normal'); txt(372, 18, '−', 15, style='normal'); txt(346, 18, 'v<tspan baseline-shift="sub" font-size="11">C</tspan>', 15)
arrow(268, 31, 310, 31); txt(289, 25, 'i<tspan baseline-shift="sub" font-size="11">C</tspan>', 15)
# notes
T.append('<text x="232" y="250" font-size="13" text-anchor="end" font-style="normal" fill="#333">0 V</text>')
T.append('<text x="232" y="266" font-size="12" text-anchor="end" font-style="normal" fill="#555">(virtual ground)</text>')
T.append('<text x="300" y="350" font-size="17" text-anchor="middle" font-style="italic">i<tspan baseline-shift="sub" font-size="11">k</tspan> = v<tspan baseline-shift="sub" font-size="11">k</tspan>/R<tspan baseline-shift="sub" font-size="11">k</tspan>,&#160;&#160;&#160; i<tspan baseline-shift="sub" font-size="11">C</tspan> = Σ i<tspan baseline-shift="sub" font-size="11">k</tspan> = C dv<tspan baseline-shift="sub" font-size="11">C</tspan>/dt,&#160;&#160;&#160; v<tspan baseline-shift="sub" font-size="11">OUT</tspan> = 0 − v<tspan baseline-shift="sub" font-size="11">C</tspan></text>')
T.append('<text x="300" y="380" font-size="17" text-anchor="middle" font-style="italic">⇒&#160;&#160; C dv<tspan baseline-shift="sub" font-size="11">OUT</tspan>/dt = − Σ v<tspan baseline-shift="sub" font-size="11">k</tspan>/R<tspan baseline-shift="sub" font-size="11">k</tspan></text>')
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="620" height="400" viewBox="0 0 620 400">
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#000"/></marker></defs>
<rect width="620" height="400" fill="#fff"/>
<g fill="none" stroke="#000" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">{"".join(L)}</g>
<g font-family="Times New Roman, Times, serif" fill="#000">{"".join(T)}</g>
</svg>'''
open('integrator.svg', 'w').write(svg)
