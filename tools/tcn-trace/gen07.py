import json, numpy as np, math, re
exec(open('georef.py').read().split('# leave-one-out')[0])
newpos = json.load(open('new_pos.json')); inv = {n: i for i, n in GCP.items()}
inv['Benin North'] = 57
coord = dict(live); coord.update({n: tuple(v) for n, v in newpos.items()})
names = [n for n in inv if n in coord]
F = make(np.array([[syms[inv[n]]['cx'], syms[inv[n]]['cy']] for n in names]), np.array([[coord[n][1], coord[n][0]] for n in names]))
bn_lon, bn_lat = F([syms[57]['cx'], syms[57]['cy']])[0]
print(f'Benin North map-derived: {bn_lat:.4f}, {bn_lon:.4f}  ({km((bn_lon,bn_lat),(coord["Benin"][1],coord["Benin"][0])):.1f} km from Benin, {km((bn_lon,bn_lat),(coord["Ihovbor"][1],coord["Ihovbor"][0])):.1f} km from Ihovbor)')
coord['Benin North'] = (6.385, 5.615)   # eyeballed in north Benin City; the map warp put it 38 km off
names.append('Benin North')
F = make(np.array([[syms[inv[n]]['cx'], syms[inv[n]]['cy']] for n in names]), np.array([[coord[n][1], coord[n][0]] for n in names]))
GP = json.load(open('gap_paths.json'))
def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; ab = (b[0]-a[0], b[1]-a[1]); Lh = math.hypot(*ab) or 1e-9
    d = [abs(ab[0]*(p[1]-a[1]) - ab[1]*(p[0]-a[0]))/Lh for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    return rdp(pts[:i+1], eps)[:-1] + rdp(pts[i:], eps) if d[i-1] > eps else [pts[0], pts[-1]]
def to_geom(a, b, pdf_pts):
    pts = [(syms[inv[a]]['cx'], syms[inv[a]]['cy'])] + [tuple(p) for p in pdf_pts] + [(syms[inv[b]]['cx'], syms[inv[b]]['cy'])]
    pts = rdp(pts, 0.35); ll = F(np.array(pts)).tolist()
    ll[0] = [coord[a][1], coord[a][0]]; ll[-1] = [coord[b][1], coord[b][0]]
    return [[round(x, 5), round(y, 5)] for x, y in ll]
glen = lambda g: round(sum(km(g[i], g[i+1]) for i in range(len(g)-1)), 2)
q = lambda s: "'" + s.replace("'", "''") + "'"
J = lambda g: q(json.dumps(g, separators=(',', ':')))
G = {}
G[('Omotosho','Benin North')] = to_geom('Omotosho', 'Benin North', GP['Omotosho|Benin North'])
G[('Shiroro','Gwagwalada')] = to_geom('Shiroro', 'Gwagwalada', GP['Shiroro|Gwagwalada'])
# Ajaokuta's lower line passes under the Okeagbe ring and ends at Akure
aj = GP['Ajaokuta|Okeagbe'] + GP['Okeagbe|Akure']
G[('Ajaokuta','Akure')] = to_geom('Ajaokuta', 'Akure', aj)
# Benin North → east stub (ends at the Ihovbor plant) → Ihovbor S/S
G[('Benin North','Ihovbor')] = [[coord['Benin North'][1], coord['Benin North'][0]], [coord['Ihovbor'][1], coord['Ihovbor'][0]]]
# Awka: Onitsha–Awka direct; Awka joins the Onitsha–New Haven line at its nearest point
# (geometry read live from grid_edge in SQL would be complex; built here from the 06 trace)
R = {tuple(sorted((L['a'], L['b']))): L for L in json.load(open('result.json'))['lines']}
on_nh_pts = None
for k in (('Awka','Onitsha'), ('Awka','New Haven')):
    pass
aw = (coord['Awka'][1], coord['Awka'][0])
ao = R[('Awka','Onitsha')]['geom'] if R[('Awka','Onitsha')]['a'] == 'Awka' else R[('Awka','Onitsha')]['geom'][::-1]
an = R[('Awka','New Haven')]['geom'] if R[('Awka','New Haven')]['a'] == 'Awka' else R[('Awka','New Haven')]['geom'][::-1]
main = ao[::-1][:-1] + an[1:]                       # Onitsha → (junction) → New Haven, Awka pin dropped
j = min(range(len(main)), key=lambda t: km(main[t], aw))
G[('Awka','Onitsha')] = [list(aw), [coord['Onitsha'][1], coord['Onitsha'][0]]]
G[('Awka','New Haven')] = [list(aw)] + [main[t] for t in range(j, len(main))]
print('Awka joins main line', round(km(main[j], aw), 1), 'km from the ring')
for k, g in G.items(): print(f'  {k[0]} — {k[1]}: {len(g)} pts, {glen(g)} km')
out = ["""-- =====================================================================
-- 07 — Connecting proposed lines where the TCN map's red strokes are
-- hidden under loops/other lines, or stop short of a ring. Eyeballed off the
-- PDF where no stroke reaches the ring; traced from the PDF strokes
-- everywhere else. Generated 2026-11-24. Safe to re-run.
--
-- Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \\
--     < server/init/07-connect-hidden-proposed-lines.sql
-- (data only: no rebuild needed — refresh the map)
-- =====================================================================
BEGIN;
""", f"""-- Benin North: blue (existing) ring beside Benin on the map; the red line
-- from Omotosho ends there, and a red stub runs on to the Ihovbor plant.
-- Eyeballed in north Benin City, between Benin TS and Ihovbor — confirm in QGIS.
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status)
VALUES ('Benin North', 330, {coord['Benin North'][0]:.6f}, {coord['Benin North'][1]:.6f}, true, 'existing')
ON CONFLICT (name) DO NOTHING;

-- Ondo: Ajaokuta's red line passes under the Okeagbe ring and ends at Akure
-- (the Okeagbe ring takes the Obajana line). Replaces Ajaokuta–Okeagbe and
-- the Okeagbe–Akure link that was an artefact of that overlap.
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) IN
  (('Ajaokuta','Okeagbe'), ('Okeagbe','Ajaokuta'), ('Akure','Okeagbe'), ('Okeagbe','Akure'));
"""]
def upsert(a, b, g, km_, note):
    gr = g[::-1]
    out.append(f"-- {note}")
    out.append(f"DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ({q(b)}, {q(a)});")
    out.append(f"INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ({q(a)}, {q(b)}, {km_}, 'proposed', {J(g)}::jsonb)\n  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;")
upsert('Ajaokuta', 'Akure', G[('Ajaokuta','Akure')], glen(G[('Ajaokuta','Akure')]), 'traced; lower red pair from Ajaokuta, under Okeagbe, to Akure')
upsert('Omotosho', 'Benin North', G[('Omotosho','Benin North')], glen(G[('Omotosho','Benin North')]), 'traced red double line')
upsert('Benin North', 'Ihovbor', G[('Benin North','Ihovbor')], glen(G[('Benin North','Ihovbor')]), 'eyeballed: drawn stub east of Benin North, on to Ihovbor')
# Shiroro–Gwagwalada: drawn red; may sit beside an existing row (05 optional) — key includes status
upsert('Shiroro', 'Gwagwalada', G[('Shiroro','Gwagwalada')], glen(G[('Shiroro','Gwagwalada')]), 'traced: red double line east from Shiroro, turning south to Gwagwalada (was hidden under loops 3/4/5)')
# Ado Ekiti: ring with no stroke — nearest red ring on the map is Okeagbe
ad, ok = coord['Ado Ekiti'], coord['Okeagbe']
upsert('Ado Ekiti', 'Okeagbe', [[ad[1], ad[0]], [ok[1], ok[0]]], round(km((ad[1],ad[0]),(ok[1],ok[0])), 2), 'eyeballed: Ado Ekiti has no drawn line; tied to the nearest red ring (Okeagbe) — confirm')
# Unnamed Proposed 03: user-placed point beside Birnin Kebbi–Kainji; loop it in
u = coord['Unnamed Proposed 03']
for t in ('Birnin Kebbi', 'Kainji'):
    c = coord[t]; upsert('Unnamed Proposed 03', t, [[u[1], u[0]], [c[1], c[0]]], round(km((u[1],u[0]),(c[1],c[0])), 2), f'eyeballed: loop-in to the Birnin Kebbi–Kainji corridor')
# Awka geometry: direct to Onitsha; joins the main line toward New Haven
out.append("-- Awka: Onitsha–Awka drawn direct; Awka → main Onitsha–New Haven line → New Haven (removes the V-shaped dip)")
for (a, b) in (('Awka','Onitsha'), ('Awka','New Haven')):
    g = G[(a, b)]
    out.append(f"UPDATE grid_edge SET geom = {J(g)}::jsonb WHERE from_node = {q(a)} AND to_node = {q(b)} AND status = 'proposed';")
    out.append(f"UPDATE grid_edge SET geom = {J(g[::-1])}::jsonb WHERE from_node = {q(b)} AND to_node = {q(a)} AND status = 'proposed';")
out.append("\nCOMMIT;\n")
open('/home/claude/src/Onction-C-I-mapping-main/server/init/07-connect-hidden-proposed-lines.sql', 'w').write("\n".join(out))
json.dump({f'{a}|{b}': g for (a, b), g in G.items()}, open('g07.json', 'w'))
print('07 written')
