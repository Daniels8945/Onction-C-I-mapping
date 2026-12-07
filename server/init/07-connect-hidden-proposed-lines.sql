-- =====================================================================
-- 07 — Connecting proposed lines where the TCN map's red strokes are
-- hidden under loops/other lines, or stop short of a ring. Eyeballed off the
-- PDF where no stroke reaches the ring; traced from the PDF strokes
-- everywhere else. Generated 2026-11-24. Safe to re-run.
--
-- Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/07-connect-hidden-proposed-lines.sql
-- (data only: no rebuild needed — refresh the map)
-- =====================================================================
BEGIN;

-- Benin North: blue (existing) ring beside Benin on the map; the red line
-- from Omotosho ends there, and a red stub runs on to the Ihovbor plant.
-- Eyeballed in north Benin City, between Benin TS and Ihovbor — confirm in QGIS.
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status)
VALUES ('Benin North', 330, 6.385000, 5.615000, true, 'existing')
ON CONFLICT (name) DO NOTHING;

-- Ondo: Ajaokuta's red line passes under the Okeagbe ring and ends at Akure
-- (the Okeagbe ring takes the Obajana line). Replaces Ajaokuta–Okeagbe and
-- the Okeagbe–Akure link that was an artefact of that overlap.
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) IN
  (('Ajaokuta','Okeagbe'), ('Okeagbe','Ajaokuta'), ('Akure','Okeagbe'), ('Okeagbe','Akure'));

-- traced; lower red pair from Ajaokuta, under Okeagbe, to Akure
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Akure', 'Ajaokuta');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ajaokuta', 'Akure', 170.96, 'proposed', '[[6.65489,7.472],[6.60769,7.43639],[5.85004,7.51208],[5.78805,7.53518],[5.33247,7.2867],[5.1931,7.2526]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- traced red double line
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Benin North', 'Omotosho');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Omotosho', 'Benin North', 107.72, 'proposed', '[[4.70908,6.73566],[5.43186,6.45951],[5.53672,6.43493],[5.615,6.385]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- eyeballed: drawn stub east of Benin North, on to Ihovbor
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Ihovbor', 'Benin North');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Benin North', 'Ihovbor', 8.05, 'proposed', '[[5.615,6.385],[5.684229,6.407643]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- traced: red double line east from Shiroro, turning south to Gwagwalada (was hidden under loops 3/4/5)
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Gwagwalada', 'Shiroro');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Shiroro', 'Gwagwalada', 121.87, 'proposed', '[[6.83047,9.97253],[7.1239,9.58193],[7.13345,9.55577],[7.1352,9.50475],[7.07933,9.08168],[7.07275,8.97737]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- eyeballed: Ado Ekiti has no drawn line; tied to the nearest red ring (Okeagbe) — confirm
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Okeagbe', 'Ado Ekiti');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ado Ekiti', 'Okeagbe', 60.01, 'proposed', '[[5.222647,7.62125],[5.767,7.633]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- eyeballed: loop-in to the Birnin Kebbi–Kainji corridor
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Birnin Kebbi', 'Unnamed Proposed 03');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Unnamed Proposed 03', 'Birnin Kebbi', 100.74, 'proposed', '[[4.372702,11.563786],[4.1974,12.4534]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- eyeballed: loop-in to the Birnin Kebbi–Kainji corridor
DELETE FROM grid_edge WHERE status = 'proposed' AND (from_node, to_node) = ('Kainji', 'Unnamed Proposed 03');
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Unnamed Proposed 03', 'Kainji', 191.58, 'proposed', '[[4.372702,11.563786],[4.608747,9.85654]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- Awka: Onitsha–Awka drawn direct; Awka → main Onitsha–New Haven line → New Haven (removes the V-shaped dip)
UPDATE grid_edge SET geom = '[[7.077733,6.218947],[6.802503,6.116821]]'::jsonb WHERE from_node = 'Awka' AND to_node = 'Onitsha' AND status = 'proposed';
UPDATE grid_edge SET geom = '[[6.802503,6.116821],[7.077733,6.218947]]'::jsonb WHERE from_node = 'Onitsha' AND to_node = 'Awka' AND status = 'proposed';
UPDATE grid_edge SET geom = '[[7.077733,6.218947],[7.062,6.16073],[7.51408,6.29596],[7.52426,6.34224],[7.53796,6.45622]]'::jsonb WHERE from_node = 'Awka' AND to_node = 'New Haven' AND status = 'proposed';
UPDATE grid_edge SET geom = '[[7.53796,6.45622],[7.52426,6.34224],[7.51408,6.29596],[7.062,6.16073],[7.077733,6.218947]]'::jsonb WHERE from_node = 'New Haven' AND to_node = 'Awka' AND status = 'proposed';

COMMIT;
