import json, math, numpy as np
exec(open('trace.py').read())          # rebuild graph (rings now include Benin North)
import io, contextlib
G = {}
def geo_pts(a, b):
    p = dijkstra(a, b); return p
G[('Omotosho','Benin North')] = dijkstra('Omotosho','Benin North')
G[('Shiroro','Gwagwalada')] = dijkstra('Shiroro','Gwagwalada')
G[('Ajaokuta','Okeagbe')] = dijkstra('Ajaokuta','Okeagbe')
G[('Okeagbe','Akure')] = dijkstra('Okeagbe','Akure')
for k,v in G.items(): print(k, 'none' if not v else f'{len(v)} pts, {plen(v):.1f} pt')
bn = syms[57]; print('Benin North ring PDF', bn['cx'], bn['cy'])
json.dump({f'{a}|{b}': v for (a,b),v in G.items() if v}, open('gap_paths.json','w'))
