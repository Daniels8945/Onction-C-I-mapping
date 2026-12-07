-- =====================================================================
-- 08 — The red (proposed) 330kV line under loop 6, as one continuous chain:
--      Kainji → Birnin Kebbi → Sokoto → Katsina → New Kano TS → Kano
--      → Zaria → Kaduna (Mando).
-- 2026-11-24.
--
-- Checked against the PDF's red strokes, leg by leg: every leg above is
-- drawn red (proposed) for 82–100% of its length. Kaduna → Shiroro →
-- Jebba → Kainji has no red stroke (existing blue lines only), so the loop
-- closes on existing lines.
--
-- Four legs were stored as 'ongoing', which hid them from the "Proposed
-- 330kV Transmission Lines" layer and broke the chain after Birnin Kebbi.
-- They become 'proposed', keeping their traced shape and length.
-- Routing is unaffected (it only uses 'existing' lines).
--
-- Safe to re-run. Apply (data only, then refresh the map):
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/08-loop6-proposed-chain.sql
-- =====================================================================
BEGIN;

CREATE TEMP TABLE _chain (a text, b text) ON COMMIT DROP;
INSERT INTO _chain VALUES
  ('Birnin Kebbi', 'Sokoto'),
  ('Sokoto', 'Katsina'),
  ('Katsina', 'New Kano TS'),
  ('New Kano TS', 'Kumbotso (Kano)');

-- ongoing -> proposed (unless a proposed row for that pair already exists)
UPDATE grid_edge e SET status = 'proposed'
FROM _chain c
WHERE e.status = 'ongoing'
  AND (e.from_node, e.to_node) IN ((c.a, c.b), (c.b, c.a))
  AND NOT EXISTS (SELECT 1 FROM grid_edge p
                   WHERE p.status = 'proposed'
                     AND (p.from_node, p.to_node) IN ((c.a, c.b), (c.b, c.a)));
-- if a proposed row already existed, drop the leftover ongoing duplicate
DELETE FROM grid_edge e USING _chain c
WHERE e.status = 'ongoing' AND (e.from_node, e.to_node) IN ((c.a, c.b), (c.b, c.a));

-- sanity: the whole chain must now exist as proposed lines
DO $$
DECLARE missing text;
BEGIN
  SELECT string_agg(a || ' – ' || b, ', ') INTO missing
  FROM (VALUES ('Kainji','Birnin Kebbi'), ('Birnin Kebbi','Sokoto'), ('Sokoto','Katsina'),
               ('Katsina','New Kano TS'), ('New Kano TS','Kumbotso (Kano)'),
               ('Kumbotso (Kano)','Zaria'), ('Zaria','Kaduna')) v(a, b)
  WHERE NOT EXISTS (SELECT 1 FROM grid_edge e WHERE e.status = 'proposed'
                      AND (e.from_node, e.to_node) IN ((v.a, v.b), (v.b, v.a)));
  IF missing IS NOT NULL THEN RAISE EXCEPTION 'proposed chain incomplete: %', missing; END IF;
END $$;

COMMIT;
