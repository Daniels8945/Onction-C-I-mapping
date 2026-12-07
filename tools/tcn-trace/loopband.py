"""Transfer a TCN loop band onto real coordinates using a corridor-local
rubber sheet built from the loop's own stops (PDF ring -> real substation),
points along each stop-to-stop chord, and offset points either side of it
(scaled per hop), so the drawn curves keep their shape and position relative
to the real corridor."""
import json, math, re, numpy as np
from scipy.spatial import Delaunay
syms = json.load(open('syms.json'))
GCP = eval(re.search(r'GCP = (\{.*?\})\n', open('trace.py').read(), re.S).group(1)); inv = {n: i for i, n in GCP.items()}
live = {l.split('|')[0]: (float(l.split('|')[1]), float(l.split('|')[2])) for l in open('live_subs.csv').read().splitlines()}
live.update({n: tuple(v) for n, v in json.load(open('new_pos.json')).items()})
LAT0 = float(__import__("os").environ.get("LAT0", 10.5)); CL = math.cos(math.radians(LAT0))
toxy = lambda lat, lon: np.array([lon * CL, lat])          # local equirectangular (deg-lat units)
tolonlat = lambda x, y: (x / CL, y)
def band(loop_id):
    L = json.load(open('loops_vec.json'))[loop_id]; return [tuple(p) for p in max(L, key=lambda d: len(d['pts']))['pts']]
def build(loop_id, stops, D=12.0, ts=(0.15, 0.3, 0.45, 0.6, 0.75, 0.9)):
    P = [np.array([syms[inv[s]]['cx'], syms[inv[s]]['cy']]) for s in stops]
    R = [toxy(*live[s]) for s in stops]
    # orientation: does PDF→real flip handedness?
    A = np.c_[np.array(P), np.ones(len(P))]; M = np.linalg.lstsq(A, np.array(R), rcond=None)[0][:2]
    flip = np.sign(np.linalg.det(M))
    rot = lambda v: np.array([-v[1], v[0]])
    src, dst = [], []
    n = len(stops)
    hop = []
    for i in range(n):
        j = (i + 1) % n
        dp, dr = P[j] - P[i], R[j] - R[i]
        s = np.linalg.norm(dr) / np.linalg.norm(dp)            # real units per PDF pt on this hop
        hop.append((dp / np.linalg.norm(dp), dr / np.linalg.norm(dr), s))
        for t in ts:
            cp, cr = P[i] + t * dp, R[i] + t * dr
            np_, nr = rot(hop[-1][0]), rot(hop[-1][1]) * flip
            for k in (-2.5, -1, 0, 1, 2.5):
                src.append(cp + k * D * np_); dst.append(cr + k * D * s * nr)
    for i in range(n):                                         # stops: average the two hops' frames
        a, b = hop[i - 1], hop[i]
        np_ = rot(a[0] + b[0]); np_ /= np.linalg.norm(np_)
        nr = rot(a[1] + b[1]) * flip; nr /= np.linalg.norm(nr); s = (a[2] + b[2]) / 2
        for k in (-2.5, -1, 0, 1, 2.5):
            src.append(P[i] + k * D * np_); dst.append(R[i] + k * D * s * nr)
    src, dst = np.array(src), np.array(dst); tri = Delaunay(src)
    def f(pts):
        out = []
        for pt in np.atleast_2d(pts):
            si = tri.find_simplex(pt)
            idx = tri.simplices[si] if si >= 0 else np.argsort(((src - pt) ** 2).sum(1))[:3]
            coef = np.linalg.lstsq(np.c_[src[idx], np.ones(3)], dst[idx], rcond=None)[0]
            out.append(np.r_[pt, 1] @ coef)
        return np.array(out)
    return f
def chaikin(pts, it=2):
    for _ in range(it):
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(pts[-1]); pts = q
    return pts
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; ab = b - a; Lh = np.linalg.norm(ab) or 1e-12
    d = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / Lh for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    return rdp(pts[:i + 1], eps)[:-1] + rdp(pts[i:], eps) if d[i - 1] > eps else [pts[0], pts[-1]]
def run(loop_id, stops):
    f = build(loop_id, stops)
    b = band(loop_id); xy = f(np.array(b))
    xy = [np.array(p) for p in xy]
    h = len(xy) // 2
    xy = rdp(xy[:h + 1], 0.004)[:-1] + rdp(xy[h:], 0.004)        # ~0.4 km tolerance
    xy = chaikin(xy, 2)
    ll = [[round(tolonlat(*p)[0], 5), round(tolonlat(*p)[1], 5)] for p in xy]
    ll[-1] = ll[0]
    return ll
def km(a, b):
    p = math.pi / 180; d = math.sin((b[1] - a[1]) * p / 2) ** 2 + math.cos(a[1] * p) * math.cos(b[1] * p) * math.sin((b[0] - a[0]) * p / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(d))
if __name__ == '__main__':
    STOPS = ['Kainji', 'Jebba', 'Shiroro', 'Kaduna', 'Zaria', 'Kumbotso (Kano)', 'New Kano TS', 'Katsina', 'Sokoto', 'Birnin Kebbi']
    g = run('loop6', STOPS)
    json.dump(g, open('loop6_band.json', 'w'))
    print('points', len(g))
    for s in STOPS + ['Millennium City']:
        lat, lon = live[s]; print(f'  {s:18s} band passes {min(km((lon, lat), p) for p in g):5.1f} km away')
