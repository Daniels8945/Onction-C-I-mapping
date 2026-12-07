-- =====================================================================
-- 03 — No line may be shorter than the straight line between its ends.
-- Reviewed 2026-11-24.
--
-- Why: substation coordinates in the live database were refined after the
-- line lengths were set, but the lengths were never recomputed. On the
-- refined coordinates about 40 segments came out shorter than the straight-line
-- distance between their two substations, which no real line can be — e.g.
-- Ikeja West–Egbin stored 26.7 km vs 40.8 km straight-line, and most of the
-- Lagos 132kV spokes at 30–60% of straight-line. That understates routed km
-- (and so losses) for any route through them.
--
-- What: raise only those segments to their straight-line distance (a strict
-- lower bound, so this never overshoots). Segments already at or above
-- straight-line are untouched — map labels and surveyed figures stay as-is.
-- Uses each substation's CURRENT coordinates, so re-run it whenever
-- coordinates are refined again. Safe to run repeatedly.
--
-- Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/03-line-length-floor.sql
-- =====================================================================

BEGIN;

CREATE TEMP TABLE _floor ON COMMIT DROP AS
SELECT e.from_node, e.to_node, e.km AS old_km,
       round((2 * 6371 * asin(sqrt(
         power(sin(radians(b.lat - a.lat) / 2), 2) +
         cos(radians(a.lat)) * cos(radians(b.lat)) *
         power(sin(radians(b.lon - a.lon) / 2), 2)
       )))::numeric, 2) AS straight_km
FROM grid_edge e
JOIN substation a ON a.name = e.from_node
JOIN substation b ON b.name = e.to_node;

-- Show what's about to change.
SELECT from_node, to_node, old_km, straight_km AS new_km
FROM _floor WHERE old_km < straight_km
ORDER BY straight_km - old_km DESC;

UPDATE grid_edge e SET km = f.straight_km
FROM _floor f
WHERE e.from_node = f.from_node AND e.to_node = f.to_node
  AND e.km < f.straight_km;

COMMIT;

-- Afterwards, refresh the stored routes:
--   docker exec mapping-api node scripts/regenerate-routes.mjs
