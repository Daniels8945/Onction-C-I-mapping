import os
from qgis.core import QgsProject, QgsVectorLayer, QgsLineSymbol
D = os.path.dirname(os.path.abspath(__file__))
P = QgsProject.instance()
for l in list(P.mapLayers().values()):
    if l.name().startswith('Loop 5 — NEW'): P.removeMapLayer(l.id())
    if l.name() == 'Loop 5 — current app band': P.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(False)
n = QgsVectorLayer(os.path.join(D, 'loop5_new_for_app.geojson'), 'Loop 5 — NEW (colour trace, cleaned)', 'ogr')
n.renderer().setSymbol(QgsLineSymbol.createSimple({'color': '220,0,120', 'width': '0.5'})); P.addMapLayer(n)
print('added NEW loop 5 (thin magenta) on top of the cyan colour trace; old app band hidden')
