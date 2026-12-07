"""Draw loop 6 with TCN's band (src/data/tcnLoopGeom.js) while keeping the
built/not-built figures computed from the real lines. Run from project root
after apply_loop_follow_patch.py. Idempotent."""
import sys, shutil, os
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, 'tcnLoopGeom.js'), 'src/data/tcnLoopGeom.js'); print('tcnLoopGeom.js written')
p = 'src/data/index.js'; s = open(p).read()
if 'TCN_LOOP_GEOM' not in s:
    a = '''    followLines: true,
    nodes: ["Kainji", "Jebba", "Shiroro", "Kaduna", "Kumbotso (Kano)", "New Kano TS", "Katsina", "Sokoto", "Birnin Kebbi", "Kainji"] },'''
    b = '''    // geom: TCN's own drawn band, transferred onto the real corridor (curves
    // around Kwara/Niger, via Zaria between Kaduna and Kano). Stats still come
    // from the real lines between the stops (followLines).
    followLines: true, geom: TCN_LOOP_GEOM.loop6,
    nodes: ["Kainji", "Jebba", "Shiroro", "Kaduna", "Kumbotso (Kano)", "New Kano TS", "Katsina", "Sokoto", "Birnin Kebbi", "Kainji"] },'''
    if s.count(a) != 1: print('PATCH FAILED: loop6 followLines entry not found'); sys.exit(1)
    s = 'import { TCN_LOOP_GEOM } from "./tcnLoopGeom.js";\n' + s.replace(a, b)
    open(p, 'w').write(s); print('index.js patched')
else: print('index.js already patched')
p = 'src/hooks/useNigeriaMap.js'; s = open(p).read()
a = '''        if (coords.length >= 2) features.push({
          type: "Feature",
          properties: { loopId: loop.id, loopName: loop.name, color: loop.color, status: loop.status,
                        builtKm: Math.round(builtKm), pendingKm: Math.round(pendingKm) },
          geometry: { type: "LineString", coordinates: coords },
        });'''
b = '''        // A loop with a traced TCN band (loop.geom) is drawn with it; the
        // stats above still come from the real lines between its stops.
        const drawn = Array.isArray(loop.geom) && loop.geom.length > 2 ? loop.geom : coords;
        if (drawn.length >= 2) features.push({
          type: "Feature",
          properties: { loopId: loop.id, loopName: loop.name, color: loop.color, status: loop.status,
                        builtKm: Math.round(builtKm), pendingKm: Math.round(pendingKm) },
          geometry: { type: "LineString", coordinates: drawn },
        });'''
if 'const drawn = Array.isArray(loop.geom)' in s: print('map hook already patched'); sys.exit(0)
if s.count(a) != 1: print('PATCH FAILED: followLines push not found'); sys.exit(1)
open(p, 'w').write(s.replace(a, b)); print('map hook patched')
