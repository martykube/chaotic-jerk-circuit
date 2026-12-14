"""JLC/LCSC part lookup via jlcsearch.tscircuit.com (public catalog mirror)."""
import json, sys, urllib.request, urllib.parse, time
H = {'User-Agent': 'curl/8'}
def get(path, **kw):
    u = f"https://jlcsearch.tscircuit.com/{path}?" + urllib.parse.urlencode(kw)
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=25))
def best(rows):
    rows = [r for r in rows if (r.get('stock') or 0) > 500]
    rows.sort(key=lambda c: (not c.get('is_basic', False), -(c.get('stock') or 0)))
    return rows[0] if rows else None
def res(ohms, tol, pkg='0603'):
    rows = get('resistors/list.json', resistance=ohms, package=pkg, limit=100)['resistors']
    rows = [r for r in rows if abs(r.get('tolerance_fraction', 1) - tol) < 1e-9 and r['resistance'] == ohms]
    return best(rows)
def search(q, must=''):
    rows = get('api/search', q=q, limit=20)['components']
    return best([r for r in rows if must in (r.get('package') or '') + (r.get('description') or '')])
if __name__ == '__main__':
    out = {}
    for ohm, tol in [(100e3, .001), (49.9e3, .001), (249e3, .001), (178e3, .001), (174e3, .001), (172e3, .001), (165e3, .001), (162e3, .001),
                     (160e3, .001), (158e3, .001), (124e3, .001), (10e3, .001), (4.7e3, .01), (15e3, .01), (11.8e3, .01), (1e3, .01), (226e3, .01), (100e3, .01), (0, 0)]:
        try: r = res(int(ohm), tol)
        except Exception as e: r = None; print('ERR', ohm, e)
        print(f"R {ohm/1e3:g}k {tol*100:g}% -> " + (f"C{r['lcsc']} {r['mfr']} stock={r['stock']} basic={r.get('is_basic')}" if r else 'NONE')); time.sleep(0.3)
    for q, m in [('74HC4053', 'SOP-16'), ('ferrite bead 0805 600', '0805'), ('100nF 0603 X7R 50V', '0603'), ('4.7nF 0603 C0G', '0603'),
                 ('1uF 0805 X7R 25V', '0805'), ('4.7uF 0805 X5R', '0805'), ('10uF 0805 X5R', '0805')]:
        r = search(q, m); print(f"{q} -> " + (f"C{r['lcsc']} {r['mfr']} {r['package']} stock={r['stock']} basic={r['is_basic']}" if r else 'NONE')); time.sleep(0.3)
