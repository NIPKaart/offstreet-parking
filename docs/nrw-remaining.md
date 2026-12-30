# NRW parking distribution review

On 30 December 2026 we fetched the complete JSON publications at 01:26, 01:27 and 01:28 UTC. For each linked dataset slug request `https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/{slug}.json` once per sample. Compare the entire parkingSite list before indexing IDs. Individual feeds repeated the same site data. This short interval cannot establish a refresh schedule.

[Parken NRW](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parken-nrw) (NRW.Mobidrom GmbH, [DL-DE-BY 2.0](https://www.govdata.de/dl-de/by-2-0)) contained 1,403 distinct IDs at 01:25 UTC. All Bielefeld, Herne, GOLDBECK and APAG IDs matched exact display points in this bundle. Only Bielefeld had differing rows among these four. Use the individual terms below. No automatic fallback, live observations, registration or claim of citywide coverage.

We screened display points against 396 municipal polygons from [GeoBasis-DE / BKG, VG250](https://sgx.geodatenzentrum.de/wfs_vg250?service=WFS&version=2.0.0&request=GetFeature&typeNames=vg250:vg250_gem&srsName=EPSG:4326&outputFormat=json&CQL_FILTER=ags%20LIKE%20%2705%25%27). Generalised boundaries flag cases for review. They cannot establish entrances or settle boundary disputes.

## Bielefeld

[Stadt Bielefeld](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-bielefeld) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the city, link the distribution and licence, and identify selection and normalisation by NIPKaart.

All 853 unique points fall in Bielefeld. All are typed other. 466 have capacity. The 3 December publication has 21 counts and opening flags without site times. The bundle dates those rows independently (01:20 UTC in sample one). Bahnhofsviertel 1 shows 658 versus 237 free. Never attach a bundle clock to the municipal count. Access remains unverified for the other 832 records.

The [city parking directory](https://www.bielefeld.de/parken) lists the 21 facilities with hours and tariffs. Hold the Hbf, Zentrum and Große-Kurfürsten-Straße lots, mixed CineStar garage/deck and Ritterstraße (456 spaces versus 283 in the directory). The following fixed selection goes to [#752](https://github.com/NIPKaart/offstreet-parking/issues/752) for a local catalog. Never select by presence of a count. Keep access restrictions in names. Check Stadthalle and Willy-Brandt-Platz against GOLDBECK Alte Post and H1 (about 77 and 79 m apart). The nearest of nine separate P+R points is over 2 km from the 21. Municipal disabled bays remain independent.

| Source ID | Facility |
| --- | --- |
| parking-parking-spaces-bielefeld-8529865201903 | Tiefgarage Altstadt-Carré |
| parking-parking-spaces-bielefeld-8535615202930 | Parkhaus Stadthalle |
| parking-parking-spaces-bielefeld-8532295203015 | Parkhaus Bahnhofsviertel 1 |
| parking-parking-spaces-bielefeld-8535715201750 | Parkhaus Ankergärten |
| parking-parking-spaces-bielefeld-8536835202623 | Tiefgarage Willy-Brandt-Platz |
| parking-parking-spaces-bielefeld-8531145201895 | Tiefgarage Welle |
| parking-parking-spaces-bielefeld-8528655202811 | Parkhaus Am Hauptbahnhof |
| parking-parking-spaces-bielefeld-8533355202198 | Parkhaus Am Jahnplatz |
| parking-parking-spaces-bielefeld-8529185202391 | Parkhaus Karstadt |
| parking-parking-spaces-bielefeld-8534085202464 | Parkhaus Centrum |
| parking-parking-spaces-bielefeld-8527735202315 | Parkhaus Am Zwinger |
| parking-parking-spaces-bielefeld-8536135202204 | Tiefgarage Neues Rathaus |
| parking-parking-spaces-bielefeld-8538245202421 | Tiefgarage Kesselbrink |
| parking-parking-spaces-bielefeld-8533465202597 | Parkhaus LOOM |
| parking-parking-spaces-bielefeld-8535805202021 | Tiefgarage Am Theater |
| parking-parking-spaces-bielefeld-8529955202620 | Tiefgarage Marktpassage (nicht für gasbetriebene Fahrzeuge!) |

## Herne

[Stadt Herne](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-herne) · [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0). The [30 December fixture](../tests/fixtures/nrw/herne/20261230T044506Z.json) contains the full 7 December publication (final newline added). Removing only `parking-herne-` matches 60 unique IDs and names to [municipal](https://opendata.ruhr/dataset/offentliche-parkmoglichkeiten) `gml_id` and `anzeigename`. Of these, 53 are surface lots. All seven `Parkhaus` points agree within 6 cm after projection to EPSG:25832. The five P+R sites are separate.

The [adapter](../app/adapters/germany/herne.py) preserves municipal names and display points. We checked access against [NRW orthophotos](https://www.wms.nrw.de/geobasis/wms_nw_dop?SERVICE=WMS&REQUEST=GetCapabilities) and [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). No entrance coordinates, tariffs, capacity, observations or NRW bundle records are imported.

- .1 Museumsstraße is [Am Kino](https://www.q-park.de/de-de/staedte/herne/am-kino/), Museumsstraße 2, open 24/7.
- .2 lies inside the [WEZ garage](https://www.openstreetmap.org/way/259049949). [Mondpalast](https://www.mondpalast.com/ihr-besuch) directs theatre visitors there via Stöckstraße and warns of closing times. No separate underground entry.
- .3 Von-der-Heydt-Straße lies on [Neue Höfe](https://www.openstreetmap.org/relation/1640131). The [driveway](https://www.openstreetmap.org/way/362025382) connects Poststraße to the garage at [Poststraße 22](https://herne.evopark.de/) where short-stay drivers can enter until 22:00 and leave at any time. Do not duplicate Am Verweilplatz.
- .4 lies on the [City-Center roof deck](https://www.openstreetmap.org/way/252489064). [Directions](https://anwaelte-herne.de/kontakt.html) confirm the [up ramp](https://www.openstreetmap.org/way/252489071) from Museumsstraße. [Day visitors](https://www.citycenterherne.de/anreise/) use the deck only.

[Access review](https://github.com/NIPKaart/offstreet-parking/issues/753) excludes customer parking at Parkhaus am Museum (.5) and EvK (.6). The Kulturzentrum ramp (.54) is distinct from the surface lot (.15), but general access outside venue hours remains unconfirmed.

## Operators on hold

- [GOLDBECK Parking Services GmbH](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-goldbeck) (DL-DE-ZERO 2.0). 49 distinct other IDs with site times, only 12 capacities and counts. Readings remained at 29 December 08:35 UTC. Nine FMO points fall in Greven. Of 49 points, 48 fall in NRW. Ibbenbüren Rathaus (parking-goldbeck-1511, Klosterstr. 24) plots near Berlin at 13.376935 E, 52.516181 N. Require a publisher correction, facility classification and municipal overlap checks.
- [APAG via NRW.Mobidrom GmbH](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-apag) ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). Seven distinct carPark IDs with capacity and free counts dated 22 September to 10 November 2026. Six points in Aachen and Rhein-Maas Klinikum P5 in Würselen. Linked operator paths say Parkplatz. Check actual structures, hospital restrictions and access before scoping a catalog.

## Municipal exceptions on hold

[Stadt Bergkamen](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-bergkamen) (DL-DE-ZERO 2.0) repeatedly returned HTTP 200 without sites or publication time. The BY bundle has 15 points inside Bergkamen under parking-garages-bergkamen-. The [city](https://www.bergkamen.de/rat-verwaltung-finanzen-stadtinfos/anliegen-von-a-z/anliegen-lebenslagen-o-s/parken/) links an [old parking plan](https://www.bergkamen.de/files/bk/pdf/planung-tiefbau-umwelt/01-Parkhaueser.pdf) dated 26 November 2001. We found labels P1–11 only. Require a current mapping before use.

- P1 Haldenweg, P2 Fritz-Steinh.-Str., P3 Landwehrstraße, P4 Ärztehaus, P5 Rathauscenter, P6 Am Wiehagen, P7 Werner Straße, P8 Alb.-Einstein-Straße, P9 Karl-Liebknecht-Str., P10 Lessingstraße, P11 Justus-Liebig-Str.
- Unconfirmed P12 Beversee, P13 Hafenweg, P14 Halde Bergkamen, P15 Halde Großes Holz.
- Only P5 is carPark. P6 is onStreet. The remaining 13 are offStreetParkingGround. A common prefix does not classify the records.

[Stadt Bottrop](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parking-bottrop) (DL-DE-ZERO 2.0) repeated [all 33 saved rows](../tests/fixtures/nrw/bottrop/20261229T144844Z.json), absent from the bundle. Compare NUMMER and ANZAHL_STE in the [city dataset](https://opendata.ruhr/dataset/parkmoglichkeiten-in-der-innenstadt-bottrop), [18 points](https://gis.bottrop.de/arcgis/rest/services/Themenkarten/Parkplaetze/MapServer/4) and [15 polygons](https://gis.bottrop.de/arcgis/rest/services/Themenkarten/Parkplaetze/MapServer/5). Fourteen of 18 IDs span layers. Number 11 has one point (71) and two polygons (45 and 71). Number 12 varies by weekend. Multiple representations do not establish entrances or independent facilities. Preserve all rows and request stable facility keys and capacity semantics before delivery. Never sum, deduplicate or infer removals from these publications.
