import os
from qgis.core import QgsProject, QgsVectorLayer, QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsLineSymbol
D = os.path.dirname(os.path.abspath(__file__)); P = QgsProject.instance()
for l in list(P.mapLayers().values()):
    if l.name().startswith('Loop 5') or l.name().startswith('All loops'): P.removeMapLayer(l.id())
v = QgsVectorLayer(os.path.join(D, 'all_loops_colourtrace_tps.geojson'), 'All loops — colour-traced (in the app)', 'ogr')
cats = []
for k, c in [('loop1','0,255,0'),('loop2','114,0,28'),('loop3','255,0,255'),('loop4','255,215,0'),('loop5','0,200,220'),('loop6','74,0,149')]:
    cats.append(QgsRendererCategory(k, QgsLineSymbol.createSimple({'color': c, 'width': '0.9'}), k))
v.setRenderer(QgsCategorizedSymbolRenderer('loop', cats)); P.addMapLayer(v)
print('All six loops added')
