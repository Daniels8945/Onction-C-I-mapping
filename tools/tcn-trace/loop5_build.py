import os, json, math, numpy as np
os.environ['LAT0'] = '7.8'
exec(open('loopband.py').read().split("if __name__")[0])
from matplotlib.path import Path
STOPS = ['Ikeja West','Ayede (Ibadan)','Osogbo','Ganmo (Ilorin)','Jebba','Shiroro','Kaduna','Makeri (Jos)',
         'Apir/Makurdi','Ugwuaji','Ikot Ekpene','Alaoji','Onitsha','Benin','Omotosho']
g = run('loop5', STOPS)
json.dump(g, open('loop5_band.json', 'w'))
st = json.load(open('/home/claude/src/Onction-C-I-mapping-main/server/data/ng-states.geojson'))
polys = []
for f in st['features']:
    gm = f['geometry']; parts = gm['coordinates'] if gm['type'] == 'MultiPolygon' else [gm['coordinates']]
    for p in parts: polys.append(Path(p[0]))
inside = lambda p: any(P.contains_point(p) for P in polys)
segs_out = [i for i, (a, b) in enumerate(zip(g, g[1:])) if any(not inside((a[0]+(b[0]-a[0])*t/10, a[1]+(b[1]-a[1])*t/10)) for t in range(11))]
print('points', len(g), '| segments leaving Nigeria (border or coast):', len(segs_out))
if segs_out: print('   around', sorted({(round(g[i][1],2), round(g[i][0],2)) for i in segs_out})[:12])
for s in STOPS:
    lat, lon = live[s]; j = min(range(len(g)), key=lambda i: km(g[i], (lon, lat))); p = g[j]
    print(f"  {s:16s} {km(p,(lon,lat)):5.1f} km, band {'N' if p[1]>lat else 'S'}{'E' if p[0]>lon else 'W'}")
