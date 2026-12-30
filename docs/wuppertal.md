# Wuppertal garage review

For [#736](https://github.com/NIPKaart/offstreet-parking/issues/736) use only [Stadt Wuppertal via MOBIDROM](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-wuppertal), [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0). The [municipal JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-wuppertal.json) supplies both streams. No fallback, automatic registration or upload. [AGS 05124000](https://www.statistikportal.de/de/gemeindeverzeichnis/05124000), DE-NW. The review window spans 7.13–7.21 E and 51.25–51.28 N. These display points identify facilities, not entrances or individual bays.

## Selection

Every row says `carPark`, even `3[Wegnerstraße - Onstreet]`. The five garages below have visitor parking evidence and dated general counts. Prices or visitor directions establish intended use, not current opening. Confirm the secondary listing for St. Josef before activation.

| Source ID | Longitude, latitude | Visitor evidence | General capacity in feed |
| --- | --- | --- | ---: |
| 4[PH Alter Markt] | 7.19601, 51.27008 | [Contipark garage, hourly tariff](https://www.contipark.de/de/parken/wuppertal/parkhaus-alter-markt/) | 200 |
| 18[City Arkaden] | 7.14932, 51.25700 | [Shopping centre visitor garage](https://www.city-arkaden-wuppertal.de/service/anfahrt-parken/parken/) | 650 |
| 27[Johannisberg] | 7.14518, 51.25399 | [Contipark underground garage, hourly tariff](https://www.contipark.de/de/parken/wuppertal/tiefgarage-johannisberg/) | 338 |
| 34[St. Josef] | 7.14262, 51.25903 | [Bergstraße hospital garage, visitor tariff](https://www.parkinglist.de/parkplatz/wuppertal/parkhaus-bergstrasse-sankt-josef-krankenhaus-wuppertal-2771) | 180 |
| 35[Hofaue City] | 7.15118, 51.25700 | [Contipark garage, hourly tariff](https://www.contipark.de/de/parken/wuppertal/parkhaus-hofaue-city/) | 343 |

The [reviewed list](../app/adapters/germany/wuppertal.py) pins all 61 original IDs, including 56 exclusions. Of those, 35 lacked general counts, one had zero capacity and a count, and 20 lacked sufficient evidence here for inclusion as distinct public garages. For example, [Kleine Klotzbahn](https://www.bb-parkhaus.de/index.php/staedte/wuppertal/parkplatz-kleine-klotzbahn) is listed as a surface lot by the operator. Other types and unclear sites stay out. Reject either stream on any roster change, duplicate, or changed selected name, type or out-of-window point. A full roster proves completeness only for this fixed selection.

## Comparison on 29 December 2026 UTC

Compare by the **entire** ID with the [regional bundle](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parken-nrw.json). The six municipal retrievals at 23:41:44, 23:43:18, 23:44:32, 23:44:50, 23:45:21 and 23:45:41 each matched 61 of 1,403 IDs. Locations, capacities, opening flags and assignments agreed throughout. The first five pairs agreed on all fields. In the last pair the municipality had advanced 26 site clocks and five general counts ahead of the bundle. Repeated downloads can return the same publication.

Each time 26 sites had general counts (15 open, 11 closed), all dated within ten minutes of retrieval. Seven sites reported zero capacity including the counted Sparkasse (22). The other 35 sites had neither count nor opening flag and all 35 timestamps exceeded ten minutes. All five selected garages were explicitly closed during this sample. Preserve closure even when the source reports positive counts. Core controls freshness and public display. Check an open interval and clock progression before activation.

For [#738](https://github.com/NIPKaart/offstreet-parking/issues/738), hold the Contipark candidates Alter Markt, Johannisberg and Hofaue City. Their display points are roughly 33, 22 and 44 m from the municipal points and capacities differ. Check entrances before deciding identity. Never sum counts or register both representations.

## Assignments are excluded

For [#705](https://github.com/NIPKaart/offstreet-parking/issues/705), each site has one `assignedFor` entry for `user=disabled` with `typeOfAssignment=allowedFor`. Its nested `availableSpaces` stayed unchanged (17 positive, 44 zero). Hofaue City's general count moved from 233 to 234 while closed. The nested value stayed at four, whereas Contipark lists three accessible bays. Open Stadthalle (32) and closed Stadthalle/Hotel (33) both reported zero general and two assigned. Am Kasinogarten (19) had zero capacity, no general count and four assigned. No assignment has its own measurement time.

Neither capacity, live availability nor the meaning of zero can be established from this sample. Do not copy assignments to catalog, counts or accessibility claims. Before any separate accessible-space observation, obtain publisher confirmation of scope, zero and missing values, status and clock semantics. Core would need a distinct scoped measurement with source identity, original time and independent freshness and closure rules.

## Reproduce locally

Run from the repository root with the locked client. Use a fresh directory per run.

```bash
uv sync --locked
uv run python -m examples.wuppertal --directory /tmp/wup-first --snapshot tests/fixtures/nrw/wuppertal/20261229T234144Z.json
uv run python -m examples.wuppertal --directory /tmp/wup-next --snapshot tests/fixtures/nrw/wuppertal/20261229T234541Z.json
uv run python -m examples.wuppertal --directory /tmp/wup-live
```

Each run produces local v3 catalog and observation files for `de-wuppertal-garages` / `reviewed-garages` from one response. Replays use the UTC retrieval time in the filename and fresh delivery UUIDs. Keep these out of the scheduler pending isolated core acceptance and review of overlap and polling limits.
