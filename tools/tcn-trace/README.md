# TCN map → traced proposed lines

These scripts produced `server/init/06-traced-proposed-lines.sql`. They read the red (proposed 330kV) line strokes straight out of the TCN loop-map PDF, which is a vector AutoCAD export. They then warp those strokes onto real coordinates.

| Step | Script | Output |
|---|---|---|
| Extract red strokes, rings and labels from the PDF (PyMuPDF) | done inline. The results are in `vec.json` and `syms.json` | ring symbols with their nearby labels |
| Merge double/triple strokes into centre-lines, split at rings, walk ring → ring (straight through crossings, branching only at T-taps) | `trace.py` (the hand-verified ring → name table is `GCP` at the top) | `paths.json` |
| Rubber-sheet PDF → lon/lat between known substations (Delaunay, piecewise affine) and report accuracy | `georef.py` | leave-one-out error |
| Pin line ends to substation coordinates, simplify, compare with the live line table | `build.py` (needs `live_subs.csv` and `live_edges.csv` exported from the API) | `result.json` |
| Write the migration | `gen06.py` | `06-*.sql` |

**Re-run after refining coordinates in QGIS.** Line ends are re-pinned by the map at draw time anyway, but the bends in between are warped using whatever coordinates the substations have. Export fresh CSVs from `/api/substations` and `/api/grid-edges`, then run `trace.py → build.py → gen06.py`.

**Accuracy.** Line ends are exact (they're pinned to the substations). The bends between them carry the source map's own warp: in the leave-one-out test, the median error is about 24 km.

`apply_geom_patch.py` is the one-off code patch that makes the API return `geom` and the map draw it. It's idempotent.

Python deps: `pymupdf scikit-image scipy numpy pillow`.
