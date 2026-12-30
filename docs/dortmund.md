# Dortmund garage catalog

Reviewed for [#737](https://github.com/NIPKaart/offstreet-parking/issues/737), 2026-12-30. Registered as `dortmund` for [daily catalog delivery](operations.md#catalog-only-registration). No observations or automatic approval. The example below runs locally without uploading.

```sh
uv run python -m examples.dortmund --output catalog.json --snapshot tests/fixtures/nrw/dortmund/20261230T010622Z.json
uv run python -m unittest tests.test_dortmund
```

Omit the snapshot for a fresh fetch. Use only [Stadt Dortmund via MOBIDROM](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkpltaeze-dortmund), [DL-DE-ZERO-2.0](https://www.govdata.de/dl-de/zero-2-0). The unusual [parkpltaeze-dortmund.json](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkpltaeze-dortmund.json) spelling is intentional. The [NRW bundle](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parken-nrw) has separate DL-DE-BY-2.0 terms and is comparison evidence only. No fallback or second import.

## Selection

Catalog v3, `de-dortmund-garages` / `reviewed-garages`, DE-NW, [AGS 05913000](https://www.statistikportal.de/de/gemeindeverzeichnis/05913000). The review window spans 7.45–7.48 E and 51.50–51.53 N. Keep WGS84 display points in longitude-first order. They do not prove entrance locations.

The [city portal](https://open-data.dortmund.de/explore/dataset/parkhauser/) lists [24 records](https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/parkhauser/records?limit=100) under DL-DE-ZERO-2.0. All 20 Parkhaus rows matched the distribution on the prefixed ID, name, exact coordinates, capacity, free count, open flag and timestamp. The four Park and Ride rows (553203, 553258, 553286 and 553319) belong to [#703](https://github.com/NIPKaart/offstreet-parking/issues/703). The separate municipal disabled-parking selection `de-dortmund` / `oeffentlich-all` is unchanged.

All 20 MOBIDROM sites have type `other`. Only [these reviewed identities](../app/adapters/germany/dortmund.py) map to garages. Each linked facility page independently supports the structure and public short-stay access. Hours can differ from the feed. Keep names as supplied.

| Full source ID | Facility evidence | Display point |
| --- | --- | --- |
| `parking-dortmund-101052` | [Friedensplatz](https://www.diag.eu/parken/friedensplatz/) | 7.467170, 51.510227 |
| `parking-dortmund-101054` | [Rathaus / Stadtgarten](https://www.dopark.de/tiefgarage-rathaus) | 7.463947, 51.511364 |
| `parking-dortmund-101057` | [Hansaplatz / Karstadt](https://www.dopark.de/tiefgarage-hansaplatz) | 7.464387, 51.513040 |
| `parking-dortmund-101063` | [Thier - Galerie](https://www.thiergalerie.de/service/anfahrt/parken/parken/) | 7.460323, 51.512690 |
| `parking-dortmund-101065` | [Bissenkamp](https://www.contipark.de/de/parken/dortmund/tiefgarage-bissenkamp/) | 7.464931, 51.515503 |
| `parking-dortmund-101067` | [Konzerthaus / Burgwall](https://www.dopark.de/tiefgarage-konzerthaus-burgwall) | 7.467940, 51.517082 |
| `parking-dortmund-101070` | [Freistuhl / Bibliothek](https://www.diag.eu/parken/freistuhl/) | 7.462340, 51.516010 |
| `parking-dortmund-101073` | [Doc](https://doc-do.de/parken/) | 7.458649, 51.515232 |
| `parking-dortmund-101075` | [Westentor](https://www.dopark.de/tiefgarage-westentor) | 7.456634, 51.515114 |
| `parking-dortmund-101090` | [Dietrich - Keuning - Haus](https://www.dopark.de/tiefgarage-bz-nord-d-keuning-haus) | 7.462009, 51.521210 |
| `parking-dortmund-101092` | [Hauptbahnhof](https://www.diag.eu/parken/hauptbahnhof/) | 7.457335, 51.516720 |
| `parking-dortmund-103824` | [Kuckelke](https://www.contipark.de/de/parken/dortmund/parkhaus-kuckelke/) | 7.469110, 51.516224 |
| `parking-dortmund-107380` | [Theater](https://www.dopark.de/tiefgarage-theater) | 7.461677, 51.511166 |

Only the 13 independently classified garage IDs are eligible. The [selection rules](sources.md#evidence-required-before-delivery) allow a changed name or in-bounds point to reach core. Review additional IDs against municipal evidence before extending this selection.

### Holds and overlap

- 101059 Kath. Centrum and 101061 Kolping Str. need separate operator confirmation of structure and public access. Keep 49249524 Alte Post / NH Hotel apart from the nearby station lot until entrances and any hotel restrictions are clear.
- 101099 Klinikum Dortmund and 107394 St.-Johannes-Hospital need evidence of general access beyond hospital users.
- 101088 [Dortmunder U](https://opg.parkinghq.com/parking_units/6499) lists tariffs alongside a reservation notice. Confirm transient access before inclusion.
- 101095 [CineStar](https://www.cinestar.de/kino-dortmund/info/anfahrt) has no connection to the guidance system. Check the relationship to APCOA 20236 on Steinstraße and general access independently. Its undated zero cannot establish occupancy.
- Prefer the municipal records for Kuckelke and Bissenkamp. Contipark lists both a garage and a separate surface lot at identical display coordinates near Kuckelke. Do not equate either with the other by proximity. Do not deliver a second Bissenkamp through the operator.

## Why occupancy is blocked

[Stadt Dortmund](https://open-data.dortmund.de/explore/dataset/parkhauser/) treats measurements older than ten minutes as a possible disruption. Compare the original site clock against each retrieval, never the publication clock.

| Dec 30 UTC, municipal / bundle retrieval | Municipal publication | Bundle publication | Older than ten minutes in each | Missing time in each |
| --- | --- | --- | ---: | ---: |
| 01:06:22 / 01:06:22 | 01:05:05 | 01:06:00 | 19 | 1 |
| 01:07:41 / 01:07:42 | 01:05:05 | 01:07:00 | 19 | 1 |
| 01:08:53 / 01:08:54 | 01:05:05 | 01:08:00 | 19 | 1 |
| 01:10:05 / 01:10:05 | 01:05:05 | 01:10:00 | 19 | 1 |
| 01:10:25 / 01:10:24 | 01:10:06 | 01:10:00 | 19 | 1 |

All 20 full IDs occurred once in both feeds (20 and 1,403 total rows). Every site field matched, including geometry, capacity, open flag, count and measurement time. No capacity, count or flag was missing. All 13 selected readings were stale. All 20 reported open around 02:06 CET, including Westentor outside its posted hours. The city portal itself marked 19 stale and CineStar disconnected.

The two publication clocks advance independently. A new bundle can retain old readings, and the municipal publication changed after about five minutes despite its quarterly metadata label. Different refresh cycles could explain the Dec 29 result (18 recent in the bundle versus zero locally), but these checks did not reproduce that gap or establish its cause. Before enabling observations, capture synchronized daytime and closing-time samples from all three endpoints across multiple municipal refreshes. Verify changing site clocks, valid counts and reliable opening flags. Request publisher clarification if divergence persists. No assignment or general count establishes accessible availability.
