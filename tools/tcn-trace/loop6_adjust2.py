"""Second round of corrections to loop 6 (2026-11-24, from the live map):
 - top run: ~4.4 km above Sokoto and Katsina (clear of the dots/labels), and
   >= 8 km inside the border where it dips south between them (wide, smooth dip)
 - Kwara, bottom-left: the corner by Jebba dragged outward ~8 km"""
import json, math
import numpy as np
from matplotlib.path import Path
st = json.load(open('/home/claude/src/Onction-C-I-mapping-main/server/data/ng-states.geojson'))
polys = []
for f in st['features']:
    gm = f['geometry']; parts = gm['coordinates'] if gm['type'] == 'MultiPolygon' else [gm['coordinates']]
    for p in parts: polys.append(Path(p[0]))
inside = lambda p: any(P.contains_point(p) for P in polys)
live = {l.split('|')[0]: (float(l.split('|')[1]), float(l.split('|')[2])) for l in open('live_subs.csv').read().splitlines()}
g = np.array(json.load(open('loop6_band_adj.json')), float)
(sla, slo), (kla, klo) = live['Sokoto'], live['Katsina']
GAP, MARGIN = 0.04, 0.072
def border_lat(lon):
    lat = 13.5
    while lat > 12.5 and not inside((lon, lat)): lat -= 0.002
    return lat
lons = np.linspace(slo - 0.6, klo + 0.4, 161)
dotline = np.interp(lons, [slo, klo], [sla, kla]) + GAP
cap = np.array([border_lat(x) - MARGIN for x in lons])
tgt = np.minimum(dotline, cap)
# wide smoothing so the dip is a gentle sag, never a notch (min-filter then box blur)
k = 6
tgt = np.array([tgt[max(0, i-k):i+k+1].min() for i in range(len(tgt))])
for _ in range(3): tgt = np.convolve(np.pad(tgt, k, mode='edge'), np.ones(2*k+1)/(2*k+1), mode='valid')
target = lambda lon: float(np.interp(lon, lons, tgt))
for i, (lon, lat) in enumerate(g):
    if slo - 0.6 < lon < klo + 0.4 and lat > 12.6:
        w = min(1.0, max(0.0, (lat - 12.6) / 0.3)); w = w * w * (3 - 2 * w)
        g[i, 1] = lat + w * (target(lon) - lat) if lat > 12.85 else lat + w * min(0, target(lon) - lat)
# Kwara bottom-left: drag the corner near Jebba outward (south-west) ~8 km
CL = math.cos(math.radians(9.2))
kmv = lambda a, b: math.hypot((a[0]-b[0])*111.32*CL, (a[1]-b[1])*110.57)
jla, jlo = live['Jebba']
cands = [i for i in range(len(g)) if kmv(g[i], (jlo, jla)) < 40]
c = min(cands, key=lambda i: g[i][0] + g[i][1])               # the south-west-most point of the corner
d = np.array([-0.7, -0.7]); d /= np.linalg.norm(d)
shift = np.array([d[0] * 8 / (111.32 * CL), d[1] * 8 / 110.57])
for i in range(len(g)):
    g[i] += math.exp(-(kmv(g[i], g[c]) / 30) ** 2) * shift
g = g.tolist(); g[-1] = g[0]
json.dump([[round(x, 5), round(y, 5)] for x, y in g], open('loop6_band_adj2.json', 'w'))
# report
bad = 0
for a, b in zip(g, g[1:]):
    if any(not inside((a[0]+(b[0]-a[0])*t/20, a[1]+(b[1]-a[1])*t/20)) for t in range(21)): bad += 1
print('segments leaving Nigeria:', bad)
mn = min(border_lat(x) - max([p[1] for p in g if abs(p[0]-x) < 0.03] or [0]) for x in np.linspace(6.6, 7.4, 33))
print('closest approach to the border along the top: %.1f km' % (mn * 110.57))
for n in ['Sokoto', 'Katsina', 'Kainji', 'Jebba', 'Shiroro']:
    la, lo = live[n]; j = min(range(len(g)), key=lambda i: kmv(g[i], (lo, la))); p = g[j]
    print(f"  {n:9s} {kmv(p,(lo,la)):5.1f} km, band {'N' if p[1]>la else 'S'}{'E' if p[0]>lo else 'W'} of it")
