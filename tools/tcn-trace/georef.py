import json, math, numpy as np
from scipy.spatial import Delaunay
import re
syms = json.load(open('syms.json'))
GCP = eval(re.search(r'GCP = (\{.*?\})\n', open('trace.py').read(), re.S).group(1))
live = {l.split('|')[0]: (float(l.split('|')[1]), float(l.split('|')[2])) for l in open('live_subs.csv').read().splitlines()}
# not used as control points: coordinates that were guesses, or names not in the DB
LOW_CONF = {'New Ibadan', 'Okeagbe'}
ctrl = [(syms[i]['cx'], syms[i]['cy'], live[n][1], live[n][0], n) for i, n in GCP.items() if n in live and n not in LOW_CONF]
P = np.array([(c[0], c[1]) for c in ctrl]); LL = np.array([(c[2], c[3]) for c in ctrl])
def make(P, LL):
    tri = Delaunay(P)
    def f(pts):
        pts = np.atleast_2d(pts); s = tri.find_simplex(pts); out = np.zeros((len(pts), 2))
        for k, (pt, si) in enumerate(zip(pts, s)):
            if si < 0:   # outside hull: affine from the 3 nearest control points
                idx = np.argsort(((P-pt)**2).sum(1))[:3]
            else: idx = tri.simplices[si]
            A = np.c_[P[idx], np.ones(3)]
            coef = np.linalg.lstsq(A, LL[idx], rcond=None)[0]
            out[k] = np.r_[pt, 1] @ coef
        return out
    return f
def km(a, b):
    p = math.pi/180; d = math.sin((b[1]-a[1])*p/2)**2 + math.cos(a[1]*p)*math.cos(b[1]*p)*math.sin((b[0]-a[0])*p/2)**2
    return 2*6371*math.asin(math.sqrt(d))
# leave-one-out accuracy
errs = []
for k in range(len(ctrl)):
    m = np.ones(len(ctrl), bool); m[k] = False
    pr = make(P[m], LL[m])(P[k])[0]; errs.append((km(pr, LL[k]), ctrl[k][4]))
errs.sort()
e = np.array([x[0] for x in errs])
print(f'control points: {len(ctrl)} | leave-one-out error km: median {np.median(e):.1f}, 80th pct {np.percentile(e,80):.1f}, max {e.max():.1f}')
print('worst:', [(n, round(d, 1)) for d, n in errs[-6:]])
json.dump(dict(P=P.tolist(), LL=LL.tolist(), names=[c[4] for c in ctrl]), open('ctrl.json', 'w'))
