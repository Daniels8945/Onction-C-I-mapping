"""Clean up loop 5 after the station pulls: even resampling, then alternate
smoothing with the ~2.5 km station rule until both hold. Stronger smoothing over
Lagos, where TCN's cyan loops around the inset box."""
import json, math, numpy as np
src = open('loop5_adjust.py').read()
exec(src.split('g = np.array')[0])          # live, STOPS, CL, kmv
exec('def neighbour_gap' + src.split('def neighbour_gap')[1].split('for rnd')[0])
g = np.array(json.load(open('loop5_band_adj.json')), float)[:-1]
def resample(p, step_km=1.2):
    P = np.vstack([p, p[:1]]); seg = [kmv(P[i], P[i+1]) for i in range(len(P)-1)]
    cum = np.r_[0, np.cumsum(seg)]; n = int(cum[-1] / step_km)
    t = np.linspace(0, cum[-1], n, endpoint=False)
    return np.c_[np.interp(t, cum, P[:, 0]), np.interp(t, cum, P[:, 1])]
def smooth(p, sigma_pts):
    n = len(p); out = np.empty_like(p)
    for i in range(n):
        s = sigma_pts[i]; k = int(3 * s) + 1
        idx = np.arange(i - k, i + k + 1) % n; w = np.exp(-((np.arange(-k, k + 1)) / s) ** 2 / 2)
        out[i] = (p[idx] * w[:, None]).sum(0) / w.sum()
    return out
def pull(p, rounds=2, TARGET=2.5, rmax=30.0):
    for _ in range(rounds):
        for i, s in enumerate(STOPS):
            la, lo = live[s]; c = np.array([lo, la])
            j = int(np.argmin([kmv(q, c) for q in p])); d = kmv(p[j], c)
            if abs(d - TARGET) < 0.3: continue
            # nearest band point *on the station's own side* (TCN's side never flips)
            u = SIDE[s]
            cand = [k for k in range(len(p)) if np.dot([(p[k]-c)[0]*111.32*CL, (p[k]-c)[1]*110.57], u) > 0 and kmv(p[k], c) < 40]
            j = min(cand, key=lambda k: kmv(p[k], c)) if cand else j
            if abs(kmv(p[j], c) - TARGET) < 0.3 and cand: continue
            shift = c + np.array([u[0]*TARGET/(111.32*CL), u[1]*TARGET/110.57]) - p[j]
            R = max(6.0, min(rmax, 0.3 * neighbour_gap(i)))
            w = np.exp(-(np.array([kmv(q, p[j]) for q in p]) / R) ** 2)
            p = p + w[:, None] * shift
    return p
base = np.array(json.load(open('loop5_band_adj.json')), float)
SIDE = {}
for s_ in STOPS:
    la, lo = live[s_]; c = np.array([lo, la]); j = int(np.argmin([kmv(q, c) for q in base])); v = base[j] - c
    vk = np.array([v[0]*111.32*CL, v[1]*110.57]); SIDE[s_] = vk / (np.linalg.norm(vk) or 1)
SIDE['Ganmo (Ilorin)'] = np.array([-1.0, 0.0])      # TCN wraps the cyan round the west of Ganmo
SIDE['Ikeja West'] = np.array([0.0, 1.0])           # pass Lagos on the north fringe, clear of the dense dot cluster
g = resample(g)
lagos = lambda q: (2.8 < q[0] < 4.6 and 6.2 < q[1] < 7.2) or (4.2 < q[0] < 5.2 and 7.9 < q[1] < 9.1) or (7.4 < q[0] < 8.0 and 5.3 < q[1] < 6.0)   # Lagos inset; Jebba–Ganmo–Osogbo hairpin; Ikot Ekpene S-bend
for it in range(4):
    sig = np.array([10.0 if lagos(q) else 3.0 for q in g])          # points ≈ 1.2 km apart
    g = smooth(g, sig); g = pull(g)
g = smooth(g, np.array([1.5] * len(g)))                            # final light pass
g = pull(g, rounds=6, rmax=10.0)                                   # re-seat stations after it, tightly
ALL = {n: np.array([lo, la]) for n, (la, lo) in live.items()}
def clear(p, MIN=2.0, rounds=4):
    for _ in range(rounds):
        moved = False
        for n, c in ALL.items():
            dd = np.array([kmv(q, c) for q in p]); j = int(np.argmin(dd))
            if dd[j] >= MIN: continue
            v = p[j] - c; vk = np.array([v[0]*111.32*CL, v[1]*110.57])
            u = SIDE[n] if n in SIDE else vk / (np.linalg.norm(vk) or 1)
            shift = c + np.array([u[0]*MIN*1.05/(111.32*CL), u[1]*MIN*1.05/110.57]) - p[j]
            w = np.exp(-(dd / 4.0) ** 2); p = p + w[:, None] * shift; moved = True
        if not moved: break
    return p
g = clear(g)
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; ab = b - a; Lh = np.linalg.norm(ab) or 1e-12
    d = [abs(ab[0]*(q[1]-a[1]) - ab[1]*(q[0]-a[0]))/Lh for q in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    return rdp(pts[:i+1], eps)[:-1] + rdp(pts[i:], eps) if d[i-1] > eps else [pts[0], pts[-1]]
pts = [np.array(q) for q in g]; h = len(pts) // 2
out = rdp(pts[:h+1], 0.0015)[:-1] + rdp(pts[h:] + [pts[0]], 0.0015)
out = [[round(float(x), 5), round(float(y), 5)] for x, y in out]; out[-1] = out[0]
json.dump(out, open('loop5_band_final.json', 'w'))
# --- checks
st = json.load(open('/home/claude/src/Onction-C-I-mapping-main/server/data/ng-states.geojson'))
polys = []
for f in st['features']:
    gm = f['geometry']; parts = gm['coordinates'] if gm['type'] == 'MultiPolygon' else [gm['coordinates']]
    for p in parts: polys.append(Path(p[0]))
inside = lambda p: any(P.contains_point(p) for P in polys)
bad = sum(any(not inside((a[0]+(b[0]-a[0])*t/10, a[1]+(b[1]-a[1])*t/10)) for t in range(11)) for a, b in zip(out, out[1:]))
# sharpest turn measured over ~3 km either side
R = resample(np.array(out[:-1]), 1.0); turns = []
for i in range(len(R)):
    a, b, c = R[i-3], R[i], R[(i+3) % len(R)]
    v1, v2 = b - a, c - b
    ang = math.degrees(math.acos(max(-1, min(1, np.dot(v1, v2) / (np.linalg.norm(v1)*np.linalg.norm(v2) or 1)))))
    turns.append((ang, round(b[1], 2), round(b[0], 2)))
turns.sort(reverse=True)
print('points', len(out), '| segments leaving Nigeria:', bad, '| sharpest turns (deg, lat, lon):', turns[:4])
O = np.array(out)
for s in STOPS:
    la, lo = live[s]; c = np.array([lo, la]); u = SIDE[s]
    own = [kmv(q, c) for q in O if np.dot([(q-c)[0]*111.32*CL, (q-c)[1]*110.57], u) > 0 and kmv(q, c) < 40]
    other = [kmv(q, c) for q in O if np.dot([(q-c)[0]*111.32*CL, (q-c)[1]*110.57], u) <= 0 and kmv(q, c) < 40]
    print(f"  {s:16s} TCN side {min(own):4.1f} km | nearest on the far side {min(other) if other else 99:5.1f} km")
