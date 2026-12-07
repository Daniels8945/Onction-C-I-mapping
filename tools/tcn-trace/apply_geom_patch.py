"""Patch useNigeriaMap.js + server/src/index.js to draw traced line geometry.
Run from the project root. Idempotent: refuses if already applied."""
import sys
p = 'src/hooks/useNigeriaMap.js'; s = open(p).read()
if 'grid-edge-ends-' in s: print('map hook already patched'); sys.exit(0)
rep = [
("const EDGE_STATUS_LAYER_GROUPS = Object.fromEntries(TX_LINE_STATUS.map(s => [`gridEdges_${s.key}`, [`grid-edge-casing-${s.key}`, `grid-edge-${s.key}`]]));",
 "const EDGE_STATUS_LAYER_GROUPS = Object.fromEntries(TX_LINE_STATUS.map(s => [`gridEdges_${s.key}`, [`grid-edge-${s.key}`, `grid-edge-ends-${s.key}`]]));"),
("""    // Grid corridors (edges) — resolve each edge's two endpoints to coordinates
    const edgeFeatures = edges
      .map(e => {
        const a = gridNodesRef.current.get(e.from_node), b = gridNodesRef.current.get(e.to_node);
        if (!a || !b) return null;
        return { type: "Feature", properties: { ...e }, geometry: { type: "LineString", coordinates: [[a.lon, a.lat], [b.lon, b.lat]] } };
      })
      .filter(Boolean);
    map.addSource("grid-edge-src", { type: "geojson", data: { type: "FeatureCollection", features: edgeFeatures } });""",
"""    // Grid corridors (edges). A line traced off TCN's map carries its drawn
    // shape in e.geom ([lon, lat] points); its two ends are re-pinned to the
    // substations' current coordinates so lines always meet their rings even
    // after a coordinate is refined. Untraced lines fall back to straight.
    const edgeFeatures = edges
      .map(e => {
        const a = gridNodesRef.current.get(e.from_node), b = gridNodesRef.current.get(e.to_node);
        if (!a || !b) return null;
        const { geom, ...props } = e;
        const coords = Array.isArray(geom) && geom.length >= 2
          ? [[a.lon, a.lat], ...geom.slice(1, -1), [b.lon, b.lat]]
          : [[a.lon, a.lat], [b.lon, b.lat]];
        return { type: "Feature", properties: { ...props, traced: !!geom }, geometry: { type: "LineString", coordinates: coords } };
      })
      .filter(Boolean);
    map.addSource("grid-edge-src", { type: "geojson", data: { type: "FeatureCollection", features: edgeFeatures } });
    // End-point dots, one per (status, substation): shown with their line layer
    // so a proposed line visibly lands on a substation even when that
    // substation's own (existing/ongoing) layer is switched off.
    const endSeen = new Set(), endFeatures = [];
    edges.forEach(e => [e.from_node, e.to_node].forEach(n => {
      const k = `${e.status}|${n}`, nd = gridNodesRef.current.get(n);
      if (!nd || endSeen.has(k)) return; endSeen.add(k);
      endFeatures.push({ type: "Feature", properties: { status: e.status, name: n }, geometry: { type: "Point", coordinates: [nd.lon, nd.lat] } });
    }));
    map.addSource("grid-edge-ends-src", { type: "geojson", data: { type: "FeatureCollection", features: endFeatures } });"""),
("""    TX_LINE_STATUS.forEach(s => {
      // Thin light casing under each line: invisible on the light basemap,
      // but keeps the black on-going / dark-blue existing lines readable on
      // the dark one. Toggles with its line (see EDGE_STATUS_LAYER_GROUPS).
      map.addLayer({ id: `grid-edge-casing-${s.key}`, type: "line", source: "grid-edge-src",
        filter: ["==", ["get", "status"], s.key],
        paint: { "line-color": "#ffffff", "line-width": 3, "line-opacity": 0.45 } });
      map.addLayer({ id: `grid-edge-${s.key}`, type: "line", source: "grid-edge-src",
        filter: ["==", ["get", "status"], s.key],
        paint: { "line-color": s.color, "line-width": 1, "line-opacity": 0.85 } });
    });""",
"""    TX_LINE_STATUS.forEach(s => {
      map.addLayer({ id: `grid-edge-${s.key}`, type: "line", source: "grid-edge-src",
        filter: ["==", ["get", "status"], s.key],
        layout: { "line-join": "round", "line-cap": "round" },
        paint: { "line-color": s.color, "line-width": 1.4, "line-opacity": 0.9 } });
      map.addLayer({ id: `grid-edge-ends-${s.key}`, type: "circle", source: "grid-edge-ends-src",
        filter: ["==", ["get", "status"], s.key],
        paint: { "circle-radius": 2.6, "circle-color": s.color, "circle-stroke-color": s.color, "circle-stroke-width": 0 } });
    });"""),
]
for a, b in rep:
    if s.count(a) != 1: print('PATCH FAILED: anchor not found in', p, '->', a[:80]); sys.exit(1)
    s = s.replace(a, b)
open(p, 'w').write(s); print('map hook patched')
p = 'server/src/index.js'; s = open(p).read()
a = 'SELECT from_node, to_node, km::float AS km, status FROM grid_edge ORDER BY from_node'
b = 'SELECT from_node, to_node, km::float AS km, status, geom FROM grid_edge ORDER BY from_node, status'
if b not in s:
    if s.count(a) != 1: print('PATCH FAILED: api query not found'); sys.exit(1)
    open(p, 'w').write(s.replace(a, b)); print('api patched')
