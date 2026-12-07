-- =====================================================================
-- 06 — Proposed (red) 330kV lines traced from the PDF's own vectors.
-- Generated 2026-11-24.
--
-- The TCN map PDF is an AutoCAD export: every red line is stored in it as
-- exact vector strokes (RGB 1,0,0 and 1,0,0.25 at 0.15 pt). Those strokes
-- were extracted, double/triple strokes merged to one centre-line, split at
-- every substation ring they run into, and warped onto real coordinates by
-- local rubber-sheeting between known substations. Each line now carries its
-- drawn shape in grid_edge.geom (array of [lon, lat]); both ends are pinned
-- exactly to the stored substation coordinates, so lines always meet.
--
-- Lengths: stored lengths (often TCN's printed labels) are kept; new lines
-- use the traced length.
--
-- Safe to re-run. Apply:
--   docker exec -i mapping-db psql -U mapping -d mapping_grid -v ON_ERROR_STOP=1 \
--     < server/init/06-traced-proposed-lines.sql
-- then rebuild api + web (the API now returns geom; the map draws it).
-- =====================================================================
BEGIN;

-- 1. Schema: drawn geometry, and allow a proposed 2nd circuit beside an
--    existing line on the same pair (routing only ever reads 'existing').
ALTER TABLE grid_edge ADD COLUMN IF NOT EXISTS geom jsonb;
DO $$ BEGIN
  IF (SELECT pg_get_constraintdef(oid) FROM pg_constraint
       WHERE conrelid = 'grid_edge'::regclass AND contype = 'p') NOT LIKE '%status%' THEN
    ALTER TABLE grid_edge DROP CONSTRAINT grid_edge_pkey;
    ALTER TABLE grid_edge ADD PRIMARY KEY (from_node, to_node, status);
  END IF;
END $$;

-- 2. Rings the red lines run to that weren't in the data (Lagos inset etc.)
INSERT INTO substation (name, voltage_kv, lat, lon, is_injection, status) VALUES
  ('Unnamed Ongoing 01', 330, 13.114200, 7.724170, true, 'ongoing'),
  ('Unnamed Proposed 40', 330, 6.764470, 3.227670, true, 'proposed'),
  ('New Agbara', 330, 6.515000, 3.075000, true, 'proposed'),
  ('Ogijo', 330, 6.695000, 3.505000, true, 'proposed'),
  ('Oke-Aro', 330, 6.705000, 3.330000, true, 'proposed'),
  ('Ejigbo', 330, 6.555000, 3.300000, true, 'proposed'),
  ('Ijora 330kV', 330, 6.468000, 3.380000, true, 'proposed'),
  ('Olorunsogo', 330, 6.884800, 3.316200, true, 'existing')
ON CONFLICT (name) DO NOTHING;
-- Unnamed Ongoing 01: magenta ring, unlabelled, between Daura and Gazuoa; position from the map
-- Unnamed Proposed 40: red ring, unlabelled hub west of Ikeja West (near Ota); position from the map
-- New Agbara: red ring; Agbara town
-- Ogijo: red ring; Ogijo town
-- Oke-Aro: red ring; Oke-Aro, Ifo
-- Ejigbo: red ring; Ejigbo, Lagos
-- Ijora 330kV: red ring beside Akangba; Ijora
-- Olorunsogo: blue ring; Olorunsogo power station site

-- New Ibadan's position was a low-confidence guess; use the map-derived one.
UPDATE substation SET lat = 7.700400, lon = 4.222520
 WHERE name = 'New Ibadan' AND lat = 7.52 AND lon = 4.03;
-- The red line from Ikom ends at a BLUE (existing) ring at Calabar Trx.
UPDATE substation SET status = 'existing' WHERE name = 'Calabar Trx' AND status = 'proposed';

-- 3. Stored proposed lines the drawn network contradicts.
--    Argungu, Buni Yadi and Song have no ring on the map (labels on a line).
DELETE FROM grid_edge WHERE status <> 'existing' AND (from_node, to_node) IN (
  ('Ajaokuta','Ugwuaji'), ('Ugwuaji','Ajaokuta'),      -- drawn: Ajaokuta → New Haven
  ('Ajaokuta','Akure'), ('Akure','Ajaokuta'),          -- drawn: Ajaokuta → Okeagbe → Akure
  ('Awka','Ugwuaji'), ('Ugwuaji','Awka'),              -- drawn: Awka → New Haven
  ('Sakete','Ikeja West'), ('Ikeja West','Sakete'),    -- drawn: Sakete → New Agbara → hub → Ikeja West
  ('Daura','Gazuoa'), ('Gazuoa','Daura'),              -- drawn: Daura → unlabelled on-going S/S
  ('Sokoto','Argungu'), ('Argungu','Birnin Kebbi'), ('Argungu','Sokoto'), ('Birnin Kebbi','Argungu'),
  ('Damaturu','Buni Yadi'), ('Buni Yadi','Biu'), ('Buni Yadi','Damaturu'), ('Biu','Buni Yadi'),
  ('Yola','Song'), ('Song','Little Gombi'), ('Song','Yola'), ('Little Gombi','Song'));
DELETE FROM substation s WHERE s.name IN ('Argungu', 'Buni Yadi', 'Song')
  AND NOT EXISTS (SELECT 1 FROM grid_edge e WHERE s.name IN (e.from_node, e.to_node));

-- The unlabelled ring → Gazuoa leg is drawn ORANGE (not in the legend);
-- kept so Gazuoa stays connected, straight geometry.
INSERT INTO grid_edge (from_node, to_node, km, status)
SELECT 'Unnamed Ongoing 01', 'Gazuoa', 72, 'proposed'
ON CONFLICT DO NOTHING;

-- 4. The traced red lines.
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ajaokuta', 'New Haven', 170.54, 'proposed', '[[6.65489,7.472],[6.69378,7.40987],[6.74218,7.29528],[7.49844,6.39952],[7.52507,6.34766],[7.53796,6.45622]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ajaokuta', 'Okeagbe', 106.0, 'proposed', '[[6.65489,7.472],[6.60922,7.44597],[5.83478,7.53773],[5.79129,7.55558],[5.767,7.633]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Akangba', 'Ijora 330kV', 4.75, 'proposed', '[[3.34665,6.495],[3.38,6.468]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Akure', 'Okeagbe', 78.84, 'proposed', '[[5.1931,7.2526],[5.30601,7.28396],[5.71554,7.52242],[5.767,7.633]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Awka', 'New Haven', 76.92, 'proposed', '[[7.07773,6.21895],[7.062,6.16073],[7.51408,6.29596],[7.52426,6.34224],[7.53796,6.45622]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ayede (Ibadan)', 'Unnamed Proposed 40', 97.63, 'proposed', '[[3.85639,7.37209],[3.78382,7.27335],[3.36538,6.88414],[3.26979,6.81488],[3.25133,6.77589],[3.22767,6.76447]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Biu', 'Damaturu', 103.35, 'proposed', '[[12.02993,10.8404],[12.05573,10.89212],[12.09455,11.32152],[11.98173,11.70291],[11.95977,11.74094]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Daura', 'Unnamed Ongoing 01', 64.73, 'proposed', '[[8.31452,13.03575],[8.24694,13.05359],[7.7836,13.09652],[7.72417,13.1142]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Egbin', 'Ogijo', 40.15, 'proposed', '[[3.61459,6.56555],[3.4314,6.62596],[3.39561,6.67219],[3.505,6.695]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ejigbo', 'Ikeja West', 7.88, 'proposed', '[[3.3,6.555],[3.24759,6.60314]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ikeja West', 'Oke-Aro', 15.62, 'proposed', '[[3.24759,6.60314],[3.27241,6.61846],[3.31861,6.70718],[3.33,6.705]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ikeja West', 'Unnamed Proposed 40', 18.6, 'proposed', '[[3.24759,6.60314],[3.21659,6.69443],[3.22767,6.76447]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Little Gombi', 'Yola', 120.66, 'proposed', '[[12.73637,10.16513],[12.36011,9.59371],[12.47907,9.20715]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('New Agbara', 'Sakete', 52.08, 'proposed', '[[3.075,6.515],[3.04063,6.5356],[2.6953,6.73997],[2.6667,6.7333]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('New Agbara', 'Unnamed Proposed 40', 32.54, 'proposed', '[[3.075,6.515],[3.16847,6.66798],[3.20721,6.71933],[3.22767,6.76447]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ogijo', 'Oke-Aro', 19.67, 'proposed', '[[3.505,6.695],[3.43523,6.71152],[3.39365,6.71574],[3.33,6.705]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ogijo', 'Unnamed Proposed 40', 33.04, 'proposed', '[[3.505,6.695],[3.43996,6.71274],[3.43006,6.73074],[3.25951,6.76607],[3.25085,6.77401],[3.22767,6.76447]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Olorunsogo', 'Unnamed Proposed 40', 17.01, 'proposed', '[[3.3162,6.8848],[3.26625,6.80934],[3.25133,6.77589],[3.22767,6.76447]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
UPDATE grid_edge SET geom = '[[8.1137,6.3249],[8.05542,6.32649],[7.64141,6.38637],[7.55818,6.40284]]'::jsonb WHERE from_node = 'Abakaliki' AND to_node = 'Ugwuaji' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.55818,6.40284],[7.64141,6.38637],[8.05542,6.32649],[8.1137,6.3249]]'::jsonb WHERE from_node = 'Ugwuaji' AND to_node = 'Abakaliki' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.65489,7.472],[7.09289,7.22343],[7.1683,7.1739]]'::jsonb WHERE from_node = 'Ajaokuta' AND to_node = 'Ayangba' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.1683,7.1739],[7.09289,7.22343],[6.65489,7.472]]'::jsonb WHERE from_node = 'Ayangba' AND to_node = 'Ajaokuta' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[5.1931,7.2526],[5.12345,7.15926],[4.70908,6.73566]]'::jsonb WHERE from_node = 'Akure' AND to_node = 'Omotosho' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[4.70908,6.73566],[5.12345,7.15926],[5.1931,7.2526]]'::jsonb WHERE from_node = 'Omotosho' AND to_node = 'Akure' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.56968,7.62685],[8.50225,7.58411],[7.1683,7.1739]]'::jsonb WHERE from_node = 'Apir/Makurdi' AND to_node = 'Ayangba' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.1683,7.1739],[8.50225,7.58411],[8.56968,7.62685]]'::jsonb WHERE from_node = 'Ayangba' AND to_node = 'Apir/Makurdi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.56968,7.62685],[8.62469,7.62564],[9.49024,7.80853],[9.54713,7.82357],[9.55995,7.8706],[9.57401,7.87551],[9.77812,7.87819]]'::jsonb WHERE from_node = 'Apir/Makurdi' AND to_node = 'Wukari' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[9.77812,7.87819],[9.57401,7.87551],[9.55995,7.8706],[9.54713,7.82357],[9.49024,7.80853],[8.62469,7.62564],[8.56968,7.62685]]'::jsonb WHERE from_node = 'Wukari' AND to_node = 'Apir/Makurdi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.07773,6.21895],[7.06101,6.161],[7.01599,6.1302],[6.92989,6.05932],[6.8025,6.11682]]'::jsonb WHERE from_node = 'Awka' AND to_node = 'Onitsha' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.8025,6.11682],[6.92989,6.05932],[7.01599,6.1302],[7.06101,6.161],[7.07773,6.21895]]'::jsonb WHERE from_node = 'Onitsha' AND to_node = 'Awka' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[10.19168,11.67409],[9.26097,11.81347]]'::jsonb WHERE from_node = 'Azare' AND to_node = 'Dutse' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[9.26097,11.81347],[10.19168,11.67409]]'::jsonb WHERE from_node = 'Dutse' AND to_node = 'Azare' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[10.19168,11.67409],[10.28277,11.65759],[11.0196,11.68535],[11.07159,11.71019]]'::jsonb WHERE from_node = 'Azare' AND to_node = 'Potiskum' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.07159,11.71019],[11.0196,11.68535],[10.28277,11.65759],[10.19168,11.67409]]'::jsonb WHERE from_node = 'Potiskum' AND to_node = 'Azare' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[4.1974,12.4534],[4.07611,12.52348],[2.92441,13.08206],[2.91338,13.08727],[2.88075,13.06996]]'::jsonb WHERE from_node = 'Birnin Kebbi' AND to_node = 'Dosso' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[2.88075,13.06996],[2.91338,13.08727],[2.92441,13.08206],[4.07611,12.52348],[4.1974,12.4534]]'::jsonb WHERE from_node = 'Dosso' AND to_node = 'Birnin Kebbi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[4.1974,12.4534],[4.2927,12.47698],[5.17796,12.98302],[5.2476,13.0059]]'::jsonb WHERE from_node = 'Birnin Kebbi' AND to_node = 'Sokoto' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[5.2476,13.0059],[5.17796,12.98302],[4.2927,12.47698],[4.1974,12.4534]]'::jsonb WHERE from_node = 'Sokoto' AND to_node = 'Birnin Kebbi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[12.02993,10.8404],[12.14119,10.79325],[12.73695,10.21888],[12.73637,10.16513]]'::jsonb WHERE from_node = 'Biu' AND to_node = 'Little Gombi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[12.73637,10.16513],[12.73695,10.21888],[12.14119,10.79325],[12.02993,10.8404]]'::jsonb WHERE from_node = 'Little Gombi' AND to_node = 'Biu' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.33981,5.07023],[8.39456,5.22277],[8.7167,5.9667]]'::jsonb WHERE from_node = 'Calabar Trx' AND to_node = 'Ikom' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.7167,5.9667],[8.39456,5.22277],[8.33981,5.07023]]'::jsonb WHERE from_node = 'Ikom' AND to_node = 'Calabar Trx' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.95977,11.74094],[11.86053,11.74268],[11.2817,11.71332],[11.26123,11.72633],[11.22036,11.73143],[11.07159,11.71019]]'::jsonb WHERE from_node = 'Damaturu' AND to_node = 'Potiskum' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.07159,11.71019],[11.22036,11.73143],[11.26123,11.72633],[11.2817,11.71332],[11.86053,11.74268],[11.95977,11.74094]]'::jsonb WHERE from_node = 'Potiskum' AND to_node = 'Damaturu' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.31452,13.03575],[8.26903,12.99021],[8.23082,12.89827],[8.2868,12.7722],[8.2859,12.73681]]'::jsonb WHERE from_node = 'Daura' AND to_node = 'Gwiwa' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.2859,12.73681],[8.2868,12.7722],[8.23082,12.89827],[8.26903,12.99021],[8.31452,13.03575]]'::jsonb WHERE from_node = 'Gwiwa' AND to_node = 'Daura' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[2.88075,13.06996],[2.90943,13.09067],[2.70313,13.21116],[2.20829,13.49866],[2.11308,13.5171]]'::jsonb WHERE from_node = 'Dosso' AND to_node = 'Niamey' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[2.11308,13.5171],[2.20829,13.49866],[2.70313,13.21116],[2.90943,13.09067],[2.88075,13.06996]]'::jsonb WHERE from_node = 'Niamey' AND to_node = 'Dosso' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[9.26097,11.81347],[9.24019,11.84751],[9.22382,11.85367],[8.77644,11.98211],[8.70386,12.01319]]'::jsonb WHERE from_node = 'Dutse' AND to_node = 'Jogana' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.70386,12.01319],[8.77644,11.98211],[9.22382,11.85367],[9.24019,11.84751],[9.26097,11.81347]]'::jsonb WHERE from_node = 'Jogana' AND to_node = 'Dutse' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.2859,12.73681],[8.70386,12.01319]]'::jsonb WHERE from_node = 'Gwiwa' AND to_node = 'Jogana' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.70386,12.01319],[8.2859,12.73681]]'::jsonb WHERE from_node = 'Jogana' AND to_node = 'Gwiwa' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.86,5.851],[6.8025,6.11682]]'::jsonb WHERE from_node = 'Ihiala' AND to_node = 'Onitsha' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.8025,6.11682],[6.86,5.851]]'::jsonb WHERE from_node = 'Onitsha' AND to_node = 'Ihiala' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.7167,5.9667],[8.68447,6.43738],[8.68851,6.52649]]'::jsonb WHERE from_node = 'Ikom' AND to_node = 'Ogoja' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.68851,6.52649],[8.68447,6.43738],[8.7167,5.9667]]'::jsonb WHERE from_node = 'Ogoja' AND to_node = 'Ikom' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.36005,8.89251],[11.40144,8.77379],[11.5203,8.52054],[11.53595,8.45148],[11.25726,7.02513],[11.2368,7.02368],[11.2248,6.9314]]'::jsonb WHERE from_node = 'Jalingo' AND to_node = 'Mambila' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.2248,6.9314],[11.2368,7.02368],[11.25726,7.02513],[11.53595,8.45148],[11.5203,8.52054],[11.40144,8.77379],[11.36005,8.89251]]'::jsonb WHERE from_node = 'Mambila' AND to_node = 'Jalingo' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.36005,8.89251],[11.39456,8.80854],[11.42455,8.85848],[12.4534,9.18464],[12.47907,9.20715]]'::jsonb WHERE from_node = 'Jalingo' AND to_node = 'Yola' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[12.47907,9.20715],[12.4534,9.18464],[11.42455,8.85848],[11.39456,8.80854],[11.36005,8.89251]]'::jsonb WHERE from_node = 'Yola' AND to_node = 'Jalingo' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.70386,12.01319],[8.18938,11.61162],[8.19698,11.66073],[8.47531,11.92818]]'::jsonb WHERE from_node = 'Jogana' AND to_node = 'Kumbotso (Kano)' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.47531,11.92818],[8.19698,11.66073],[8.18938,11.61162],[8.70386,12.01319]]'::jsonb WHERE from_node = 'Kumbotso (Kano)' AND to_node = 'Jogana' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.4123,10.59198],[7.43353,10.60271],[7.43242,10.59181],[7.42,10.55]]'::jsonb WHERE from_node = 'Kaduna' AND to_node = 'Millennium City' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.42,10.55],[7.43242,10.59181],[7.43353,10.60271],[7.4123,10.59198]]'::jsonb WHERE from_node = 'Millennium City' AND to_node = 'Kaduna' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.4123,10.59198],[7.45097,10.64826],[7.73047,11.11871],[7.73884,11.13721],[7.71888,11.1189],[7.70879,11.11645]]'::jsonb WHERE from_node = 'Kaduna' AND to_node = 'Zaria' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.70879,11.11645],[7.71888,11.1189],[7.73884,11.13721],[7.73047,11.11871],[7.45097,10.64826],[7.4123,10.59198]]'::jsonb WHERE from_node = 'Zaria' AND to_node = 'Kaduna' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[3.93483,9.58443],[3.99447,9.57514],[4.50769,9.77909],[4.5644,9.80265],[4.60875,9.85654]]'::jsonb WHERE from_node = 'Kaiama' AND to_node = 'Kainji' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[4.60875,9.85654],[4.5644,9.80265],[4.50769,9.77909],[3.99447,9.57514],[3.93483,9.58443]]'::jsonb WHERE from_node = 'Kainji' AND to_node = 'Kaiama' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[3.93483,9.58443],[2.62669,9.34088]]'::jsonb WHERE from_node = 'Kaiama' AND to_node = 'Parakuyi' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[2.62669,9.34088],[3.93483,9.58443]]'::jsonb WHERE from_node = 'Parakuyi' AND to_node = 'Kaiama' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.6018,12.9908],[8.40748,12.01111]]'::jsonb WHERE from_node = 'Katsina' AND to_node = 'New Kano TS' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.40748,12.01111],[7.6018,12.9908]]'::jsonb WHERE from_node = 'New Kano TS' AND to_node = 'Katsina' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.6018,12.9908],[7.56401,13.00502],[7.49279,13.0055],[5.36006,13.01128],[5.2476,13.0059]]'::jsonb WHERE from_node = 'Katsina' AND to_node = 'Sokoto' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[5.2476,13.0059],[5.36006,13.01128],[7.49279,13.0055],[7.56401,13.00502],[7.6018,12.9908]]'::jsonb WHERE from_node = 'Sokoto' AND to_node = 'Katsina' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.47531,11.92818],[8.4421,11.92616],[8.40446,11.97778],[8.40748,12.01111]]'::jsonb WHERE from_node = 'Kumbotso (Kano)' AND to_node = 'New Kano TS' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.40748,12.01111],[8.40446,11.97778],[8.4421,11.92616],[8.47531,11.92818]]'::jsonb WHERE from_node = 'New Kano TS' AND to_node = 'Kumbotso (Kano)' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.47531,11.92818],[8.20178,11.66558],[8.16011,11.61872],[8.12816,11.59422],[7.77252,11.18113],[7.73884,11.13721],[7.72698,11.12492],[7.70879,11.11645]]'::jsonb WHERE from_node = 'Kumbotso (Kano)' AND to_node = 'Zaria' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.70879,11.11645],[7.72698,11.12492],[7.73884,11.13721],[7.77252,11.18113],[8.12816,11.59422],[8.16011,11.61872],[8.20178,11.66558],[8.47531,11.92818]]'::jsonb WHERE from_node = 'Zaria' AND to_node = 'Kumbotso (Kano)' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.5142,8.4939],[8.46988,8.4702],[8.42979,8.49244],[7.65,9.0]]'::jsonb WHERE from_node = 'Lafia' AND to_node = 'New Apo' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[7.65,9.0],[8.42979,8.49244],[8.46988,8.4702],[8.5142,8.4939]]'::jsonb WHERE from_node = 'New Apo' AND to_node = 'Lafia' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.5142,8.4939],[8.54474,8.3637],[8.58564,8.30125],[9.52783,7.94873],[9.56151,7.87114],[9.77812,7.87819]]'::jsonb WHERE from_node = 'Lafia' AND to_node = 'Wukari' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[9.77812,7.87819],[9.56151,7.87114],[9.52783,7.94873],[8.58564,8.30125],[8.54474,8.3637],[8.5142,8.4939]]'::jsonb WHERE from_node = 'Wukari' AND to_node = 'Lafia' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.63049,7.82263],[6.54172,7.86946],[6.53208,7.85488],[6.37197,7.90877],[6.3167,7.9333]]'::jsonb WHERE from_node = 'Lokoja' AND to_node = 'Obajana' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.3167,7.9333],[6.37197,7.90877],[6.53208,7.85488],[6.54172,7.86946],[6.63049,7.82263]]'::jsonb WHERE from_node = 'Obajana' AND to_node = 'Lokoja' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.2248,6.9314],[11.16307,6.89241],[8.68851,6.52649]]'::jsonb WHERE from_node = 'Mambila' AND to_node = 'Ogoja' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[8.68851,6.52649],[11.16307,6.89241],[11.2248,6.9314]]'::jsonb WHERE from_node = 'Ogoja' AND to_node = 'Mambila' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[11.2248,6.9314],[11.20353,7.01917],[11.08723,7.01427],[11.03722,7.04617],[9.85264,7.82046],[9.77812,7.87819]]'::jsonb WHERE from_node = 'Mambila' AND to_node = 'Wukari' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[9.77812,7.87819],[9.85264,7.82046],[11.03722,7.04617],[11.08723,7.01427],[11.20353,7.01917],[11.2248,6.9314]]'::jsonb WHERE from_node = 'Wukari' AND to_node = 'Mambila' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.3167,7.9333],[5.79,7.65482],[5.767,7.633]]'::jsonb WHERE from_node = 'Obajana' AND to_node = 'Okeagbe' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[5.767,7.633],[5.79,7.65482],[6.3167,7.9333]]'::jsonb WHERE from_node = 'Okeagbe' AND to_node = 'Obajana' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.65,5.3],[6.57206,5.25554],[6.54203,5.22697],[6.30526,4.98832],[6.27668,4.93277]]'::jsonb WHERE from_node = 'Omoku' AND to_node = 'Yenagoa' AND status <> 'existing';
UPDATE grid_edge SET geom = '[[6.27668,4.93277],[6.30526,4.98832],[6.54203,5.22697],[6.57206,5.25554],[6.65,5.3]]'::jsonb WHERE from_node = 'Yenagoa' AND to_node = 'Omoku' AND status <> 'existing';
-- 2nd circuit drawn red beside the existing Ajaokuta–Lokoja line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Ajaokuta', 'Lokoja', 39.08, 'proposed', '[[6.65489,7.472],[6.63,7.52643],[6.53587,7.86607],[6.63049,7.82263]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Birnin Kebbi–Kainji line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Birnin Kebbi', 'Kainji', 310.0, 'proposed', '[[4.1974,12.4534],[4.1653,12.33677],[4.56984,9.94043],[4.60875,9.85654]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Gombe–Damaturu line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Gombe', 'Damaturu', 181.71, 'proposed', '[[11.13828,10.31949],[11.18584,10.38532],[11.89641,11.61244],[11.92657,11.66475],[11.95977,11.74094]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Delta/Ughelli–Okpai line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Delta/Ughelli', 'Okpai', 75.59, 'proposed', '[[5.91418,5.54081],[5.96076,5.57553],[6.57549,5.71115]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Gwagwalada–Katampe line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Gwagwalada', 'Katampe', 46.88, 'proposed', '[[7.07275,8.97737],[7.47634,9.11481]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Lokoja–Gwagwalada line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Lokoja', 'Gwagwalada', 137.31, 'proposed', '[[6.63049,7.82263],[6.54507,7.86422],[6.56259,7.92463],[7.02142,8.94166],[7.07275,8.97737]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing Makeri (Jos)–Kaduna line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('Makeri (Jos)', 'Kaduna', 177.71, 'proposed', '[[8.84611,9.98751],[7.45372,10.62551],[7.43353,10.60271],[7.4123,10.59198]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;
-- 2nd circuit drawn red beside the existing New Haven–Ugwuaji line
INSERT INTO grid_edge (from_node, to_node, km, status, geom) VALUES ('New Haven', 'Ugwuaji', 6.34, 'proposed', '[[7.53796,6.45622],[7.52571,6.34528],[7.54678,6.37613],[7.55818,6.40284]]'::jsonb)
  ON CONFLICT (from_node, to_node, status) DO UPDATE SET geom = EXCLUDED.geom;


-- 5. Taps onto existing (blue) corridors: only the red stub is drawn.
--    Geometry = the drawn stub, then along to the substation the corridor serves.
UPDATE grid_edge SET geom = '[[6.151992,9.806547],[6.2782,9.40651],[4.821275,9.167714]]'::jsonb WHERE from_node = 'Zungeru' AND to_node = 'Jebba' AND status = 'proposed' AND geom IS NULL;
UPDATE grid_edge SET geom = '[[6.151992,9.806547],[6.48845,9.5643],[6.830475,9.972529]]'::jsonb WHERE from_node = 'Zungeru' AND to_node = 'Shiroro' AND status = 'proposed' AND geom IS NULL;
UPDATE grid_edge SET geom = '[[4.22252,7.7004],[4.21359,7.59385],[4.577733,7.800905]]'::jsonb WHERE from_node = 'New Ibadan' AND to_node = 'Osogbo' AND status = 'proposed' AND geom IS NULL;
UPDATE grid_edge SET geom = '[[4.22252,7.7004],[4.21359,7.59385],[3.856389,7.372086]]'::jsonb WHERE from_node = 'New Ibadan' AND to_node = 'Ayede (Ibadan)' AND status = 'proposed' AND geom IS NULL;

COMMIT;

-- Refresh stored routes (existing network unchanged, so routes won't move):
--   docker exec mapping-api node scripts/regenerate-routes.mjs
