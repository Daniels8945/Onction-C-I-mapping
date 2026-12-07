-- =====================================================================
-- 02 — Corrections from a symbol-by-symbol re-check against TCN's
--      "Nigerian Map Showing Five Existing and One On-going Transmission
--      Line Loops" (System Planning & Development Dept, TCN C/HQ, 2019).
-- Reviewed 2026-11-24.
--
-- Safe to run more than once, and safe on BOTH:
--   * a fresh database (docker runs this automatically after 01-*.sql), and
--   * the live database, which already has refined coordinates that 01-*.sql
--     doesn't carry. Nothing here touches lat/lon of an existing row.
--
-- Apply to the running stack:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/02-tcn-map-corrections.sql
--
-- Ring legend on the source map (outer / inner):
--   proposed = red / yellow     on-going      = magenta / green
--   existing = blue / orange    on-going NIPP = cyan / green
-- Line legend: proposed = red, on-going = black, existing = blue.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- A. Name the 8 placeholder points. Each point's location was confirmed
--    two ways: the map label next to its ring, and the LGA the app's own
--    boundary lookup puts it in. Unnamed Proposed 03 (Bagudu LGA, Kebbi)
--    has no label on the map and stays as it is.
--    ON UPDATE CASCADE isn't on the FKs, so any edges are re-pointed
--    explicitly (none of these have edges today; the guard is for safety).
-- ---------------------------------------------------------------------
CREATE TEMP TABLE _rename (old_name text PRIMARY KEY, new_name text NOT NULL) ON COMMIT DROP;
INSERT INTO _rename VALUES
  ('Unnamed Proposed 17', 'Jogana'),       -- Gezawa LGA, Kano; "Jogana" on Kano–Dutse corridor
  ('Unnamed Proposed 18', 'Gwiwa'),        -- Gwiwa LGA, Jigawa; beside Kazaure PV
  ('Unnamed Proposed 21', 'Ado Ekiti'),    -- Ado-Ekiti LGA
  ('Unnamed Proposed 22', 'Zungeru'),      -- Wushishi LGA, Niger; S/S for Zungeru 700MW hydro
  ('Unnamed Proposed 37', 'Alkaleri'),     -- Alkaleri LGA, Bauchi; tap on the Jos–Gombe line
  ('Unnamed Proposed 38', 'Awka'),         -- Awka South LGA, Anambra
  ('Unnamed Proposed 39', 'Yenagoa');      -- Yenagoa LGA, Bayelsa (spelt "Yenegoa" on the map)

INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status)
SELECT r.new_name, s.voltage_kv, s.lat, s.lon, s.is_injection, s.status
FROM _rename r JOIN substation s ON s.name = r.old_name
ON CONFLICT (name) DO NOTHING;

UPDATE grid_edge e SET from_node = r.new_name FROM _rename r WHERE e.from_node = r.old_name;
UPDATE grid_edge e SET to_node   = r.new_name FROM _rename r WHERE e.to_node   = r.old_name;
DELETE FROM substation s USING _rename r WHERE s.name = r.old_name;

-- ---------------------------------------------------------------------
-- B. Substation status — rings that don't match what the data says.
-- ---------------------------------------------------------------------
-- Blue outer ring = EXISTING (data had "proposed"):
UPDATE substation SET status = 'existing'
 WHERE name IN ('Birnin Kebbi', 'Damaturu', 'Yola', 'Mayo Belwa');

-- Magenta outer / green inner = ON-GOING (data had "proposed"):
UPDATE substation SET status = 'ongoing'
 WHERE name IN ('Obajana', 'Ayangba', 'New Maiduguri');

-- ---------------------------------------------------------------------
-- C. "New Bussa" is the Kainji substation, not a separate site. On the
--    map it's a single blue (existing) ring 0.47 km from the Kainji hydro
--    triangle — the 330kV yard at New Bussa town. Fold it into "Kainji"
--    and move the Kaiama spur onto Kainji.
-- ---------------------------------------------------------------------
DELETE FROM grid_edge
 WHERE (from_node, to_node) IN (('New Bussa','Kainji'), ('Kainji','New Bussa'));

INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT 'Kaiama', 'Kainji', 79.82, 'proposed'          -- great-circle estimate
WHERE EXISTS (SELECT 1 FROM substation WHERE name = 'Kaiama')
ON CONFLICT DO NOTHING;
DELETE FROM grid_edge
 WHERE (from_node, to_node) IN (('Kaiama','New Bussa'), ('New Bussa','Kaiama'));

DELETE FROM substation s
 WHERE s.name = 'New Bussa'
   AND NOT EXISTS (SELECT 1 FROM grid_edge e WHERE 'New Bussa' IN (e.from_node, e.to_node));

-- ---------------------------------------------------------------------
-- D. Lines drawn in BLUE (existing) that were missing or mis-statused.
--    km: the map label where it's physically possible (>= straight line),
--    otherwise the straight-line distance (flagged).
-- ---------------------------------------------------------------------
-- Birnin Kebbi–Kainji: blue line labelled 310KM (data: on-going, 291 km).
-- Only the on-going row: 06 later adds a *proposed* 2nd circuit on this
-- pair, which must stay proposed if this file is re-run.
UPDATE grid_edge SET status = 'existing', km = 310.0
 WHERE (from_node, to_node) IN (('Birnin Kebbi','Kainji'), ('Kainji','Birnin Kebbi'))
   AND status = 'ongoing';

INSERT INTO grid_edge (from_node, to_node, km, status) VALUES
  ('Gombe',    'Yola',          240.0,  'existing'),  -- map-labeled 240KM
  ('Gombe',    'Damaturu',      181.71, 'existing'),  -- map says 135KM, but straight line is 182 km: label can't be right
  ('Damaturu', 'New Maiduguri', 122.21, 'existing')   -- map says 260KM (2.1x straight line): straight-line used, flagged
ON CONFLICT DO NOTHING;

UPDATE grid_edge SET status = 'existing'
 WHERE (from_node, to_node) IN (('Yola','Mayo Belwa'), ('Mayo Belwa','Yola'),
                                ('Mayo Belwa','Jalingo'), ('Jalingo','Mayo Belwa'));
-- Mayo Belwa–Jalingo was 181 km against a 77 km straight line. The "181KM"
-- label sits on the Yola–Jalingo run as a whole; use straight-line here.
UPDATE grid_edge SET km = 77.30
 WHERE (from_node, to_node) IN (('Mayo Belwa','Jalingo'), ('Jalingo','Mayo Belwa')) AND km = 181;

-- ---------------------------------------------------------------------
-- E. North-east proposed corridors that were wired to the wrong towns.
-- ---------------------------------------------------------------------
-- Damaturu–Biu "135 km" doesn't exist on the map: Biu is reached from
-- Damaturu via Buni Yadi (64KM leg already present), and 135KM is the
-- Gombe–Damaturu label.
DELETE FROM grid_edge
 WHERE (from_node, to_node) IN (('Damaturu','Biu'), ('Biu','Damaturu'));
INSERT INTO grid_edge (from_node, to_node, km, status) VALUES
  ('Buni Yadi', 'Biu', 55.60, 'proposed')               -- unlabelled; straight-line
ON CONFLICT DO NOTHING;

-- "113KM" labels Biu–Little Gombi, not Song–Little Gombi.
INSERT INTO grid_edge (from_node, to_node, km, status) VALUES
  ('Biu', 'Little Gombi', 113.0, 'proposed')            -- map-labeled
ON CONFLICT DO NOTHING;
UPDATE grid_edge SET km = 45.43                         -- straight-line
 WHERE (from_node, to_node) IN (('Song','Little Gombi'), ('Little Gombi','Song')) AND km = 113;

-- ---------------------------------------------------------------------
-- F. Loop 1/5 corridor: the four blue circuits from Ikot Ekpene run north
--    to Ugwuaji, not to New Haven (New Haven is 5 km further west).
-- ---------------------------------------------------------------------
INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT 'Ikot Ekpene', 'Ugwuaji', 139.61, 'existing'   -- straight-line
WHERE EXISTS (SELECT 1 FROM grid_edge
               WHERE (from_node, to_node) IN (('Ikot Ekpene','New Haven'), ('New Haven','Ikot Ekpene')))
ON CONFLICT DO NOTHING;
DELETE FROM grid_edge
 WHERE (from_node, to_node) IN (('Ikot Ekpene','New Haven'), ('New Haven','Ikot Ekpene'));

-- (The map labels Alaoji–Ikot Ekpene "38KM", but that's shorter than the
-- straight line between the two substations, so the 43.3 km stays.)

COMMIT;

-- Precomputed route/route_hop rows go stale after any network change.
-- Live routing (/api/route, /api/connect) reads grid_edge directly and picks
-- this up within a minute. To refresh the stored table too:
--   docker exec mapping-api node scripts/regenerate-routes.mjs
