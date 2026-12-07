"""Hover cards + click detail cards for substations, lines and TCN loops,
through one dispatcher (no overlapping handlers). Run from project root. Idempotent."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
p = 'src/hooks/useNigeriaMap.js'; s = open(p).read()
if 'One hover/click dispatcher for substations' in s:
    print('useNigeriaMap.js: already patched')
else:
    start = s.find('    // Substations and transmission lines each render as one layer per status')
    end_anchor = '  // Empty sources/layers for the route highlight'
    end = s.find(end_anchor)
    if start < 0 or end < 0 or end < start: print('PATCH FAILED: anchors not found'); sys.exit(1)
    block = open(os.path.join(here, 'interaction_block.js')).read()
    s = s[:start] + block + '\n' + s[end:]
    old_hover = 'hoverPopupRef.current.setLngLat(lngLat).setHTML(`<div style="font:600 11px sans-serif;">${esc(text)}</div>`).addTo(map);\n  }'
    if old_hover not in s: print('PATCH FAILED: _hoverLabel anchor'); sys.exit(1)
    s = s.replace(old_hover, old_hover + '''
  // Same shared hover popup, but with a rich card (HTML built by the caller,
  // every value already escaped). Never steals pointer events, so it can't
  // flicker by covering the thing it describes.
  function _hoverCard(map, lngLat, html) {
    if (!hoverPopupRef.current) {
      hoverPopupRef.current = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
    }
    hoverPopupRef.current.setLngLat(lngLat).setHTML(html).setMaxWidth("260px").addTo(map);
    hoverPopupRef.current.getElement()?.classList.add("nga-hover-card");
  }''', 1)
    open(p, 'w').write(s); print('useNigeriaMap.js patched')
c = 'src/index.css'; css = open(c).read()
if '.nga-card-desc' not in css:
    css += '''
/* Hover + click cards for substations, lines and TCN loops */
.nga-hover-card { pointer-events: none; z-index: 5; }
.nga-click-card { z-index: 6; }
.nga-card { max-width: 280px; }
.nga-card-desc    { font-size: 10.5px; line-height: 1.4; color: var(--color-light); margin: 0 0 6px; }
.nga-card-hint    { font-size: 9px; color: var(--color-slate); margin-top: 6px; font-style: italic; }
.nga-card-section { font-size: 8px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--color-slate); margin: 8px 0 3px; }
.nga-card-li      { font-size: 10px; padding: 2px 0; display: flex; align-items: center; gap: 5px; color: var(--color-light); }
.nga-card-muted   { color: var(--color-slate); margin-left: auto; font-size: 9.5px; }
.nga-card-mono    { font-family: ui-monospace, Menlo, monospace; font-size: 9.5px; cursor: copy; text-decoration: underline dotted; }
.nga-card-route   { font-size: 10px; line-height: 1.45; color: var(--color-light); }
.nga-card-bar     { height: 4px; border-radius: 2px; background: var(--color-rim); margin: 4px 0 2px; overflow: hidden; }
.nga-card-bar > i { display: block; height: 100%; }
.nga-card-btn     { display: block; width: 100%; text-align: left; background: transparent; border: 1px solid var(--color-rim); border-radius: 4px; padding: 4px 6px; margin-top: 4px; cursor: pointer; color: var(--color-light); }
.nga-card-btn:hover { border-color: var(--color-slate); }
.nga-card-btn .nga-chip { white-space: normal; }
.nga-chip         { display: inline-flex; align-items: center; gap: 4px; font-size: 9.5px; white-space: nowrap; }
.nga-chip > i     { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.nga-click-card .maplibregl-popup-content { max-height: 60vh; overflow-y: auto; }
'''
    open(c, 'w').write(css); print('index.css: card styles added')
else:
    print('index.css: already has card styles')
