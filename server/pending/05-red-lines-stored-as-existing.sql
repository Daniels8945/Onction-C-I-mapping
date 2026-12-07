-- =====================================================================
-- 05 (OPTIONAL — not run automatically) — two lines the TCN map draws
-- RED (proposed) that this database stores as EXISTING, plus the blue
-- line the map uses instead. Reviewed 2026-11-24.
--
--   * Okpai–Delta/Ughelli: red double line on the map; no blue. Okpai IPP's
--     only existing outlet on the map is the 56KM blue line to Onitsha.
--   * Gwagwalada–Katampe: red, "40KM". On the map Gwagwalada is fed from
--     Shiroro by a blue (existing) line, which this database doesn't have.
--
-- ROUTING IMPACT (measured on a copy, 208 stored routes):
--   28 routes change. All 23 NNPC Okpai I routes get ~11 km longer (they
--   leave via Onitsha instead of Ughelli), e.g. Okpai → BEDC 173.8 → 184.9 km.
--   5 Geregu/Voltworx routes get ~51 km shorter via Shiroro–Gwagwalada,
--   e.g. Geregu → JED 610.4 → 559.0 km.
--
-- Apply only if you accept the map over the current model:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/pending/05-red-lines-stored-as-existing.sql
--   docker exec mapping-api node scripts/regenerate-routes.mjs
-- Undo: set the two edges back to 'existing' and delete Shiroro–Gwagwalada.
-- =====================================================================
BEGIN;

UPDATE grid_edge SET status = 'proposed'
 WHERE (from_node, to_node) IN (('Delta/Ughelli','Okpai'), ('Okpai','Delta/Ughelli'),
                                ('Gwagwalada','Katampe'), ('Katampe','Gwagwalada'));

INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT 'Shiroro', 'Gwagwalada',
       round((2 * 6371 * asin(sqrt(
         power(sin(radians(y.lat - x.lat) / 2), 2) +
         cos(radians(x.lat)) * cos(radians(y.lat)) *
         power(sin(radians(y.lon - x.lon) / 2), 2))))::numeric, 2),   -- straight-line; no legible label
       'existing'
FROM substation x, substation y
WHERE x.name = 'Shiroro' AND y.name = 'Gwagwalada'
  AND NOT EXISTS (SELECT 1 FROM grid_edge
                   WHERE (from_node, to_node) IN (('Shiroro','Gwagwalada'), ('Gwagwalada','Shiroro')));

COMMIT;
