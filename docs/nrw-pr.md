# NRW park and ride

## Local Dortmund catalog

Use only Stadt Dortmund, [Park+Ride Dortmund](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-dortmund), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/pr-dortmund.json), [DL-DE-ZERO-2.0](https://www.govdata.de/dl-de/zero-2-0). The export credits the city and records selection and normalisation. No scheduler entry, upload or observation job.

```sh
uv run python -m examples.dortmund_pr --snapshot tests/fixtures/nrw/dortmund-pr/20261230T012602Z.json --output /tmp/dortmund-pr.json
```

Omit the snapshot argument for a fresh local request. The [city dataset](https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/parkhauser/records?limit=100) classifies these four IDs and points as Park and Ride, while MOBIDROM says other. The [municipal directory](https://www.dortmund.de/themen/mobilitaet-und-verkehr/auto/parken/p-r-anlagen/) lists 36 facilities including these four. Check site-specific charges and restrictions separately.

| Municipal ID after park-and-ride-dortmund- | Facility | Capacity | Nearby VRR suffix | Approx. distance |
| --- | --- | ---: | --- | ---: |
| 553258 | Westfalenpark | 190 | 1351 | 53 m |
| 553319 | Hafen | 220 | 1271 | 19 m |
| 553203 | Schulte-Rödding | 289 | 1281 | 34 m |
| 553286 | Hauptfriedhof | 324 | 1306 | 4 m |

The v3 catalog keeps full IDs, names, park_and_ride type and longitude-first display points under de-dortmund-pr / pr-all (Dortmund, AGS 05913000). A complete response means all four reviewed identities. A changed roster, name, type, city or point requires review. Keep VRR counterparts out and leave the [13 garages](dortmund.md) separate.

Capacity is comparison evidence only. No entrance, accessible vacancy or opening status is inferred. At 01:26 UTC the four site times were 23:57–23:59 UTC the previous day. The bundle supplied different, untimed counts (Hafen 48 versus 209). Neither distribution supports live readings here. Ignore assignments for occupancy.

## Distribution comparison

Three full JSON requests per distribution on 30 December 2026 around 01:26, 01:27 and 01:28 UTC. Follow each linked catalog's JSON resource. Compare IDs and display points before assessing proximity across different IDs. Distances use approximately 69 km per longitude degree and 111 km per latitude degree. Screen points against [GeoBasis-DE / BKG VG250](https://sgx.geodatenzentrum.de/wfs_vg250?service=WFS&version=2.0.0&request=GetFeature&typeNames=vg250:vg250_gem&srsName=EPSG:4326&outputFormat=json&CQL_FILTER=ags%20LIKE%20%2705%25%27). Generalised boundaries and nearby points are review signals only.

- [NRW bundle](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/gebndelte-daten-parkride-nrw), NRW.Mobidrom GmbH, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Published 1 December at 10:00 UTC. 312 unique IDs, 71 capacities, 22 untimed counts. Only seven Bottrop rows have site times. All 242 VRR rows and 59 non-Dortmund rows from nonempty municipal feeds matched exactly. Four Dortmund IDs match with different readings. Seven further Bottrop rows complete the total.
- [VRR](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkride-vrr), NRW.Mobidrom GmbH, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 242 unique IDs, 18 capacities and 18 untimed counts. Against the [original](https://opendata.ruhr/dataset/park_vrr) [May 2025 CSV](https://www.opendata-oepnv.de/dataset/b5615e49-d49a-41a6-9f24-a3514f1945f0/resource/d3109bdb-4e22-4077-9b4d-c9a8ac461c86/download/pr-05-2025.csv), 220 coordinates match, 18 were blank and four differ (221, 611, 1106, 1191). Quarantine Landwehr 32761 outside NRW and the four suspicious Bottrop points below.

Neither regional source is a fallback. Before any further pilot, prefer the individual city distribution after checking physical identity, permissions and local access. Keep its own terms. All municipal feeds below use DL-DE-ZERO 2.0 except Bielefeld (CC BY 4.0). No nonempty municipal feed below provides free counts.

| Municipality | IDs / capacities | Decision |
| --- | --- | --- |
| [Bielefeld](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-bielefeld) | 9 / 9 | Compare Babenhausen Süd, Schildesche, Sieker and Brackwede with general parking points within 100 m before selection. |
| [Herne](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-herne) | 5 / 0 | Reserve municipal suffixes .55–59. Herner Straße and Heinz-Rühmann-Platz both approach VRR 631. Check 1311 and 626 separately. |
| [Oberhausen](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-oberhausen) | 5 / 0 | Check Sterkrade, Holten and Hauptbahnhof against VRR 821, 831 and 826, within 133 m. |
| [Köln](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-koeln) | 24 / 24 | 22 inside Köln. Check 14 Weiden West (Frechen) and 321 Bensberg (Bergisch Gladbach). Keep Stadion P2 separate from LANXESS Arena in [#735](https://github.com/NIPKaart/offstreet-parking/issues/735). |
| [Münster](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkride-muenster) | 16 / 16 | Reserve for [#97](https://github.com/NIPKaart/offstreet-parking/issues/97). Compare Hauptbahnhof 775 and 763 (416 and 339 spaces) to garage entrances before deciding identity. No VRR point within 26 km. |
| [Bonn](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-bonn) | empty | No identifiable bundle selection. The [city confirms Pützchens Wiesen](https://www.bonn.de/pressemitteilungen/september-2026/p-r-flaeche-auf-den-puetzchens-wiesen-steht-wieder-zur-verfuegung.php). Coverage unknown. |
| [Bottrop](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-bottrop) | empty | Await corrected publication. Preserve all candidates below. |

[Düsseldorf general parking](https://github.com/NIPKaart/offstreet-parking/issues/734) has 22 candidates beyond its garage selection (19 P+R labels plus 58, 63 and 65). Nineteen have a VRR neighbour within 400 m. IDs 59, 73 and 102 do not. Wittlaer Nord and Süd both approach 32781. Review 58 Hilden, 63 Erkrath, 65 Ratingen and 69 Meerbusch outside Düsseldorf separately. Do not double-deliver or merge by proximity.

## Bottrop cross-check

The [city source](https://opendata.ruhr/dataset/park-ride-standorte-bottrop) and [municipal layer 8](https://gis.bottrop.de/arcgis/rest/services/Themenkarten/Parkplaetze/MapServer/8) support seven city points. Request all features in EPSG:4326 and compare OBJECTID to the bundle's park-and-ride-bottrop- suffix. All seven match to six decimals. VRR candidates below preserve the original latitude and longitude columns. The apparent reversals are already in the CSV.

| City | VRR | Latitude | Longitude | Approx. separation |
| --- | --- | ---: | ---: | --- |
| 1 | 266 | 51.509157 | 6.935740 | 187 m |
| 2 | 1201 | 6.936064 | 51.504094 | suspect axes |
| 3 | 271 | 51.615736 | 6.971344 | 12 m |
| 4 | 1196 | 6.915894 | 51.554127 | suspect axes |
| 5 | 1206 | 6.932888 | 51.627848 | suspect axes |
| 6 | 1211 | 6.934873 | 51.606521 | suspect axes |
| 7 | 261 | 51.536504 | 6.968389 | 5 m |

Do not swap axes or count these as fourteen facilities. Require publisher confirmation of disputed positions and entrances. Empty Bonn and Bottrop responses cannot authorise removal.
