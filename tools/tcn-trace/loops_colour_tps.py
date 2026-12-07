"""Colour-trace every TCN loop and georeference it with the QGIS/GDAL thin-plate
spline (tools/tcn-trace/qgis/tcn_gcp.vrt). Where a loop's colour is painted over by
another loop, that stretch is filled from the same loop's PDF vector path."""
import json, math, subprocess, sys, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize, disk, dilation
from matplotlib.path import Path
Image.MAX_IMAGE_PIXELS = None
COL = {'loop1': (0,255,0), 'loop2': (114,0,28), 'loop3': (255,0,255), 'loop4': (255,255,0), 'loop5': (0,255,255), 'loop6': (74,0,149)}
S = 600/72
IM = np.asarray(Image.open('hi-1.png').convert('RGB')).astype(int)
LV = json.load(open('loops_vec.json'))
st = json.load(open('/home/claude/src/Onction-C-I-mapping-main/server/data/ng-states.geojson')); polys = []
for f in st['features']:
    gm = f['geometry']; parts = gm['coordinates'] if gm['type'] == 'MultiPolygon' else [gm['coordinates']]
    for p in parts: polys.append(Path(p[0]))
inside = lambda p: any(P.contains_point(p) for P in polys)
def trace(k):
    V = np.array(max(LV[k], key=lambda d: len(d['pts']))['pts'])
    Vpx = np.c_[V[:, 1]*S, (595 - V[:, 0])*S]
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(Vpx, axis=0).T))]; t = np.arange(0, seg[-1], 1.0)
    Dn = np.c_[np.interp(t, seg, Vpx[:, 0]), np.interp(t, seg, Vpx[:, 1])]
    mask = (np.abs(IM - np.array(COL[k])).sum(2) <= 60)
    x0, y0 = np.floor(Dn.min(0) - 40).astype(int).clip(0); x1, y1 = np.ceil(Dn.max(0) + 40).astype(int)
    sub = dilation(mask[y0:y1, x0:x1], disk(7))
    sk = skeletonize(sub); ys, xs = np.nonzero(sk); P = np.c_[xs + x0, ys + y0].astype(float)
    d, idx = cKDTree(Dn).query(P); keep = d < 20; P, idx = P[keep], idx[keep]
    cov = np.zeros(len(Dn), bool); cov[idx] = True
    cov = ndimage.binary_closing(cov, structure=np.ones(7))          # tiny holes aren't gaps
    pts = {}                                                         # arc index -> point
    for p, i in zip(P, idx): pts.setdefault(i // 4, []).append(p)
    out, from_vec = [], 0
    for b in range(0, len(Dn) // 4 + 1):
        if b in pts: out.append(np.mean(pts[b], axis=0))
        elif not cov[min(b*4, len(Dn)-1)]: out.append(Dn[min(b*4, len(Dn)-1)]); from_vec += 1
    colour_pct = 100 * (1 - from_vec / max(1, len(out)))
    # georeference: 600dpi px -> 300dpi px -> TPS lon/lat (same transform as the QGIS GeoTIFF)
    inp = "\n".join(f"{x/2:.2f} {y/2:.2f}" for x, y in out) + "\n"
    r = subprocess.run(['gdaltransform', '-tps', 'qgis/tcn_gcp.vrt'], input=inp, capture_output=True, text=True, check=True)
    ll = np.array([[float(a), float(b)] for a, b, *_ in (l.split() for l in r.stdout.strip().splitlines())])
    # jitter smoothing only, then simplify
    n = len(ll); s = 2.0; kk = int(3*s) + 1; w = np.exp(-(np.arange(-kk, kk+1)/s)**2/2); w /= w.sum()
    sm = np.array([(ll[np.arange(i-kk, i+kk+1) % n] * w[:, None]).sum(0) for i in range(n)])
    def rdp(q, eps):
        if len(q) < 3: return q
        a, b = q[0], q[-1]; ab = b - a; L = np.linalg.norm(ab) or 1e-12
        dd = [abs(ab[0]*(z[1]-a[1]) - ab[1]*(z[0]-a[0]))/L for z in q[1:-1]]; i = int(np.argmax(dd)) + 1
        return rdp(q[:i+1], eps)[:-1] + rdp(q[i:], eps) if dd[i-1] > eps else [q[0], q[-1]]
    Q = [np.array(z) for z in sm]; h = len(Q)//2
    g = rdp(Q[:h+1], 0.002)[:-1] + rdp(Q[h:] + [Q[0]], 0.002)
    g = [[round(float(x), 5), round(float(y), 5)] for x, y in g]; g[-1] = g[0]
    bad = [(round(a[1], 2), round(a[0], 2)) for a, b in zip(g, g[1:]) if any(not inside((a[0]+(b[0]-a[0])*t/10, a[1]+(b[1]-a[1])*t/10)) for t in range(11))]
    def inter(p1, p2, p3, p4):
        d = (p2[0]-p1[0])*(p4[1]-p3[1]) - (p2[1]-p1[1])*(p4[0]-p3[0])
        if d == 0: return False
        t = ((p3[0]-p1[0])*(p4[1]-p3[1]) - (p3[1]-p1[1])*(p4[0]-p3[0]))/d; u = ((p3[0]-p1[0])*(p2[1]-p1[1]) - (p3[1]-p1[1])*(p2[0]-p1[0]))/d
        return 0 < t < 1 and 0 < u < 1
    selfx = sum(inter(g[i], g[i+1], g[j], g[j+1]) for i in range(len(g)-1) for j in range(i+2, len(g)-1) if not (i == 0 and j == len(g)-2))
    json.dump(g, open(f'{k}_tps_clean.json', 'w'))
    print(f"{k} #{'%02X%02X%02X' % COL[k]}: {len(g)} pts | colour-traced {colour_pct:.0f}% (rest from its own PDF path under other loops) | leaves Nigeria: {len(bad)} {bad[:4]} | self-crossings: {selfx}")
for k in sys.argv[1:] or COL: trace(k)
