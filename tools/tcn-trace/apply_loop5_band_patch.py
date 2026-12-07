"""Draw loop 5 (outer ring) with its corrected TCN band; stats from the real lines.
Run from project root (after apply_loop_follow_patch.py and apply_loop6_band_patch.py). Idempotent."""
import sys, shutil, os
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, 'tcnLoopGeom.js'), 'src/data/tcnLoopGeom.js'); print('tcnLoopGeom.js written')
p = 'src/data/index.js'; s = open(p).read()
if 'TCN_LOOP_GEOM.loop5' in s: print('index.js already patched'); sys.exit(0)
a = '''    nodes: ["Ikeja West", "Omotosho", "Benin", "Onitsha", "Alaoji", "Ikot Ekpene", "Ugwuaji", "Apir/Makurdi", "Makeri (Jos)", "Kaduna", "Shiroro", "Jebba", "Ganmo (Ilorin)", "Osogbo", "Ayede (Ibadan)", "Ikeja West"] },'''
b = '''    // Re-checked against TCN's cyan path (same stops, same order). Drawn with
    // TCN's band, corrected like loop 6 (tcnLoopGeom.js); stats from the lines.
    followLines: true, geom: TCN_LOOP_GEOM.loop5,
    nodes: ["Ikeja West", "Omotosho", "Benin", "Onitsha", "Alaoji", "Ikot Ekpene", "Ugwuaji", "Apir/Makurdi", "Makeri (Jos)", "Kaduna", "Shiroro", "Jebba", "Ganmo (Ilorin)", "Osogbo", "Ayede (Ibadan)", "Ikeja West"] },'''
if s.count(a) != 1: print('PATCH FAILED: loop5 nodes line not found'); sys.exit(1)
open(p, 'w').write(s.replace(a, b)); print('index.js patched')
