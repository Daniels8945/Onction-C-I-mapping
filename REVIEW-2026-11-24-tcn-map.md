# TCN loop map: review and corrections (24 Nov 2026)

I re-checked the network data against TCN's *Nigerian Map Showing Five Existing and One On-going Transmission Line Loops* (System Planning & Development, TCN C/HQ, 2019). I rendered the map at 600 dpi and compared it symbol by symbol, covering ring colours, line colours and distance labels. I also ran the live database (localhost:4080) through a geometry check.

## What was wrong, and what changed

### 1. Legend colours (frontend: `src/data/legend.js`)

`legend.js` said its colours were "sampled directly" from the TCN legend, but four of them didn't match:

| Item | Was | TCN map | Now |
|---|---|---|---|
| On-going 330kV line | grey `#6b7280` | black | `#111827` |
| Existing 330kV line | sky blue `#0ea5e9` | blue | `#2563eb` |
| On-going bulk S/S ring (outer) | violet `#a78bfa` | magenta | `#d946ef` |
| Existing bulk S/S ring (inner) | yellow `#eab308` | orange | `#f97316` |
| On-going hydro triangle | pink `#ec4899` | magenta | `#d946ef` |

Each status line now also has a faint white casing (`useNigeriaMap.js`), so the black and dark-blue lines stay readable on the dark basemap. The casing toggles with its line.

### 2. Substation status (`server/init/02-tcn-map-corrections.sql`)

| Substation | Was | Map ring | Now |
|---|---|---|---|
| Birnin Kebbi | proposed | blue/orange | **existing** |
| Damaturu | proposed | blue/orange | **existing** |
| Yola | proposed | blue/orange | **existing** |
| Mayo Belwa | proposed | blue | **existing** |
| Obajana | proposed | magenta/green | **on-going** |
| Ayangba | proposed | magenta/green | **on-going** |
| New Maiduguri | proposed | magenta | **on-going** |

**Routing impact:** Birnin Kebbi, Damaturu, Yola and Mayo Belwa are now valid supply points. A customer in Birnin Kebbi now connects 0.5 km away instead of having no grid-connected substation in-state.

### 3. Placeholder names resolved

Each name was confirmed two ways: the label beside the ring on the map, and the LGA the app's own boundary lookup returns for that point.

| Was | Now | LGA |
|---|---|---|
| Unnamed Proposed 17 | Jogana | Gezawa, Kano |
| Unnamed Proposed 18 | Gwiwa | Gwiwa, Jigawa |
| Unnamed Proposed 21 | Ado Ekiti | Ado-Ekiti, Ekiti |
| Unnamed Proposed 22 | Zungeru | Wushishi, Niger |
| Unnamed Proposed 37 | Alkaleri | Alkaleri, Bauchi |
| Unnamed Proposed 38 | Awka | Awka South, Anambra |
| Unnamed Proposed 39 | Yenagoa | Yenagoa, Bayelsa |

### 4. Network topology

- **Birnin Kebbi–Kainji:** the map draws an existing (blue) line labelled 310 km. The data had it as on-going at 291 km. It is now existing at 310 km.
- **New Bussa = Kainji substation.** On the map it's a single blue ring 0.47 km from the Kainji hydro. The data had a separate "proposed" New Bussa node 11 km away. It's now folded into Kainji, and the Kaiama spur goes to Kainji.
- **Added existing lines drawn in blue:** Gombe–Yola (240 km, map label), Gombe–Damaturu and Damaturu–New Maiduguri. Yola–Mayo Belwa–Jalingo is also now existing.
- **Damaturu–Biu "135 km" doesn't exist.** Biu is reached via Buni Yadi, and 135 km is the Gombe–Damaturu label. The segment is replaced by Buni Yadi–Biu.
- **The "113 km" label belongs to Biu–Little Gombi**, not Song–Little Gombi. Both are now fixed.
- **Ikot Ekpene's four circuits run north to Ugwuaji, not New Haven.** The edge is now Ikot Ekpene–Ugwuaji, and loop 5's curve follows it (`src/data/index.js`).

### 5. Line lengths shorter than physically possible (`03-line-length-floor.sql`)

Coordinates in the live DB were refined, but line lengths weren't recomputed. On the refined coordinates, about 40 segments are stored shorter than the straight line between their ends, which no real line can be. Examples:

- Ikeja West–Egbin: 26.7 km stored vs 40.8 km straight-line
- Ikeja West–Akangba: 6.8 vs 16.3
- Ogba–Ikeja West: 3.1 vs 9.9
- Ajaokuta–Lokoja: 27.2 vs 39.1
- Jalingo–Wukari: 53 vs 207

The script raises only those segments to their straight-line distance. That's a strict lower bound, so it never overshoots. Segments that are already at or above straight-line are untouched. **Lagos routes get longer, and so do their loss estimates.** Re-run the script whenever coordinates are refined again.

Map labels were trusted only when they're physically possible. Three labels weren't (Gombe–Damaturu 135, Damaturu–New Maiduguri 260, Alaoji–Ikot Ekpene 38), so those segments use straight-line distances instead.

## Still open (needs your call or better data)

1. **Fresh installs lose your refined coordinates.** `01-onction-grid.sql` still has the old estimates, and the live DB has diverged from it. Before anyone runs `docker compose down -v`, back up the live tables:
   `docker exec mapping-db pg_dump -U mapping -d mapping_grid --data-only -t substation -t grid_edge > backup-grid.sql`
2. **Loop 6 corridor lengths.** The map labels Katsina–Sokoto 408 km and Katsina–(New Kano TS) 196 km, against 255 km and 154 km in the data. The lines under the purple loop are drawn red (proposed) while the loop itself is "on-going". This was left as-is because it doesn't affect routing.
3. **On the map but not in the data:** New Kano TS (on-going, 11.81 km from Kumbotso), an unlabelled on-going S/S between Gazuoa and Daura, Akure (on-going), Okeagbe, Ikot Abasi (on-going NIPP), the Mambila hydro station, and Takum. The map also routes Daura → Gazuoa via that unlabelled node, and has no Katsina–Daura line.
4. **Unnamed Proposed 03** (Bagudu LGA, Kebbi) has no label on the map.
5. **Coordinates to verify:**
   - Ajaokuta S/S sits 0.4 km from Geregu, yet the line is 10.8 km, so it may have been snapped onto Geregu.
   - Kukwaba's straight-line distance from Katampe is 8.5 km against a 24 km map label (its coordinate was a low-confidence guess).
   - Kashimbila hydro (lng 10.15) may be too far east.
6. **Bauchi.** The map draws Jos–Gombe directly, with only the Alkaleri tap between them. The data keeps Jos–Bauchi–Gombe, which matches the real network.

## How to apply to the running stack

```bash
# from the project folder
docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 < server/init/02-tcn-map-corrections.sql
docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 < server/init/03-line-length-floor.sql
docker compose up -d --build web api      # new colours + scripts/ in the api image
docker exec mapping-api node scripts/regenerate-routes.mjs
```

Both SQL scripts are idempotent (tested: a second run changes nothing). They also run automatically after `01` on a fresh database.

---

## Part 2: proposed (red) 330kV lines re-traced (`04-proposed-330kv-lines.sql`)

I traced every red line end to end on a red-ink-only render of the map (600 dpi), region by region. Then I compared each traced line with the stored proposed segments.

**Removed: 14 stored segments that aren't on the map**

- Ogoja–Adiabo/Calabar: the red line runs Ogoja → Ikom → Calabar.
- Wukari–Ogoja (230 km): the 230KM line is Makurdi → Wukari.
- Ayangba–Geregu: the red line leaves the Ajaokuta S/S.
- Obajana–Ajaokuta: Obajana ties in at Lokoja.
- Katsina–Daura: there's no line between them.
- Zaria–Kaduna Town 132kV: Zaria taps the Kano–Kaduna 330kV corridor.
- Kubwa, Kukwaba, Nkalagu and Rigasa segments: these four are place labels with no substation ring. Their 6 segments and the 4 nodes are gone.
- Kumbotso–Katsina: replaced by Katsina → New Kano TS (196 km) → Kumbotso (11.81 km).

**Added: 32 traced segments.** The full list is in the script, with a note on any segment that needed one. Highlights:

- **Kano/Jigawa:** Daura → Gwiwa (46) → Jogana (120) → Dutse (126). Jogana also ties to Kumbotso.
- **Middle belt:** Ajaokuta → Ayangba → Makurdi → Wukari (230), and Lafia → Wukari.
- **Taraba:** Wukari → Mambila (258). Jalingo → Mambila, Jalingo → Yola, and Ogoja → Mambila.
- **South-east:** Ajaokuta → Ugwuaji (160.3) → Abakaliki (85). Onitsha → Awka (33) → Ugwuaji. Onitsha → Ihiala (38), Ikom → Calabar, and Yenagoa → Omoku.
- **South-west:** Ajaokuta → Akure → Omotosho, Obajana → Okeagbe, and New Ibadan tapping Osogbo–Ayede.
- **North-central:** Zungeru loops into Jebba–Shiroro, and Alkaleri taps Bauchi–Gombe.

**New substations: 6**, with town-level coordinates (estimates). Refine them in QGIS:

- New Kano TS (on-going): placed by bearing 11.81 km from Kumbotso.
- Akure (on-going)
- Okeagbe (on-going)
- Ihiala (on-going, NIPP)
- Omoku (on-going, NIPP)
- New Ibadan (proposed): **low confidence.**

**Renamed:** "Adiabo Trx" → "Calabar Trx". The node sat on the Calabar plant's exact coordinates, and the red line ends at Calabar Trx.

**Lengths:** each segment uses the map label where it's possible, otherwise the straight-line distance. Several labels are impossible: Jalingo–Yola "78KM" against a 128 km straight line, and Yenagoa–Omoku "46KM" against 58 km.

**Not modelled:**

- **Second circuits:** the map draws red second circuits parallel to existing blue lines (Kano–Kaduna, Kaduna–Jos, Birnin Kebbi–Kainji, Gwagwalada–Ajaokuta, Gombe–Damaturu, Ikeja West–Ayede). The database allows one row per pair, so these need a `circuits` column if you want them.
- **Lagos inset:** the 132kV red lines in the Lagos inset weren't traced.

**Optional, with routing impact: `server/pending/05-red-lines-stored-as-existing.sql`**

Okpai–Ughelli and Gwagwalada–Katampe are drawn red but stored as existing, and the router uses them. The map instead has Shiroro–Gwagwalada as existing. Applying 05 changes 28 of the 208 stored routes:

- All NNPC Okpai I routes get about 11 km longer (Okpai → BEDC 173.8 → 184.9).
- 5 Geregu/Voltworx routes get about 51 km shorter.

The script isn't run automatically. Your call.

---

## Part 3: red lines traced from the PDF's vectors (`06-traced-proposed-lines.sql`)

Part 2 was traced by eye from a raster image. This part supersedes it, wherever the two differ.

The PDF is an AutoCAD export, so every red line is stored in it as exact vector strokes. I extracted those strokes, merged each corridor's parallel strokes into one centre-line, and split the result at every substation ring. I then warped it onto real coordinates by rubber-sheeting between known substations. The tooling and method are in `tools/tcn-trace/`.

**Result: 63 traced lines.** Each line stores its drawn shape in the new `grid_edge.geom` column, and both ends are pinned to the stored substation coordinates. The map re-pins the ends when it draws, so lines always meet their rings, even after a substation's coordinates are refined.

**Changes against part 2:**

- **Not substations:** Argungu, Buni Yadi and Song have no ring on the map; they're labels sitting on a line. Their segments and nodes are removed. The drawn lines are Birnin Kebbi–Sokoto (via Dosso to Niamey), Damaturu–Biu, and Yola–Little Gombi.
- **Ajaokuta–Ugwuaji** is drawn to New Haven.
- **Ajaokuta–Akure** is drawn via Okeagbe.
- **Awka** connects to New Haven, not Ugwuaji.
- **Calabar Trx** has a blue ring, so it's now **existing**.
- **Lagos inset (new):** the network runs Sakete → New Agbara → hub (unlabelled, near Ota) → Ikeja West. Further lines:
  - hub → Ogijo → Egbin
  - Ikeja West → Oke-Aro → Ogijo
  - hub → Olorunsogo / Ayede
  - Ikeja West → Ejigbo
  - Akangba → Ijora (330kV)

  8 new rings in total. The named ones are placed at their towns; the two unlabelled ones are placed from the map.
- **8 second circuits** are drawn red beside existing blue lines: Kaduna–Jos, Birnin Kebbi–Kainji, Gombe–Damaturu, Gwagwalada–Lokoja, Lokoja–Ajaokuta, Okpai–Ughelli, Gwagwalada–Katampe and New Haven–Ugwuaji. These are now stored as separate `proposed` rows. The table's key became (from, to, status), and routing still reads `existing` only.

**Kept as straight lines (no red to trace):**

- the Alkaleri, Zungeru and New Ibadan taps onto blue corridors (Zungeru and New Ibadan follow their drawn stub first)
- Lafia–Makurdi
- Jalingo–Wukari (drawn green)
- Unnamed Ongoing 01 → Gazuoa (drawn orange)

**Map display:**

- The white outline on line layers is removed.
- Each line layer now shows small end-point dots, so a proposed line visibly lands on its substation even when that substation's existing or on-going layer is switched off.

**Routing is unchanged.** Okpai → BEDC is still 173.8 km.

---

## Part 4: loop 6 (Kainji–Jebba–Shiroro–Kaduna–Kano–Katsina–Sokoto–Birnin Kebbi)

**What TCN drew.** In the PDF, loop 6 is a single closed purple path of 470 points (RGB 0.29, 0, 0.58, 1.41 pt). Walking it, the substations it passes come in this order: Kainji → Jebba → Shiroro → Kaduna → Kumbotso (Kano) → **New Kano TS** → Katsina → Sokoto → Birnin Kebbi → Kainji. Zaria and Millennium City sit beside the band but aren't stops.

**What the app had:** the same stops minus New Kano TS, drawn as a smooth curve through the stop coordinates. That curve bulged east of the Kano–Katsina line and followed none of the actual lines.

**Why the app doesn't copy TCN's band directly.** TCN draws loops as highlight bands beside the lines, offset for clarity. Loop 6 is pushed south of Jebba–Shiroro because loops 4 and 5 occupy the north side on the drawing. Warped onto real coordinates, the band runs 2–19 km beside most stops, and as far as 40–60 km from the Jebba–Shiroro corridor. (`tools/tcn-trace/loopgeo.py` does the warp, for reference.)

**Now.** Loop 6 is drawn **along its real lines** (`followLines: true` in `TCN_LOOPS`): the nine segments between its stops, in order, using the traced shape where one exists. It sits exactly on the network and meets every stop. On corridors it shares with loops 3–5, it keeps the app's usual sideways offset.

**Loop 6 status, read live from the line table.** Clicking the loop shows these figures:

| Segment | Status | km |
|---|---|---|
| Kainji–Jebba | existing | 84 |
| Jebba–Shiroro | existing | 240 |
| Shiroro–Kaduna | existing | 94 |
| Kaduna–Kumbotso (Kano) | existing | 189 |
| Kumbotso–New Kano TS | on-going | 12 |
| New Kano TS–Katsina | on-going | 196 |
| Katsina–Sokoto | on-going | 255 |
| Sokoto–Birnin Kebbi | on-going | 129 |
| Birnin Kebbi–Kainji | existing | 310 |

About 917 km is built and 592 km isn't yet, so the loop is roughly 61% complete. That matches TCN labelling it "on-going".

**The other five loops are unchanged.** The same `followLines` switch applies to them once they've been checked the same way. Their drawn paths are already extracted in `loops_vec.json`.

### Part 4b: loop 6 redrawn with TCN's own band (your feedback)

The first version ran loop 6 straight along its lines. You asked for TCN's curves: the route via Zaria between Kaduna and Kano, the bends around the proposed points, and the shape through Kwara and Niger to match the map.

**Now.** Loop 6 is drawn with **TCN's purple band itself**, transferred onto the real corridor. The transfer is a local rubber sheet built from the loop's own stops (including Zaria and New Kano TS), points along each stop-to-stop corridor, and offset points up to about ±30 pt either side, scaled per hop. So the band keeps TCN's curves and stays beside the corridor, as drawn:

- **Distance from the stops:** 2–12 km. Closest is Kano at 2 km; widest are Jebba and Birnin Kebbi at about 12 km.
- **Kwara and Niger:** the band comes down the west side past Kainji, rounds Jebba, runs east south of the corridor, and rises to Shiroro, as on the map.

**Data.** The band is stored in `src/data/tcnLoopGeom.js` and generated by `tools/tcn-trace/loopband.py`. The built and not-built km still come from the real lines between the stops.

---

## Part 5: connecting proposed lines hidden under other lines (`07-connect-hidden-proposed-lines.sql`)

Where a red stroke was hidden under loops or other lines, or stops short of a ring, it's now connected. Lines are traced from the PDF strokes where a stroke exists and eyeballed where it doesn't. After 07, **every substation in the data has at least one line.**

| Area | Was | Now | How |
|---|---|---|---|
| Ondo | Ajaokuta line ended at Okeagbe, plus a fake Okeagbe–Akure link | Ajaokuta → (under Okeagbe) → **Akure** | traced: the lower red pair passes under the Okeagbe ring |
| Edo | Omotosho's red line went nowhere | Omotosho → **Benin North** → Ihovbor | traced, with Benin North added as an existing (blue) ring |
| Ekiti | Ado Ekiti had no line | Ado Ekiti → Okeagbe | **eyeballed**: no stroke on the map, so tied to the nearest red ring |
| Niger | Shiroro → Gwagwalada red line missing | traced | it was hidden under loops 3, 4 and 5 |
| Kebbi | Unnamed Proposed 03 had no line | loops into Birnin Kebbi–Kainji | **eyeballed** |
| Anambra | Onitsha → Awka dipped in a "V" | Onitsha–Awka direct; Awka joins the main line to New Haven | redrawn |

**Please confirm:**

- **Benin North's position** (6.385 N, 5.615 E): eyeballed in north Benin City, because the map warp put it 38 km off.
- **Ado Ekiti → Okeagbe** versus another tie-in.
- **Unnamed Proposed 03:** should it be named, and is the loop-in right?

**Not connected, on purpose:**

- **Nnewi:** its red stroke goes to the Century IPP generator, not to a substation.
- **Imo:** the black (on-going) lines around Owerri/Omoku/Egbema aren't traced yet. They belong to the on-going layer, not the proposed one.

---

## Part 6: the proposed line under loop 6 (`08-loop6-proposed-chain.sql`)

Under the purple loop, the TCN map draws one continuous red (proposed) line:

**Kainji → Birnin Kebbi → Sokoto → Katsina → New Kano TS → Kano → Zaria → Kaduna (Mando)**

Each leg is covered by red strokes along 82–100% of its length. Kaduna → Shiroro → Jebba → Kainji has no red; those are existing blue lines, so the loop closes on existing lines.

Four legs were stored as `ongoing`, which hid them from the proposed-lines layer and broke the chain after Birnin Kebbi: Birnin Kebbi–Sokoto, Sokoto–Katsina, Katsina–New Kano TS and New Kano TS–Kano. They're now `proposed`, with the same traced shape and length.

**Effects:**

- **No on-going lines left:** the "On-going 330kV Transmission Lines" layer is now empty, because those four were the only on-going lines in the data.
- **Routing:** unchanged, since it only uses existing lines.
- **Loop 6 figures:** unchanged at about 917 km built and 592 km not yet built.

---

## Part 7: loop 5, the outer ring (Ikeja West–Benin–Onitsha–Alaoji–Ikot Ekpene–New Haven–Makurdi–Jos–Kaduna–Shiroro–Jebba–Ganmo–Osogbo)

Loop 5 got the same treatment as loop 6, applying every rule set while reviewing loop 6.

**Stops.** TCN's cyan path (774 points, closed) visits exactly the stops in the data, in the same order. Okpai, Lafia and Abakaliki sit beside the band but aren't stops. **No change to the stop list.**

**Drawing.** TCN's band was transferred onto the real corridor, then corrected:

| Rule (from your loop 6 review) | Loop 5 result |
|---|---|
| Hug each station, not 6–14 km outside it (Kainji, Shiroro) | every station is passed at **2.1–2.8 km** |
| Keep the side TCN drew it on (Shiroro) | fixed per station. Ganmo is passed on the west, as TCN wraps it. Ikeja West is passed from the north fringe so the band doesn't ride over the dense Lagos cluster |
| Never sit on a dot (Sokoto) | **≥ 2 km** clear of every substation dot, not just the stops (Alausa and Ota are at 1.9 km) |
| Stay inside the map (Katsina) | **0** segments leave Nigeria, border or coastline |
| Don't drag corners in (Jebba) | pulls are local; the corners keep their shape |
| Clean curves | the Lagos-inset wiggle and the Ganmo hairpin are smoothed into sweeps; the sharpest remaining turn is about 37° |
| Correct relation to the other loops | crosses loop 6 exactly **twice** (near Jebba and Kaduna), as on the TCN map; no self-crossings |

**Red line under the loop.** Unlike loop 6, there's no continuous red chain under loop 5. Red only runs along Jos–Kaduna (100%) and Ayede–Ikeja West (87%), and both are already stored. Nothing needed adding.

**Status.** Every leg is an existing line: about 2,004 km, 100% built.

The band is in `src/data/tcnLoopGeom.js` (`loop5`), produced by `loopband.py` → `loop5_adjust.py` → `loop5_smooth.py`.

## Part 8: All six loops colour-traced and georeferenced (supersedes Part 7)

Every loop now uses the same method: sample the loop's colour on the 600 dpi page, thin it to a centre-line, fill any stretch hidden under another loop from that loop's own PDF vector path, then georeference it with the 66-point thin-plate spline (the same transform as `qgis/tcn_map_georef_tps.tif`). The method is in `tools/tcn-trace/loops_colour_tps.py`, and the output is in `src/data/tcnLoopGeom.js`. All six loops are wired with `followLines: true`.

| Loop | Colour | Traced from colour | Built km | Pending km |
|---|---|---|---|---|
| 1 | green | 95% | 408 | 0 |
| 2 | maroon | 92% | 653 | 0 |
| 3 | magenta | 97% | 1263 | 122 |
| 4 | yellow | 99% | 933 | 122 |
| 5 | cyan | 100% | 2004 | 0 |
| 6 | purple | 100% | 917 | 595 |

All loops are closed and inside Nigeria, with no self-crossings. Loop 6's top run is clamped at least 7 km inside the Katsina/Sokoto border, which is the only manual rule left. The earlier eyeballed Kainji/Shiroro nudges are replaced by TCN's own drawn line.

Open item: on TCN's map, loop 3 runs Benin–Onitsha–Ugwuaji–Makurdi–Jos–Kaduna–Shiroro–Gwagwalada–Ajaokuta–Benin. It does not pass New Haven or Lokoja, which the app's stop list still names. The drawn band follows TCN; the stop list is unchanged pending confirmation.
