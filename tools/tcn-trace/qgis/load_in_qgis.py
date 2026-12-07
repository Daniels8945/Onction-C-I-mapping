# Run in QGIS: Plugins ▸ Python Console ▸ Show Editor ▸ open this file ▸ Run
# (or in the console:  exec(open('<this file>').read()) )
import os
from qgis.core import (QgsProject, QgsRasterLayer, QgsVectorLayer, QgsLineSymbol, QgsMarkerSymbol,
                       QgsCoordinateReferenceSystem, QgsPalLayerSettings, QgsVectorLayerSimpleLabeling,
                       QgsTextFormat, QgsTextBufferSettings)
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
D = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.path.expanduser('~/Desktop/Onction-C-I-mapping/tools/tcn-trace/qgis')
P = QgsProject.instance()
for lyr in list(P.mapLayers().values()):
    if lyr.name().startswith('TCN ') or lyr.name().startswith('Loop 5') or lyr.name() in ('OpenStreetMap', 'Substations (live)'):
        P.removeMapLayer(lyr.id())
osm = QgsRasterLayer('type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0', 'OpenStreetMap', 'wms')
P.addMapLayer(osm)
tcn = QgsRasterLayer(os.path.join(D, 'tcn_map_georef_tps.tif'), 'TCN map (TPS georeferenced)')
tcn.renderer().setOpacity(0.55); P.addMapLayer(tcn)
cur = QgsVectorLayer(os.path.join(D, 'loop5_app_current.geojson'), 'Loop 5 — current app band', 'ogr')
cur.renderer().setSymbol(QgsLineSymbol.createSimple({'color': '0,110,130', 'width': '0.7', 'line_style': 'dash'})); P.addMapLayer(cur)
tr = QgsVectorLayer(os.path.join(D, 'loop5_colourtrace_tps.geojson'), 'Loop 5 — TCN colour trace #00FFFF', 'ogr')
tr.renderer().setSymbol(QgsLineSymbol.createSimple({'color': '0,255,255', 'width': '1.2'})); P.addMapLayer(tr)
subs = QgsVectorLayer(os.path.join(D, 'substations_live.geojson'), 'Substations (live)', 'ogr')
subs.renderer().setSymbol(QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255', 'outline_color': '200,0,0', 'size': '2.4', 'outline_width': '0.5'}))
lab = QgsPalLayerSettings(); lab.fieldName = 'name'; tf = QgsTextFormat(); tf.setFont(QFont('Arial', 8)); tf.setSize(8)
buf = QgsTextBufferSettings(); buf.setEnabled(True); buf.setSize(0.8); tf.setBuffer(buf); lab.setFormat(tf)
subs.setLabeling(QgsVectorLayerSimpleLabeling(lab)); subs.setLabelsEnabled(True); P.addMapLayer(subs)
P.setCrs(QgsCoordinateReferenceSystem('EPSG:3857'))
iface.mapCanvas().setExtent(iface.mapCanvas().mapSettings().layerExtentToOutputExtent(tr, tr.extent().buffered(0.4)))
iface.mapCanvas().refresh()
print('Loaded: OSM, TCN map (TPS), current app band (dashed), TCN colour trace (cyan), substations')
