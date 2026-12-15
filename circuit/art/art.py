"""Board artwork, drawn as 1-bit masks at PX px/mm in BACK-VIEW coordinates (as you look at the back side).

Outputs (art/out/):
  back_silk.png   white = B.Silkscreen ink
  back_gold.png   white = B.Mask opening over the GND pour (bare ENIG/HASL copper easter egg)
  front_silk.png  white = F.Silkscreen ink (title block)
  mockup.png      colour preview of both sides
The KiCad import (to_kicad.py) mirrors the back masks into board coordinates.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

PX = 20                      # px per mm
W, H = 100, 70               # board mm
os.makedirs('out', exist_ok=True)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FS = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FM = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

def mm(v): return int(round(v * PX))
def font(path, h_mm): return ImageFont.truetype(path, mm(h_mm))

def attractor(A=0.6, n=60000, dt=0.01):
    s = np.array([-1.2, 0.1, 0.0]); out = []
    f = lambda s: np.array([s[1], s[2], -A * s[2] - s[1] + abs(s[0]) - 1])
    for i in range(n):
        k1 = f(s); k2 = f(s + dt / 2 * k1); k3 = f(s + dt / 2 * k2); k4 = f(s + dt * k3)
        s = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if i > 5000: out.append(s.copy())
    return np.array(out)
TRAJ = attractor()

def text_center_px(d, xy, s, f, fill=255):
    b = d.textbbox((0, 0), s, font=f); d.text((xy[0] - (b[2] - b[0]) / 2 - b[0], xy[1] - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)
def text_center(d, xy, s, f, fill=255): text_center_px(d, (mm(xy[0]), mm(xy[1])), s, f, fill)

def ring_text(img, cx, cy, r, s, f, mid=-90, step=7.0):
    """characters along an arc centred at angle `mid`; top arcs read clockwise, bottom arcs counter-clockwise, all upright"""
    n = len(s); top = math.sin(math.radians(mid)) < 0; sgn = 1 if top else -1
    for i, ch in enumerate(s):
        deg = mid + sgn * step * (i - (n - 1) / 2); ang = math.radians(deg)
        t = Image.new('L', (mm(3), mm(3)), 0); text_center_px(ImageDraw.Draw(t), (mm(1.5), mm(1.5)), ch, f)
        t = t.rotate(-(deg + 90) if top else -(deg - 90), resample=Image.BICUBIC)
        x = cx + r * math.cos(ang); y = cy + r * math.sin(ang)
        img.paste(255, (mm(x) - mm(1.5), mm(y) - mm(1.5)), t.point(lambda v: 255 if v > 110 else 0))

def headshot(npx=110, thr=105):
    im = Image.open('headshot-src.jpg').convert('L').crop((0, 0, 190, 230))
    g = im.resize((npx, int(npx * 230 / 190)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    g = ImageOps.autocontrast(g, cutoff=3)
    b = g.point(lambda v: 255 if v > thr else 0)
    m = Image.new('L', g.size, 0); ImageDraw.Draw(m).ellipse((int(npx * .05), 0, int(npx * .95), int(g.size[1] * .98)), fill=255)
    return Image.composite(b, Image.new('L', g.size, 0), m)

def logo(img, gold, cx, cy, R):
    d = ImageDraw.Draw(img)
    d.ellipse((mm(cx - R), mm(cy - R), mm(cx + R), mm(cy + R)), outline=255, width=mm(0.35))
    d.ellipse((mm(cx - R + 3.2), mm(cy - R + 3.2), mm(cx + R - 3.2), mm(cy + R - 3.2)), outline=255, width=mm(0.25))
    ring_text(img, cx, cy, R - 1.6, "THE CHAOTIC JERK", font(FB, 1.55), mid=-90, step=9.5)
    ring_text(img, cx, cy, R - 1.6, "x‴ = −Ax″ − x′ + |x| − 1", font(FB, 1.3), mid=90, step=6.6)
    for a in (180, 0):   # bullets between the arcs
        x = cx + (R - 1.6) * math.cos(math.radians(a)); y = cy + (R - 1.6) * math.sin(math.radians(a))
        d.ellipse((mm(x - 0.35), mm(y - 0.35), mm(x + 0.35), mm(y + 0.35)), fill=255)
    # halo (the "saint of chaos" nod): an ellipse ring floating above the cap, inside the inner circle
    hx, hy = cx, cy - 6.9
    d.ellipse((mm(hx - 4.2), mm(hy - 1.0), mm(hx + 4.2), mm(hy + 1.0)), outline=255, width=mm(0.3))
    hs = headshot(); hmm = 13.0                       # head height in mm
    hs = hs.resize((mm(hmm * hs.size[0] / hs.size[1]), mm(hmm)), Image.NEAREST)
    img.paste(255, (mm(cx) - hs.size[0] // 2, mm(cy + 1.6) - hs.size[1] // 2), hs)

def curve(d, pts, w):
    d.line([(mm(x), mm(y)) for x, y in pts], fill=255, width=mm(w), joint='curve')

def dragon(img, gold, x0, y0, w, h):
    """HERE BE DRAGONS: a sea serpent whose body is the attractor (X vs Z), drawn in gold copper"""
    d = ImageDraw.Draw(img); g = ImageDraw.Draw(gold)
    P = TRAJ[::3, [0, 1]][:3500]
    px = x0 + (P[:, 0] - P[:, 0].min()) / np.ptp(P[:, 0]) * w
    py = y0 + 4 + (P[:, 1].max() - P[:, 1]) / np.ptp(P[:, 1]) * (h - 8)
    curve(g, list(zip(px, py)), 0.3)
    # head at the end of the trajectory
    i = int(np.argmax(px)); ex, ey = px[i], py[i]                 # rightmost point of the coil: the neck
    hx, hy = ex + 3.2, ey - 3.0
    curve(g, [(ex, ey), (ex + 1.4, ey - 1.6), (hx - 1.6, hy + 0.4)], 0.45)
    d.polygon([(mm(hx - 2.0), mm(hy - 1.3)), (mm(hx + 1.2), mm(hy - 1.5)), (mm(hx + 3.6), mm(hy - 0.4)),
               (mm(hx + 1.0), mm(hy + 0.3)), (mm(hx + 3.2), mm(hy + 1.2)), (mm(hx - 0.2), mm(hy + 1.4)), (mm(hx - 2.0), mm(hy + 1.0))],
              outline=255, width=mm(0.3))                         # head with open jaw
    d.ellipse((mm(hx - 0.6), mm(hy - 1.0), mm(hx + 0.1), mm(hy - 0.3)), fill=255)   # eye
    for k in range(3): d.line((mm(hx - 1.8 + 0.7 * k), mm(hy - 1.3), mm(hx - 2.6 + 0.7 * k), mm(hy - 3.0)), fill=255, width=mm(0.3))  # spines
    d.line([(mm(hx + 3.6), mm(hy - 0.4)), (mm(hx + 4.6), mm(hy - 1.2)), (mm(hx + 5.2), mm(hy - 0.6))], fill=255, width=mm(0.25))  # tongue
    text_center(d, (x0 + w / 2, y0 - 1.0), 'HERE BE DRAGONS', font(FS, 2.4))
    text_center(d, (x0 + w / 2, y0 + h + 1.0), 'the attractor, in gold', font(FB, 1.2))

def jerk_walk(img, x0, y0, w, h):
    """a drunkard's walk that is secretly deterministic: footprints along the chaotic x(t), ending at the jerk"""
    d = ImageDraw.Draw(img)
    xs = TRAJ[2000:2000 + 2600:65, 0]
    pts = [(x0 + i * w / len(xs), y0 + h / 2 - v * h / 6) for i, v in enumerate(xs)]
    for i, (x, y) in enumerate(pts[:-3]):
        off = 0.55 if i % 2 else -0.55
        d.ellipse((mm(x - 0.45), mm(y + off - 0.28), mm(x + 0.45), mm(y + off + 0.28)), fill=255)
    # the jerk himself: tilted stick figure, cigarette, bottle
    fx, fy = pts[-1][0] + 2.5, y0 + h / 2 + 1.5
    t = math.radians(12)
    def R(px, py): return (mm(fx + (px * math.cos(t) - py * math.sin(t))), mm(fy + (px * math.sin(t) + py * math.cos(t))))
    lw = mm(0.35)
    d.ellipse((R(-1.3, -9.6)[0], R(-1.3, -9.6)[1], R(1.3, -7.0)[0], R(1.3, -7.0)[1]), outline=255, width=lw)
    d.line([R(0, -7.0), R(0, -2.5)], fill=255, width=lw)                       # body
    d.line([R(0, -2.5), R(-1.6, 1.5)], fill=255, width=lw); d.line([R(0, -2.5), R(1.8, 1.2)], fill=255, width=lw)
    d.line([R(0, -5.8), R(-2.2, -4.0)], fill=255, width=lw); d.line([R(0, -5.8), R(2.1, -7.2)], fill=255, width=lw)
    d.polygon([R(2.0, -6.8), R(3.2, -6.8), R(3.2, -8.4), R(2.85, -8.9), R(2.85, -9.8), R(2.35, -9.8), R(2.35, -8.9), R(2.0, -8.4)], outline=255, width=mm(0.22))   # bottle in the raised hand
    d.line([R(-0.9, -7.7), R(-2.5, -7.9)], fill=255, width=mm(0.3))                                                  # cigarette
    sx, sy = R(-2.7, -8.2)
    d.line([(sx + mm(0.3 * math.sin(k / 2.0)), sy - mm(0.35 * k)) for k in range(9)], fill=255, width=mm(0.2))       # smoke
    d.line([R(-0.6, -8.5), R(-0.2, -8.1)], fill=255, width=mm(0.2)); d.line([R(-0.6, -8.1), R(-0.2, -8.5)], fill=255, width=mm(0.2))
    d.line([R(0.3, -8.5), R(0.7, -8.1)], fill=255, width=mm(0.2)); d.line([R(0.3, -8.1), R(0.7, -8.5)], fill=255, width=mm(0.2))
    text_center(d, (x0 + w / 2 + 3, y0 + h + 0.6), "THE CHAOTIC JERK: a drunkard's walk, deterministic edition", font(FB, 1.3))

def back():
    s = Image.new('L', (mm(W), mm(H)), 0); g = Image.new('L', (mm(W), mm(H)), 0)
    logo(s, g, 15.5, 15.5, 12.5)
    # dragon() and jerk_walk() dropped 2026-12-14 (Marty: too close to home); kept as functions for reference
    d = ImageDraw.Draw(s)
    text_center(d, (38, 56.0), 'NOT TO BE USED FOR NAVIGATION', font(FB, 2.0))
    text_center(d, (38, 59.0), 'or weather forecasting', font(FB, 1.4))
    return s, g

def front():
    s = Image.new('L', (mm(W), mm(H)), 0); d = ImageDraw.Draw(s)
    # title block, bottom right (free area right of J1)
    x0 = 57
    d.text((mm(x0), mm(59.2)), 'CHAOTIC JERK CIRCUIT  v1.1', font=font(FB, 1.9), fill=255)
    d.text((mm(x0), mm(62.0)), 'x‴ = −A x″ − x′ + |x| − 1', font=font(FB, 1.6), fill=255)
    d.text((mm(x0), mm(64.6)), 'Marty Kube 2026  •  CERN-OHL-S-2.0', font=font(FB, 1.2), fill=255)
    # JLC order-number marker: with 'Specify a location' JLC replaces this text with the order number
    d.text((mm(x0), mm(66.8)), 'JLCJLCJLCJLC', font=font(FM, 1.0), fill=255)
    # hidden under the Pico (visible only with the Pico unplugged)
    text_center(d, (13.0, 22.0), 'IF YOU CAN READ', font(FB, 1.3)); text_center(d, (13.0, 24.2), 'THIS, PLUG IN', font(FB, 1.3))
    text_center(d, (13.0, 26.4), 'THE PICO', font(FB, 1.3))
    return s

def preview(silk, gold, flip):
    base = Image.new('RGB', silk.size, (13, 56, 37))
    base.paste((205, 160, 60), mask=gold); base.paste((240, 240, 235), mask=silk)
    d = ImageDraw.Draw(base); d.rectangle((0, 0, base.size[0] - 1, base.size[1] - 1), outline=(200, 200, 120), width=3)
    return base

if __name__ == '__main__':
    bs, bg = back(); fs = front()
    bs.save('out/back_silk.png'); bg.save('out/back_gold.png'); fs.save('out/front_silk.png')
    import json
    for name, im in (('back_silk', bs), ('back_gold', bg), ('front_silk', fs)):     # 10 px/mm run lists for to_kicad.py
        a = np.array(im.resize((W * 10, H * 10), Image.BOX)) > 127
        runs = []
        for r, row in enumerate(a):
            d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
            runs += [[r, int(s0), int(e0)] for s0, e0 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]
        json.dump(runs, open(f'out/{name}.runs.json', 'w'))
    a = preview(fs, Image.new('L', fs.size, 0), False); b = preview(bs, bg, True)
    sheet = Image.new('RGB', (a.size[0], a.size[1] * 2 + 40), (30, 30, 30)); sheet.paste(a, (0, 0)); sheet.paste(b, (0, a.size[1] + 40))
    sheet.save('out/mockup.png'); print('ok', sheet.size)
