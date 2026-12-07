"""Loop 5 corrections, applying the rules set while reviewing loop 6:
 - hug each station at ~2.5 km on the side TCN drew it (Shiroro rule), never on the dot
 - pulls are local (radius scaled to the gap to neighbouring stations) so corners keep
   their shape (Jebba-corner lesson)
 - must stay inside Nigeria, border and coastline, with margin (Katsina rule)"""
import json, math, numpy as np
from matplotlib.path import Path
live = {l.split('|')[0]: (float(l.split('|')[1]), float(l.split('|')[2])) for l in open('live_subs.csv').read().splitlines()}
live.update({n: tuple(v) for n, v in json.load(open('new_pos.json')).items()})
STOPS = ['Ikeja West','Ayede (Ibadan)','Osogbo','Ganmo (Ilorin)','Jebba','Shiroro','Kaduna','Makeri (Jos)',
         'Apir/Makurdi','Ugwuaji','Ikot Ekpene','Alaoji','Onitsha','Benin','Omotosho']
CL = math.cos(math.radians(7.8))
kmv = lambda a, b: math.hypot((a[0]-b[0])*111.32*CL, (a[1]-b[1])*110.57)
g = np.array(json.load(open('loop5_band.json')), float)
TARGET, TOL = 2.5, 1.0
def neighbour_gap(i):
    a, b = STOPS[i-1], STOPS[(i+1) % len(STOPS)]; c = STOPS[i]
    pc = (live[c][1], live[c][0])
    return min(kmv(pc, (live[a][1], live[a][0])), kmv(pc, (live[b][1], live[b][0])))
for rnd in range(3):
    for i, s in enumerate(STOPS):
        la, lo = live[s]; c = np.array([lo, la])
        j = min(range(len(g)), key=lambda k: kmv(g[k], c)); d = kmv(g[j], c)
        if -0.5 <= d - TARGET <= TOL: continue
        v = g[j] - c; v_km = np.array([v[0]*111.32*CL, v[1]*110.57]); u = v_km / (np.linalg.norm(v_km) or 1)
        tgt = c + np.array([u[0]*TARGET/(111.32*CL), u[1]*TARGET/110.57])
        shift = tgt - g[j]; R = max(8.0, min(30.0, 0.3 * neighbour_gap(i)))
        for k in range(len(g)):
            g[k] += math.exp(-(kmv(g[k], g[j]) / R) ** 2) * shift
g = g.tolist(); g[-1] = g[0]
st = json.load(open('/home/claude/src/Onction-C-I-mapping-main/server/data/ng-states.geojson'))
polys = []
for f in st['features']:
    gm = f['geometry']; parts = gm['coordinates'] if gm['type'] == 'MultiPolygon' else [gm['coordinates']]
    for p in parts: polys.append(Path(p[0]))
inside = lambda p: any(P.contains_point(p) for P in polys)
bad = sum(any(not inside((a[0]+(b[0]-a[0])*t/10, a[1]+(b[1]-a[1])*t/10)) for t in range(11)) for a, b in zip(g, g[1:]))
json.dump([[round(x, 5), round(y, 5)] for x, y in g], open('loop5_band_adj.json', 'w'))
print('segments leaving Nigeria:', bad)
for s in STOPS:
    la, lo = live[s]; j = min(range(len(g)), key=lambda k: kmv(g[k], (lo, la))); p = g[j]
    print(f"  {s:16s} {kmv(p,(lo,la)):5.1f} km, band {'N' if p[1]>la else 'S'}{'E' if p[0]>lo else 'W'}")
