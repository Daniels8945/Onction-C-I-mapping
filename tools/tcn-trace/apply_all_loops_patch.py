"""Draw loops 1–4 with their colour-traced bands too (loops 5/6 already are);
stats from the real lines. Run from project root. Idempotent."""
import sys, shutil, os, re
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, 'tcnLoopGeom.js'), 'src/data/tcnLoopGeom.js'); print('tcnLoopGeom.js written')
p = 'src/data/index.js'; s = open(p).read(); changed = 0
for k in ('loop1', 'loop2', 'loop3', 'loop4'):
    if f'TCN_LOOP_GEOM.{k}' in s: continue
    m = re.search(r'(  \{ id: "' + k + r'".*?\n)(    nodes: \[)', s, re.S)
    if not m: print('PATCH FAILED: entry not found for', k); sys.exit(1)
    s = s[:m.start(2)] + f'    followLines: true, geom: TCN_LOOP_GEOM.{k},   // colour-traced TCN band (tcnLoopGeom.js)\n' + s[m.start(2):]
    changed += 1
open(p, 'w').write(s); print('index.js: loops patched:', changed)
