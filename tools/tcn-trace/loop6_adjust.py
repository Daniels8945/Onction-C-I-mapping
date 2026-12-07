"""User corrections to the loop 6 band (2026-11-24, by eye on the live map):
 1. top run: bring down so it stays inside Nigeria, ~4 km above Katsina
 2. Kainji / New Bussa: band was outside (SW) -> pass just inside the station
 3. Shiroro: bring the band a little closer (~2 km)"""
import json, math
import numpy as np
g = np.array(json.load(open('loop6_band.json')), float)
live = {l.split('|')[0]: (float(l.split('|')[1]), float(l.split('|')[2])) for l in open('live_subs.csv').read().splitlines()}
CL = math.cos(math.radians(11))
def kmv(a, b): return math.hypot((a[0]-b[0])*111.32*CL, (a[1]-b[1])*110.57)
# --- 1. top: everything above the Sokoto–Katsina line + 0.035° is compressed down to it
(sla, slo), (kla, klo) = live['Sokoto'], live['Katsina']
target = lambda lon: sla + (kla - sla) * min(1, max(0, (lon - slo) / (klo - slo))) + 0.035
for i, (lon, lat) in enumerate(g):
    if 4.6 < lon < 8.1:
        t = target(lon)
        if lat > t:
            w = min(1.0, max(0.0, (lat - 12.6) / 0.35)); w = w * w * (3 - 2 * w)   # smoothstep: corners blend in
            g[i, 1] = lat - w * (lat - t)
# --- 2/3. local pulls: move the band's nearest point to a target, Gaussian falloff along the band
def pull(name, offset_km, toward, R_km):
    la, lo = live[name]; c = np.array([lo, la])
    j = min(range(len(g)), key=lambda i: kmv(g[i], c))
    d = np.array(toward, float); d /= np.linalg.norm(d)
    tgt = c + np.array([d[0] * offset_km / (111.32 * CL), d[1] * offset_km / 110.57])
    shift = tgt - g[j]
    for i in range(len(g)):
        w = math.exp(-(kmv(g[i], g[j]) / R_km) ** 2)
        g[i] += w * shift
    return kmv(g[j], c)
pull('Kainji', 2.0, (1, 0.15), 45)            # just inside (east of) Kainji / New Bussa
pull('Shiroro', 2.0, (0.55, -0.85), 30)       # keep its side (SE), but close in
g = g.tolist(); g[-1] = g[0]
json.dump([[round(x, 5), round(y, 5)] for x, y in g], open('loop6_band_adj.json', 'w'))
for n in ['Katsina', 'Sokoto', 'Kainji', 'Jebba', 'Shiroro', 'Kaduna', 'Zaria', 'Kumbotso (Kano)', 'Birnin Kebbi']:
    la, lo = live[n]; j = min(range(len(g)), key=lambda i: kmv(g[i], (lo, la))); p = g[j]
    print(f"  {n:16s} {kmv(p,(lo,la)):5.1f} km, band {'N' if p[1]>la else 'S'}{'E' if p[0]>lo else 'W'} of it")
