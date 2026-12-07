import json
R = json.load(open('result.json')); lines = R['lines']; newpos = R['newpos']
q = lambda s: "'" + s.replace("'", "''") + "'"
J = lambda g: q(json.dumps(g, separators=(',', ':')))
NEWSUB = {  # name: (status, note)
 'Unnamed Ongoing 01': ('ongoing', 'magenta ring, unlabelled, between Daura and Gazuoa; position from the map'),
 'Unnamed Proposed 40': ('proposed', 'red ring, unlabelled hub west of Ikeja West (near Ota); position from the map'),
 'New Agbara': ('proposed', 'red ring; Agbara town'),
 'Ogijo': ('proposed', 'red ring; Ogijo town'),
 'Oke-Aro': ('proposed', 'red ring; Oke-Aro, Ifo'),
 'Ejigbo': ('proposed', 'red ring; Ejigbo, Lagos'),
 'Ijora 330kV': ('proposed', 'red ring beside Akangba; Ijora'),
 'Olorunsogo': ('existing', 'blue ring; Olorunsogo power station site'),
}
out = []
w = out.append
w("""-- =====================================================================
-- 06 — Proposed (red) 330kV lines traced from the PDF's own vectors.
-- Generated 2026-11-24.
--
-- The TCN map PDF is an AutoCAD export: every red line is stored in it as
-- exact vector strokes (RGB 1,0,0 and 1,0,0.25 at 0.15 pt). Those strokes
-- were extracted, double/triple strokes merged to one centre-line, split at
-- every substation ring they run into, and warped onto real coordinates by
-- local rubber-sheeting between known substations. Each line now carries its
-- drawn shape in grid_edge.geom (array of [lon, lat]); both ends are pinned
-- exactly to the stored substation coordinates, so lines always meet.
--
-- Lengths: stored lengths (often TCN's printed labels) are kept; new lines
-- use the traced length.
--
-- Safe to re-run. Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \\
--     < server/init/06-traced-proposed-lines.sql
-- then rebuild api + web (the API now returns geom; the map draws it).
-- =====================================================================
BEGIN;

-- 1. Schema: drawn geometry, and allow a proposed 2nd circuit beside an
--    existing line on the same pair (routing only ever reads 'existing').
ALTER TABLE grid_edge ADD COLUMN IF NOT EXISTS geom jsonb;
DO $$ BEGIN
  IF (SELECT pg_get_constraintdef(oid) FROM pg_constraint
       WHERE conrelid = 'grid_edge'::regclass AND contype = 'p') NOT LIKE '%status%' THEN
    ALTER TABLE grid_edge DROP CONSTRAINT grid_edge_pkey;
    ALTER TABLE grid_edge ADD PRIMARY KEY (from_node, to_node, status);
  END IF;
END $$;

-- 2. Rings the red lines run to that weren't in the data (Lagos inset etc.)
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status) VALUES""")
rows = []
for n, (st, note) in NEWSUB.items():
    lat, lon = newpos[n]
    rows.append(f"  ({q(n)}, 330, {lat:.6f}, {lon:.6f}, true, {q(st)})  -- {note}")
w(",\n".join(rows).replace(")  --", "),  --", len(rows)-1) if False else ",\n".join(r.split('  --')[0] for r in rows))
w("ON CONFLICT (name) DO NOTHING;")
w("-- " + "\n-- ".join(f"{n}: {note}" for n, (st, note) in NEWSUB.items()))
w(f"""
-- New Ibadan's position was a low-confidence guess; use the map-derived one.
UPDATE substation SET lat = {newpos['New Ibadan'][0]:.6f}, lon = {newpos['New Ibadan'][1]:.6f}
 WHERE name = 'New Ibadan' AND lat = 7.52 AND lon = 4.03;
-- The red line from Ikom ends at a BLUE (existing) ring at Calabar Trx.
UPDATE substation SET status = 'existing' WHERE name = 'Calabar Trx' AND status = 'proposed';

-- 3. Stored proposed lines the drawn network contradicts.
--    Argungu, Buni Yadi and Song have no ring on the map (labels on a line).
DELETE FROM grid_edge WHERE status <> 'existing' AND (from_node, to_node) IN (
  ('Ajaokuta','Ugwuaji'), ('Ugwuaji','Ajaokuta'),      -- drawn: Ajaokuta → New Haven
  ('Ajaokuta','Akure'), ('Akure','Ajaokuta'),          -- drawn: Ajaokuta → Okeagbe → Akure
  ('Awka','Ugwuaji'), ('Ugwuaji','Awka'),              -- drawn: Awka → New Haven
  ('Sakete','Ikeja West'), ('Ikeja West','Sakete'),    -- drawn: Sakete → New Agbara → hub → Ikeja West
  ('Daura','Gazuoa'), ('Gazuoa','Daura'),              -- drawn: Daura → unlabelled on-going S/S
  ('Sokoto','Argungu'), ('Argungu','Birnin Kebbi'), ('Argungu','Sokoto'), ('Birnin Kebbi','Argungu'),
  ('Damaturu','Buni Yadi'), ('Buni Yadi','Biu'), ('Buni Yadi','Damaturu'), ('Biu','Buni Yadi'),
  ('Yola','Song'), ('Song','Little Gombi'), ('Song','Yola'), ('Little Gombi','Song'));
DELETE FROM substation s WHERE s.name IN ('Argungu', 'Buni Yadi', 'Song')
  AND NOT EXISTS (SELECT 1 FROM grid_edge e WHERE s.name IN (e.from_node, e.to_node));

-- The unlabelled ring → Gazuoa leg is drawn ORANGE (not in the legend);
-- kept so Gazuoa stays connected, straight geometry.
INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT 'Unnamed Ongoing 01', 'Gazuoa', 72, 'proposed'
ON CONFLICT DO NOTHING;

-- 4. The traced red lines.""")
for L in sorted(lines, key=lambda L: (L['action'], L['a'], L['b'])):
    a, b, g = L['a'], L['b'], L['geom']; gr = g[::-1]
    if L['action'] == 'geom':
        w(f"UPDATE grid_edge SET geom = {J(g)}::jsonb WHERE from_node = {q(a)} AND to_node = {q(b)} AND status <> 'existing';")
        w(f"UPDATE grid_edge SET geom = {J(gr)}::jsonb WHERE from_node = {q(b)} AND to_node = {q(a)} AND status <> 'existing';")
    elif L['action'] == 'add':
        w(f"INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ({q(a)}, {q(b)}, {L['km']}, 'proposed', {J(g)}::jsonb)\n  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;")
    elif L['action'] == 'parallel':
        ex = L['stored'][0]; fa, fb, kmx = ex[0], ex[1], ex[2]
        gg = g if (fa, fb) == (a, b) else gr
        w(f"-- 2nd circuit drawn red beside the existing {fa}–{fb} line")
        w(f"INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ({q(fa)}, {q(fb)}, {kmx}, 'proposed', {J(gg)}::jsonb)\n  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;")
w("""
COMMIT;

-- Refresh stored routes (existing network unchanged, so routes won't move):
--   docker exec mapping-api node scripts/regenerate-routes.mjs""")
open('/home/claude/src/Onction-C-I-mapping-main/server/init/06-traced-proposed-lines.sql', 'w').write("\n".join(out) + "\n")
print('written', sum(len(x) for x in out), 'chars')
