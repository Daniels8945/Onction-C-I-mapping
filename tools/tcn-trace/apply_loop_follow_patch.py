"""Loops with `followLines: true` are drawn along the real lines between their
stops (traced shape where available) instead of a smoothed curve through the
stops; the loop panel shows built vs not-yet-built km. Run from project root.
Idempotent."""
import sys
p = 'src/data/index.js'; s = open(p).read()
a = '''  { id: "loop6", name: "Kainji–Jebba–Shiroro–Kaduna–Kano–Katsina–Sokoto–Birnin Kebbi", color: "#4a0094", status: "ongoing",
    nodes: ["Kainji", "Jebba", "Shiroro", "Kaduna", "Kumbotso (Kano)", "Katsina", "Sokoto", "Birnin Kebbi", "Kainji"] },'''
b = '''  // Loop 6 re-checked against the purple path traced out of TCN's PDF
  // (2026-11-24): the drawn loop visits these stops in this order, and its
  // Kano→Katsina leg runs through New Kano TS. TCN drew the loop as a band
  // beside its lines (offset to stay clear of loops 4/5), so it's drawn here
  // along the actual lines between the stops instead (followLines) — it then
  // sits exactly on the network rather than floating up to 60 km beside it.
  { id: "loop6", name: "Kainji–Jebba–Shiroro–Kaduna–Kano–Katsina–Sokoto–Birnin Kebbi", color: "#4a0094", status: "ongoing",
    followLines: true,
    nodes: ["Kainji", "Jebba", "Shiroro", "Kaduna", "Kumbotso (Kano)", "New Kano TS", "Katsina", "Sokoto", "Birnin Kebbi", "Kainji"] },'''
if 'followLines: true' not in s:
    if s.count(a) != 1: print('PATCH FAILED: loop6 entry not found'); sys.exit(1)
    open(p, 'w').write(s.replace(a, b)); print('loop6 data patched')
else: print('loop6 data already patched')

p = 'src/hooks/useNigeriaMap.js'; s = open(p).read()
if 'followLines' in s: print('map hook already patched'); sys.exit(0)
rep = [
("  function _buildLoopCurves(nodeLookup) {\n    const OFFSET_STEP = 0.045; // degrees between adjacent parallel copies\n",
 """  function _buildLoopCurves(nodeLookup, edges = []) {
    const OFFSET_STEP = 0.045; // degrees between adjacent parallel copies
    // Lines by unordered pair, for loops drawn along their real lines (followLines).
    const edgesByKey = new Map();
    edges.forEach(e => {
      const k = [e.from_node, e.to_node].sort().join("|");
      edgesByKey.set(k, [...(edgesByKey.get(k) || []), e]);
    });
"""),
("""    const features = [];
    TCN_LOOPS.forEach((loop, loopIdx) => {
      const coords = [];""",
"""    const features = [];
    TCN_LOOPS.forEach((loop, loopIdx) => {
      if (loop.followLines) {
        // Walk the loop's real lines stop to stop: a line with a traced shape
        // uses it (any status row of that pair), else straight. Each hop's ends
        // are pinned to the stops; shared corridors get the usual offset.
        const coords = []; let builtKm = 0, pendingKm = 0;
        perLoopHops[loopIdx].forEach(({ a, b, key }) => {
          const na = nodeLookup.get(a), nb = nodeLookup.get(b);
          if (!na || !nb) return;
          const rows = edgesByKey.get(key) || [];
          const withShape = rows.find(r => Array.isArray(r.geom) && r.geom.length >= 2);
          let pts = withShape ? (withShape.from_node === a ? withShape.geom : [...withShape.geom].reverse()) : [];
          pts = [[na.lon, na.lat], ...pts.slice(1, -1), [nb.lon, nb.lat]];
          const sharers = sharersByKey.get(key);
          if (sharers.length > 1) {
            const dx = nb.lon - na.lon, dy = nb.lat - na.lat, len = Math.hypot(dx, dy) || 1;
            const off = (sharers.indexOf(loopIdx) - (sharers.length - 1) / 2) * OFFSET_STEP;
            pts = pts.map(([x, y]) => [x + (-dy / len) * off, y + (dx / len) * off]);
          }
          coords.push(...(coords.length ? pts.slice(1) : pts));
          const built = rows.find(r => r.status === "existing");
          const lineKm = (built || rows[0])?.km || 0;
          if (built) builtKm += lineKm; else pendingKm += lineKm;
        });
        if (coords.length >= 2) features.push({
          type: "Feature",
          properties: { loopId: loop.id, loopName: loop.name, color: loop.color, status: loop.status,
                        builtKm: Math.round(builtKm), pendingKm: Math.round(pendingKm) },
          geometry: { type: "LineString", coordinates: coords },
        });
        return;
      }
      const coords = [];"""),
("    const loopFeatures = _buildLoopCurves(gridNodesRef.current);",
 "    const loopFeatures = _buildLoopCurves(gridNodesRef.current, edges);"),
("""            ["Stations", String(loop.nodes.length - 1)],
            ["Route", loop.nodes.join(" → ")],
          ],""",
"""            ["Stations", String(loop.nodes.length - 1)],
            ["Route", loop.nodes.join(" → ")],
            ...(p.builtKm != null ? [
              ["Built (existing lines)", `${p.builtKm} km`],
              ["Not yet built", `${p.pendingKm} km`],
              ["Complete", `${Math.round(100 * p.builtKm / Math.max(1, p.builtKm + p.pendingKm))}%`],
            ] : []),
          ],"""),
]
for a, b in rep:
    if s.count(a) != 1: print('PATCH FAILED: anchor not found ->', a[:70]); sys.exit(1)
    s = s.replace(a, b)
open(p, 'w').write(s); print('map hook patched')
