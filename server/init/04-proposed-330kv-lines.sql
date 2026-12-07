-- =====================================================================
-- 04 — Proposed 330kV (red) lines, re-traced end to end off TCN's
--      "Five Existing and One On-going Transmission Line Loops" map.
-- Traced 2026-11-24 from a red-ink-only render of the source at 600 dpi,
-- region by region, so every red line was followed from ring to ring.
--
-- Safe to re-run. Does not change lat/lon of any substation that already
-- exists. Lengths: the printed map label when it's physically possible
-- (>= straight line between the two rings), otherwise the straight-line
-- distance — computed here from each substation's CURRENT coordinates.
--
-- Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/04-proposed-330kv-lines.sql
-- =====================================================================

BEGIN;

CREATE OR REPLACE FUNCTION pg_temp.gc_km(a text, b text) RETURNS numeric AS $$
  SELECT round((2 * 6371 * asin(sqrt(
           power(sin(radians(y.lat - x.lat) / 2), 2) +
           cos(radians(x.lat)) * cos(radians(y.lat)) *
           power(sin(radians(y.lon - x.lon) / 2), 2))))::numeric, 2)
  FROM substation x, substation y WHERE x.name = a AND y.name = b
$$ LANGUAGE sql STABLE;

-- ---------------------------------------------------------------------
-- 1. Substations the red lines run to that weren't in the data.
--    Coordinates are ESTIMATES (town level, or by bearing for New Kano TS)
--    — refine in QGIS like the earlier GCP pass. Status = ring colour.
-- ---------------------------------------------------------------------
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status) VALUES
  ('New Kano TS', 330, 12.011110, 8.407478, true, 'ongoing'),  -- 11.81 km from Kumbotso toward Katsina, per map label
  ('Akure',       330,  7.252600, 5.193100, true, 'ongoing'),  -- magenta/green ring
  ('Okeagbe',     330,  7.633000, 5.767000, true, 'ongoing'),  -- green-centred ring; Akoko NW LGA HQ
  ('Ihiala',      330,  5.851000, 6.860000, true, 'ongoing'),  -- cyan/green ring (on-going, by NIPP)
  ('New Ibadan',  330,  7.520000, 4.030000, true, 'proposed'), -- red ring; LOW confidence, place in QGIS
  ('Omoku',       330,  5.300000, 6.650000, true, 'ongoing')   -- cyan/green ring (by NIPP); at the Omoku II plant
ON CONFLICT (name) DO NOTHING;

-- "Adiabo Trx" was placed at the Calabar power station's exact coordinates,
-- and the red line from Ikom ends at "Calabar Trx" on the map. Rename.
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status)
SELECT 'Calabar Trx', voltage_kv, lat, lon, is_injection, status
FROM substation WHERE name = 'Adiabo Trx'
ON CONFLICT (name) DO NOTHING;
UPDATE grid_edge SET from_node = 'Calabar Trx' WHERE from_node = 'Adiabo Trx';
UPDATE grid_edge SET to_node   = 'Calabar Trx' WHERE to_node   = 'Adiabo Trx';

-- ---------------------------------------------------------------------
-- 2. Proposed segments that aren't on the map (wrong endpoints, or drawn
--    to towns that are only place labels with no substation ring).
-- ---------------------------------------------------------------------
CREATE TEMP TABLE _drop (a text, b text) ON COMMIT DROP;
INSERT INTO _drop VALUES
  ('Calabar Trx', 'Ogoja'),        -- red runs Ogoja → Ikom → Calabar, not Ogoja → Calabar
  ('Wukari', 'Ogoja'),             -- the "230KM" line is Makurdi → Wukari
  ('Ayangba', 'Geregu'),           -- red leaves Ajaokuta S/S, not Geregu
  ('Obajana', 'Ajaokuta'),         -- Obajana's red ties in at Lokoja
  ('Katsina', 'Daura'),            -- no red line between them
  ('Zaria', 'Kaduna Town 132kV'),  -- Zaria taps the Kano–Kaduna 330kV corridor
  ('Kubwa', 'Katampe'),            -- Kubwa: label only, no ring
  ('Katampe', 'Kukwaba'),          -- Kukwaba: label only, no ring
  ('Kukwaba', 'Lugbe'),
  ('New Haven', 'Nkalagu'),        -- Nkalagu: label only, no ring
  ('Nkalagu', 'Abakaliki'),
  ('Millennium City', 'Rigasa'),   -- Rigasa: label beside the Kaduna (Mando) ring
  ('Rigasa', 'Kaduna'),
  ('Kumbotso (Kano)', 'Katsina');  -- loop-6 line runs Katsina → New Kano TS → Kumbotso
DELETE FROM grid_edge e USING _drop d
 WHERE (e.from_node, e.to_node) IN ((d.a, d.b), (d.b, d.a));

DELETE FROM substation s
 WHERE s.name IN ('Kubwa', 'Kukwaba', 'Nkalagu', 'Rigasa', 'Adiabo Trx')
   AND NOT EXISTS (SELECT 1 FROM grid_edge e WHERE s.name IN (e.from_node, e.to_node));

-- ---------------------------------------------------------------------
-- 3. The red lines, as drawn. label_km = printed map label (NULL if none).
-- ---------------------------------------------------------------------
CREATE TEMP TABLE _red (a text, b text, label_km numeric, status text, note text) ON COMMIT DROP;
INSERT INTO _red VALUES
  -- Kano / Jigawa
  ('Daura',           'Gwiwa',           46,    'proposed', NULL),
  ('Gwiwa',           'Jogana',          120,   'proposed', NULL),
  ('Jogana',          'Dutse',           126,   'proposed', 'second label on the pair reads 108.5KM'),
  ('Jogana',          'Kumbotso (Kano)', NULL,  'proposed', NULL),
  ('Zaria',           'Kumbotso (Kano)', NULL,  'proposed', 'Zaria taps the 230KM Kano–Kaduna corridor'),
  ('Katsina',         'New Kano TS',     196,   'ongoing',  'loop-6 corridor'),
  ('New Kano TS',     'Kumbotso (Kano)', 11.81, 'ongoing',  'loop-6 corridor'),
  -- Kaduna / Niger / FCT
  ('Millennium City', 'Kaduna',          NULL,  'proposed', NULL),
  ('Zungeru',         'Shiroro',         NULL,  'proposed', 'loop-in to the Jebba–Shiroro corridor'),
  ('Zungeru',         'Jebba',           NULL,  'proposed', 'loop-in to the Jebba–Shiroro corridor'),
  ('Gwagwalada',      'Lugbe',           42,    'existing', 'drawn blue; Lugbe S/S itself is proposed'),
  -- Kogi / Benue / Nasarawa / Taraba
  ('Obajana',         'Lokoja',          NULL,  'proposed', NULL),
  ('Obajana',         'Okeagbe',         NULL,  'proposed', NULL),
  ('Ajaokuta',        'Ayangba',         NULL,  'proposed', NULL),
  ('Ayangba',         'Apir/Makurdi',    NULL,  'proposed', NULL),
  ('Alkaleri',        'Bauchi',          NULL,  'proposed', 'red tap onto the Bauchi–Gombe line'),
  ('Alkaleri',        'Gombe',           NULL,  'proposed', 'red tap onto the Bauchi–Gombe line'),
  ('Apir/Makurdi',    'Wukari',          230,   'proposed', NULL),
  ('Lafia',           'Wukari',          NULL,  'proposed', NULL),
  ('Wukari',          'Mambila',         258,   'proposed', NULL),
  ('Jalingo',         'Mambila',         NULL,  'proposed', NULL),
  ('Jalingo',         'Yola',            78,    'proposed', NULL),
  ('Ogoja',           'Mambila',         NULL,  'proposed', NULL),
  -- South-east
  ('Ajaokuta',        'Ugwuaji',         160.3, 'proposed', NULL),
  ('Ugwuaji',         'Abakaliki',       85,    'proposed', NULL),
  ('Onitsha',         'Awka',            33,    'proposed', NULL),
  ('Awka',            'Ugwuaji',         NULL,  'proposed', NULL),
  ('Onitsha',         'Ihiala',          38,    'proposed', NULL),
  ('Ikom',            'Calabar Trx',     NULL,  'proposed', NULL),
  ('Yenagoa',         'Omoku',           46,    'proposed', NULL),
  -- South-west
  ('Ajaokuta',        'Akure',           NULL,  'proposed', NULL),
  ('Akure',           'Omotosho',        NULL,  'proposed', NULL),
  ('New Ibadan',      'Osogbo',          NULL,  'proposed', 'tap on the Osogbo–Ayede corridor'),
  ('New Ibadan',      'Ayede (Ibadan)',  NULL,  'proposed', 'tap on the Osogbo–Ayede corridor');

-- Replace whatever is stored for each pair (either direction) with the traced line.
DELETE FROM grid_edge e USING _red r
 WHERE (e.from_node, e.to_node) IN ((r.a, r.b), (r.b, r.a));

INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT r.a, r.b, GREATEST(COALESCE(r.label_km, 0), pg_temp.gc_km(r.a, r.b)), r.status
FROM _red r;

-- Wukari–Mambila was stored at its straight-line distance; map labels it 258KM.
-- (handled above). Daura–Gazuoa: the map routes it through an unlabelled
-- on-going S/S (72KM + 72KM) — keep the single edge, at the full 144 km.
UPDATE grid_edge SET km = 144
 WHERE (from_node, to_node) IN (('Daura','Gazuoa'), ('Gazuoa','Daura')) AND km < 144;

COMMIT;

-- Refresh stored routes afterwards:
--   docker exec mapping-api node scripts/regenerate-routes.mjs
