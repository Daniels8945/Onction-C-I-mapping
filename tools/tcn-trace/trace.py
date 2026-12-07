"""Trace TCN map red (proposed 330kV) lines from PDF vectors into a
ring-to-ring centre-line graph. Outputs paths.json: one entry per
substation pair joined by a drawn red line, with the polyline in PDF space."""
import json, math, itertools
import numpy as np
from skimage.draw import line as draw_line
from skimage.morphology import skeletonize, disk, binary_dilation

V = json.load(open('vec.json'))
syms = json.load(open('syms.json'))

# Hand-verified ring -> substation name (symbol index from syms.json).
# Ambiguous label reads were corrected by position (see notes in chat).
GCP = {4:'Birnin Kebbi',5:'Daura',6:'Kainji',7:'Niamey',10:'Kaduna',11:'Wukari',
 12:'Mayo Belwa',13:'Dutse',14:'Azare',15:'Potiskum',16:'Biu',17:'Little Gombi',
 18:'Ugwuaji',58:'New Haven',19:'Alkaleri',20:'Jalingo',21:'Kumbotso (Kano)',
 52:'New Kano TS',22:'New Apo',23:'Lafia',24:'Gombe',25:'Yola',26:'Gwiwa',
 27:'Zungeru',28:'Abakaliki',29:'Lokoja',30:'Obajana',31:'Osogbo',32:'Ikeja West',
 33:'Akure',34:'Benin',37:'Delta/Ughelli',38:'Ajaokuta',40:'Onitsha',77:'Awka',
 42:'Calabar Trx',43:'Ayangba',44:'Ogoja',46:'Alaoji',48:'Yenagoa',49:'Mambila',
 50:'Sokoto',51:'Gwagwalada',53:'Jebba',54:'Ganmo (Ilorin)',55:'Ayede (Ibadan)',
 59:'Ado Ekiti',60:'Shiroro',61:'Lugbe',62:'Katampe',63:'Makeri (Jos)',
 64:'Apir/Makurdi',65:'Millennium City',66:'Zaria',67:'Damaturu',68:'New Maiduguri',
 69:'New Ibadan',70:'Jogana',71:'Kaiama',72:'Parakuyi',73:'Ikom',74:'Okeagbe',
 80:'Omoku',82:'Ikot Ekpene',85:'Ihiala',90:'Omotosho',107:'Dosso',112:'Gazuoa',
 92:'Sakete',88:'Akangba',94:'Aja/Ajah',98:'Egbin',99:'Alagbon',
 39:'Okpai', 8:'Katsina', 9:'Unnamed Ongoing 01',
 102:'New Agbara', 79:'Unnamed Proposed 40', 96:'Ogijo', 89:'Oke-Aro', 101:'Ejigbo',
 103:'Ijora 330kV', 56:'Olorunsogo', 97:'Lekki 132kV', 57:'Benin North'}

S = 8.0                       # raster px per PDF pt
X0, Y0, X1, Y1 = 30, 20, 530, 620
W, H = int((X1-X0)*S), int((Y1-Y0)*S)
img = np.zeros((H, W), bool)
for s in V['segs']:
    (ax, ay), (bx, by) = s['a'], s['b']
    if ay > 600 or by > 600: continue          # legend swatch
    r0, c0 = int((ay-Y0)*S), int((ax-X0)*S); r1, c1 = int((by-Y0)*S), int((bx-X0)*S)
    rr, cc = draw_line(r0, c0, r1, c1); img[rr, cc] = True
img = binary_dilation(img, disk(int(1.3*S)))     # merge double/triple strokes
sk = skeletonize(img)

# ---- contract ring discs out of the skeleton ------------------------------
rings = {i: syms[i] for i in GCP}
disc_of = {}                                   # pixel -> ring id
for i, r in rings.items():
    R = (r['r'] + 1.2) * S
    cx, cy = (r['cx']-X0)*S, (r['cy']-Y0)*S
    for yy in range(int(cy-R)-1, int(cy+R)+2):
        for xx in range(int(cx-R)-1, int(cx+R)+2):
            if 0 <= yy < H and 0 <= xx < W and (xx-cx)**2 + (yy-cy)**2 <= R*R:
                disc_of[(yy, xx)] = i
ys, xs = np.nonzero(sk)
pix = {p for p in zip(ys.tolist(), xs.tolist()) if p not in disc_of}
N8 = [(dy, dx) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx]
nb = lambda p: [(p[0]+dy, p[1]+dx) for dy, dx in N8 if (p[0]+dy, p[1]+dx) in pix]
def touch_ring(p, rad=int(1.0*S)):
    for dy in range(-rad, rad+1):
        for dx in range(-rad, rad+1):
            q = (p[0]+dy, p[1]+dx)
            if q in disc_of: return disc_of[q]
    return None
deg = {p: len(nb(p)) for p in pix}
nodepix = {p for p, d in deg.items() if d != 2}
node_of, nodes, node_ring = {}, [], []
for p in nodepix:
    if p in node_of: continue
    stack, comp = [p], []; node_of[p] = len(nodes)
    while stack:
        q = stack.pop(); comp.append(q)
        for r in nb(q):
            if r in nodepix and r not in node_of: node_of[r] = len(nodes); stack.append(r)
    cy = sum(q[0] for q in comp)/len(comp); cx = sum(q[1] for q in comp)/len(comp)
    nodes.append((cx/S+X0, cy/S+Y0))
    rg = None
    if all(deg[q] <= 1 for q in comp):            # free end: does it touch a ring?
        for q in comp:
            rg = touch_ring(q)
            if rg is not None: break
    if rg is None:                                # end or junction just outside a ring's disc
        x, y = nodes[-1]
        best = min(rings, key=lambda i: math.hypot(rings[i]['cx']-x, rings[i]['cy']-y))
        if math.hypot(rings[best]['cx']-x, rings[best]['cy']-y) <= rings[best]['r'] + 3.5: rg = best
    node_ring.append(rg)
edges, seen = [], set()
for p in nodepix:
    for q in nb(p):
        if q in nodepix:
            if node_of[q] != node_of[p] and (p, q) not in seen:
                seen.add((p, q)); seen.add((q, p))
                edges.append(dict(u=node_of[p], v=node_of[q], pts=[nodes[node_of[p]], nodes[node_of[q]]]))
            continue
        if (p, q) in seen: continue
        path, prev, cur = [p], p, q
        while cur not in nodepix:
            path.append(cur)
            nxt = [r for r in nb(cur) if r != prev and r not in path[-4:]]
            if not nxt: break
            prev, cur = cur, nxt[0]
        path.append(cur); seen.add((p, q)); seen.add((cur, path[-2]))
        if cur in node_of:
            edges.append(dict(u=node_of[p], v=node_of[cur], pts=[(c/S+X0, r/S+Y0) for r, c in path]))
uniq = {}
for e in edges:
    k = (min(e['u'], e['v']), max(e['u'], e['v']), round(len(e['pts'])/4))
    uniq.setdefault(k, e)
edges = list(uniq.values())
plen = lambda pts: sum(math.dist(pts[i], pts[i+1]) for i in range(len(pts)-1))

# ---- prune short spurs (free ends not on a ring) --------------------------
for _ in range(4):
    cnt = {}
    for e in edges: cnt[e['u']] = cnt.get(e['u'], 0)+1; cnt[e['v']] = cnt.get(e['v'], 0)+1
    edges = [e for e in edges if not (
        ((cnt[e['u']] == 1 and node_ring[e['u']] is None) or (cnt[e['v']] == 1 and node_ring[e['v']] is None))
        and plen(e['pts']) < 3.0)]

# ---- walk ring -> ring with direction rules at junctions ------------------
adj = {}
for ei, e in enumerate(edges):
    adj.setdefault(e['u'], []).append(ei); adj.setdefault(e['v'], []).append(ei)
def oriented(ei, frm):
    e = edges[ei]; return e['pts'] if e['u'] == frm else e['pts'][::-1]
def heading(pts, at_start, d=3.0):
    """unit direction leaving the junction along pts (pts[0] is the junction if at_start)."""
    seq = pts if at_start else pts[::-1]
    o = seq[0]
    for p in seq[1:]:
        if math.dist(o, p) >= d: break
    v = (p[0]-o[0], p[1]-o[1]); n = math.hypot(*v) or 1
    return (v[0]/n, v[1]/n)
ang = lambda a, b: math.degrees(math.acos(max(-1, min(1, a[0]*b[0]+a[1]*b[1]))))
def allowed_next(j, ein):
    """edges allowed after arriving at junction j via edge ein."""
    inc = heading(oriented(ein, j), True)           # direction pointing back along incoming
    outs = [ei for ei in adj[j] if ei != ein]
    hd = {ei: heading(oriented(ei, j), True) for ei in outs}
    ok = [ei for ei in outs if ang(inc, hd[ei]) > 145]            # ~straight through
    if len(adj[j]) == 3 and not ok:                               # arriving on the stem of a T
        a, b = outs
        if ang(hd[a], hd[b]) > 145: ok = outs
    if len(adj[j]) == 3 and ok and len(ok) == 1:                  # on the bar of a T: may also turn into the stem
        stem = [ei for ei in outs if ei not in ok][0]
        other = ok[0]
        if ang(inc, hd[other]) > 145 and 50 < ang(inc, hd[stem]) < 130: ok = outs
    return ok
paths = {}
for start, rg in enumerate(node_ring):
    if rg is None: continue
    for e0 in adj.get(start, []):
        stack = [(e0, start, [oriented(e0, start)], 0)]
        while stack:
            ei, frm, segs, hops = stack.pop()
            e = edges[ei]; to = e['v'] if e['u'] == frm else e['u']
            if node_ring[to] is not None:
                if node_ring[to] == rg: continue
                a, b = GCP[rg], GCP[node_ring[to]]
                pts = [p for sg in segs for p in sg]
                key = tuple(sorted((a, b)))
                if a != key[0]: pts = pts[::-1]
                L = plen(pts)
                if key not in paths or L < paths[key]['len']:
                    paths[key] = dict(a=key[0], b=key[1], len=L, pts=pts, junctions=hops)
                continue
            if hops > 10: continue
            for nx in allowed_next(to, ei):
                stack.append((nx, to, segs + [oriented(nx, to)], hops+1))
cnt = {}
for e in edges: cnt[e['u']] = cnt.get(e['u'], 0)+1; cnt[e['v']] = cnt.get(e['v'], 0)+1
dangling = [(round(nodes[n][0],1), round(nodes[n][1],1)) for n, c in cnt.items() if c == 1 and node_ring[n] is None]
json.dump(dict(paths=list(paths.values()), dangling=dangling,
               edges=[dict(u=e['u'], v=e['v'], pts=e['pts']) for e in edges], nodes=nodes, node_ring=node_ring),
          open('paths.json', 'w'))
print('ring-to-ring paths', len(paths), '| dangling ends', len(dangling))
for p in sorted(paths.values(), key=lambda p: (p['a'], p['b'])):
    print(f"  {p['a']} — {p['b']}  ({p['len']:.1f} pt, {p['junctions']} junction(s))")
print('dangling:', dangling)

# ---- post-process: split at rings a line runs through; drop redundant paths ----
def near_ring_interior(pts, tol):
    hits = []
    for i, r in rings.items():
        nm = GCP[i]
        best = min(range(len(pts)), key=lambda k: math.hypot(pts[k][0]-r['cx'], pts[k][1]-r['cy']))
        d = math.hypot(pts[best][0]-r['cx'], pts[best][1]-r['cy'])
        if d <= r['r'] + tol and 2 < best < len(pts)-3: hits.append((best, nm))
    return sorted(hits)
final = {}
for p in paths.values():
    pts = p['pts']; cuts = [h for h in near_ring_interior(pts, 1.6) if h[1] not in (p['a'], p['b'])]
    names = [p['a']] + [nm for _, nm in cuts] + [p['b']]
    idx = [0] + [k for k, _ in cuts] + [len(pts)-1]
    for j in range(len(names)-1):
        a, b = names[j], names[j+1]; sub = pts[idx[j]:idx[j+1]+1]
        key = tuple(sorted((a, b)))
        if a != key[0]: sub = sub[::-1]
        if len(sub) >= 2 and (key not in final or plen(sub) < final[key]['len']):
            final[key] = dict(a=key[0], b=key[1], len=plen(sub), pts=sub, split=bool(cuts))
# A–C is redundant if some ring B lies near its line and A–B and B–C both exist
drop = set()
for key, p in final.items():
    for _, nm in near_ring_interior(p['pts'], 4.0):
        if nm in key: continue
        if tuple(sorted((p['a'], nm))) in final and tuple(sorted((nm, p['b']))) in final: drop.add(key)
for k in drop: del final[k]
json.dump(dict(paths=list(final.values()), dangling=dangling, nodes=nodes, node_ring=node_ring,
               edges=[dict(u=e['u'], v=e['v'], pts=e['pts']) for e in edges]), open('paths.json', 'w'))
print('\nFINAL', len(final), 'lines; dropped as redundant:', sorted(drop))
for p in sorted(final.values(), key=lambda p: (p['a'], p['b'])):
    print(f"  {p['a']} — {p['b']}  ({p['len']:.1f} pt){'  [split at ring]' if p['split'] else ''}")

# ---- targeted fixes, each checked against the rendered PDF ----------------
import heapq
ring_nodes = {}
for n, rg in enumerate(node_ring):
    if rg is not None: ring_nodes.setdefault(GCP[rg], []).append(n)
def dijkstra(a, b):
    """shortest drawn red path ring a -> ring b, not passing through any other ring."""
    src = set(ring_nodes.get(a, [])); dst = set(ring_nodes.get(b, []))
    dist = {n: 0.0 for n in src}; prev = {}; pq = [(0.0, n) for n in src]
    while pq:
        d, n = heapq.heappop(pq)
        if n in dst:
            seq = []; cur = n
            while cur in prev: cur, ei = prev[cur]; seq.append((ei, cur))
            pts = []
            for ei, frm in reversed(seq): pts += oriented(ei, frm)
            return pts
        if d > dist.get(n, 1e9): continue
        if node_ring[n] is not None and n not in src: continue
        for ei in adj.get(n, []):
            e = edges[ei]; m = e['v'] if e['u'] == n else e['u']
            nd = d + plen(e['pts'])
            if nd < dist.get(m, 1e9): dist[m] = nd; prev[m] = (n, ei); heapq.heappush(pq, (nd, m))
    return None
ring_xy = {GCP[i]: (rings[i]['cx'], rings[i]['cy']) for i in rings}
REQUIRED = [('Kaduna','Zaria'), ('Zaria','Kumbotso (Kano)'), ('Jalingo','Mambila'),
            ('Ayede (Ibadan)','Unnamed Proposed 40')]
STRAIGHT = [('Ikeja West','Ejigbo'), ('Akangba','Ijora 330kV')]   # rings nearly touch; line too short to trace
DROP = [('Ajaokuta','Obajana'), ('Apir/Makurdi','Lafia'), ('Ayede (Ibadan)','Olorunsogo')]
for a, b in REQUIRED:
    pts = dijkstra(a, b)
    key = tuple(sorted((a, b)))
    if pts:
        if a != key[0]: pts = pts[::-1]
        final[key] = dict(a=key[0], b=key[1], len=plen(pts), pts=pts, split=False, how='shortest drawn path')
    else: print('!! no drawn path for', a, b)
for a, b in STRAIGHT:
    key = tuple(sorted((a, b))); final[key] = dict(a=key[0], b=key[1], pts=[ring_xy[key[0]], ring_xy[key[1]]],
                                                   len=math.dist(ring_xy[a], ring_xy[b]), split=False, how='straight (tiny)')
for a, b in DROP: final.pop(tuple(sorted((a, b))), None)
# Awka sits on the Onitsha–New Haven line: split there if it's close
k = ('New Haven', 'Onitsha')
if k in final:
    pts = final[k]['pts']; ax, ay = ring_xy['Awka']
    j = min(range(len(pts)), key=lambda t: math.hypot(pts[t][0]-ax, pts[t][1]-ay))
    d = math.hypot(pts[j][0]-ax, pts[j][1]-ay); print('Awka distance from Onitsha–New Haven line: %.2f pt' % d)
    if d < 6:
        del final[k]
        for a, b, sub in (('New Haven', 'Awka', pts[:j+1]), ('Awka', 'Onitsha', pts[j:])):
            key = tuple(sorted((a, b))); sub = sub if a == key[0] else sub[::-1]
            final[key] = dict(a=key[0], b=key[1], pts=sub, len=plen(sub), split=True)
json.dump(dict(paths=list(final.values()), dangling=dangling, nodes=nodes, node_ring=node_ring,
               edges=[dict(u=e['u'], v=e['v'], pts=e['pts']) for e in edges]), open('paths.json', 'w'))
print('TOTAL traced lines:', len(final))
# Ayede → Lagos hub runs straight through the Olorunsogo ring: join the halves
k1, k2 = ('Ayede (Ibadan)', 'Olorunsogo'), ('Olorunsogo', 'Unnamed Proposed 40')
pa = dijkstra('Ayede (Ibadan)', 'Olorunsogo'); pb = final.get(k2) or {}
if pa and pb:
    pts = pa + pb['pts']
    final[('Ayede (Ibadan)', 'Unnamed Proposed 40')] = dict(a='Ayede (Ibadan)', b='Unnamed Proposed 40', pts=pts, len=plen(pts), split=False)
json.dump(dict(paths=list(final.values()), dangling=dangling), open('paths.json', 'w'))
print('TOTAL after join:', len(final))
