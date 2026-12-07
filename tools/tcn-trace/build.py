import json, numpy as np, re, math
exec(open('georef.py').read().split('# leave-one-out')[0])
paths = json.load(open('paths.json'))['paths']
newpos = json.load(open('new_pos.json'))
inv = {n: i for i, n in GCP.items()}
coord = dict(live); coord.update({n: tuple(v) for n, v in newpos.items()})       # name -> (lat, lon)
# control points: every ring that has a final coordinate -> transform is exact at all line ends
names = [n for n in inv if n in coord]
Pc = np.array([[syms[inv[n]]['cx'], syms[inv[n]]['cy']] for n in names]); LLc = np.array([[coord[n][1], coord[n][0]] for n in names])
f = make(Pc, LLc)
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = np.array(pts[0]), np.array(pts[-1]); ab = b - a; L = np.hypot(*ab) or 1e-9
    d = [abs(ab[0]*(p[1]-a[1]) - ab[1]*(p[0]-a[0])) / L for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i-1] > eps: return rdp(pts[:i+1], eps)[:-1] + rdp(pts[i:], eps)
    return [pts[0], pts[-1]]
lines = []
for p in paths:
    a, b = p['a'], p['b']
    ca, cb = (syms[inv[a]]['cx'], syms[inv[a]]['cy']), (syms[inv[b]]['cx'], syms[inv[b]]['cy'])
    pts = [ca] + [tuple(q) for q in p['pts']] + [cb]           # run centre to centre
    pts = rdp(pts, 0.35)
    ll = f(np.array(pts)).tolist()
    ll[0] = [coord[a][1], coord[a][0]]; ll[-1] = [coord[b][1], coord[b][0]]
    ll = [[round(x, 5), round(y, 5)] for x, y in ll]
    L = sum(km(ll[i], ll[i+1]) for i in range(len(ll)-1))
    lines.append(dict(a=a, b=b, geom=ll, km=round(L, 2), straight=round(km(ll[0], ll[-1]), 2)))
# ---- compare with stored lines ------------------------------------------------
E = [l.split('|') for l in open('live_edges.csv').read().splitlines()]
stored = {}
for a, b, k, st in E: stored.setdefault(tuple(sorted((a, b))), []).append((a, b, float(k), st))
for L in lines:
    key = tuple(sorted((L['a'], L['b']))); rows = stored.get(key, [])
    sts = {r[3] for r in rows}
    if not rows: L['action'] = 'add'
    elif sts & {'proposed', 'ongoing'}: L['action'] = 'geom'; L['stored'] = rows
    else: L['action'] = 'parallel'; L['stored'] = rows        # pair stored only as existing -> red is a 2nd circuit
traced = {tuple(sorted((L['a'], L['b']))) for L in lines}
untraced = [(a, b, k, st) for (a, b, k, st) in E if st != 'existing' and tuple(sorted((a, b))) not in traced]
json.dump(dict(lines=lines, untraced=untraced, newpos=newpos), open('result.json', 'w'))
from collections import Counter
print(Counter(L['action'] for L in lines))
for act in ('add', 'parallel', 'geom'):
    print(f'\n== {act}')
    for L in sorted(lines, key=lambda L: (L['a'], L['b'])):
        if L['action'] == act:
            extra = '' if act == 'add' else '  stored: ' + ', '.join(f"{r[3]} {r[2]}km" for r in L['stored'])
            print(f"  {L['a']} — {L['b']}: traced {L['km']} km over {len(L['geom'])} pts{extra}")
print('\n== stored proposed/ongoing NOT on the traced red network:')
for r in untraced: print('  ', r)
