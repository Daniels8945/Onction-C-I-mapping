import json, math, numpy as np, re
exec(open('georef.py').read().split('# leave-one-out')[0])
newpos = json.load(open('new_pos.json')); inv = {n: i for i, n in GCP.items()}
coord = dict(live); coord.update({n: tuple(v) for n, v in newpos.items()})
names = [n for n in inv if n in coord]
F = make(np.array([[syms[inv[n]]['cx'], syms[inv[n]]['cy']] for n in names]), np.array([[coord[n][1], coord[n][0]] for n in names]))
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; ab = (b[0]-a[0], b[1]-a[1]); Lh = math.hypot(*ab) or 1e-9
    d = [abs(ab[0]*(p[1]-a[1]) - ab[1]*(p[0]-a[0]))/Lh for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    return rdp(pts[:i+1], eps)[:-1] + rdp(pts[i:], eps) if d[i-1] > eps else [pts[0], pts[-1]]
def loop_geo(loop_id, eps=0.25):
    L = json.load(open('loops_vec.json'))[loop_id]
    pts = max(L, key=lambda d: len(d['pts']))['pts']
    pts = [tuple(p) for p in pts]; h = len(pts)//2
    pts = rdp(pts[:h+1], eps)[:-1] + rdp(pts[h:], eps)   # closed ring: simplify each half
    ll = F(np.array(pts)).tolist()
    return [[round(x, 5), round(y, 5)] for x, y in ll], pts
if __name__ == '__main__':
    g, raw = loop_geo('loop6')
    json.dump(g, open('loop6_geo.json', 'w'))
    print('loop6 traced:', len(g), 'points after simplification; closed:', g[0] == g[-1])
    # distance from each loop stop (substation) to the traced band, in km
    stops = ["Kainji","Jebba","Shiroro","Kaduna","Kumbotso (Kano)","New Kano TS","Katsina","Sokoto","Birnin Kebbi"]
    for n in stops:
        lat, lon = coord[n]
        d = min(km((lon, lat), tuple(p)) for p in g)
        print(f'  {n:18s} band passes {d:5.1f} km from the substation')
