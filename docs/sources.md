# Sources

Use `uv run offstreet list --json` for the current [registry](../app/datasets.py) by dataset and stream. Run `uv run offstreet info de-bielefeld-garages` with the relevant dataset code for the selection, publisher, source URL, licence, terms and attribution. See [Operations](operations.md#delivery-status) for evidence of delivery.

The reviews below document source decisions at the time of research. A complete feed does not establish municipal coverage.

- [Amsterdam](#amsterdam), [Hamburg](#hamburg), [Gent](#gent), [Brussels](#brussels) and [Liège](#liège)
- [Münster](#münster)
- [NRW comparison](nrw-parking.md) and [distribution decisions](#nrw-distribution-decisions)
- [Dortmund garages](dortmund.md), [Dortmund P+R](nrw-pr.md), [Köln garages](koeln.md), [operators including Contipark](operators.md), [Bielefeld](bielefeld.md), [Düsseldorf](duesseldorf.md) and [Wuppertal](wuppertal.md)

## Amsterdam

`odp-amsterdam` retrieves the complete feed with `all_garages(vehicle="car")` without pagination. On 2026-09-28 observation age ranged from 17 seconds to 5 minutes (median about 40 seconds).

The selection includes car garages and P+R, with general short-stay counts only. Long-stay counts are excluded. Capacity `0` can be a source placeholder for unknown capacity; see the [format rules](formats.md#rules).

## Hamburg

**Rejected for both streams** under [#800](https://github.com/NIPKaart/offstreet-parking/issues/800). Reassess only with evidence resolving the Langenhorn counts and showing reliable, fresh observations. The adapter and offline tests remain available.

The [Hamburg P+R API](https://api.hamburg.de/datasets/v1/p_und_r) remains the registered source. Only on HTTP 503 does `hamburg` restart the same selection via the [municipal WFS](https://geodienste.hamburg.de/HH_WFS_P_und_R?SERVICE=WFS&REQUEST=GetCapabilities) (`de.hh.up:p_und_r`). Each call starts with the API. Credit Freie und Hansestadt Hamburg/BVM under [DL-DE-BY 2.0](https://suche.transparenz.hamburg.de/dataset/park-ride-anlagen-hamburg32). Keep `de-ags` / `02000000`, `DE-HH` and the complete P+R selection.

On 2026-12-30 the WFS hits count and WGS84 GeoJSON download agreed on 37 facilities. The October catalog had 38, including a second Hochkamp point at 9.842514 E, 53.560717 N. Review its absence separately. Do not infer closure. Keep each complete WFS feature ID as supplied. IDs rotate, so core reconciles facility identity across revisions.

Hamburg supplies nullable general capacity/free counts and local Berlin measurement times. Missing, ambiguous DST or invalid source times stay unknown; older readings remain old when fetched again. Counts do not imply accessible-space availability. There is no verified source-wide revision or guarantee that every reading updates each cycle. The [official metadata](https://metaver.de/trefferanzeige?docuuid=60D2A087-811B-4D55-9179-5F916DC5287F) describes a five-minute update cycle. The two-minute observation poll is an operator default, not a guarantee about each site's measurement cadence. Core retains its ten-minute freshness threshold on the original observation time; old or undated counts are never made current by fetching again.

### Identity reconciliation in core

Hamburg catalogs retain original source IDs and use the existing catalog contract. Observations use `nipkaart-offstreet-observations-3` with `identity_records`: catalog-format name, source name, facility type and point claims obtained from the same `park_and_ride_collection()` call as the occupancy records. The same ID set must occur in both lists. No second fetch is used to infer an association between independently refreshed IDs.

Core owns fixed facility IDs, matching, ambiguity review and publication. The collector never decides that nearby records are the same physical facility and never invents UUIDs for them. New or uncertain records remain catalog-review work; live observations cannot create or publish facilities. See the authoritative [core integration contract](https://github.com/NIPKaart/core/blob/main/docs/development/integration-contracts.md) for consumer matching policy.

Existing pending bytes remain immutable and are retried unchanged. Deploy the compatible core consumer before the version-3 producer; production activation remains core#1303.


## Gent

`odp_gent.parking_collection()` verifies pagination by count and ID. Core must support `parking_lot` in validation and storage before delivery.

Checked on **2026-10-13**. The [official live dataset](https://data.stad.gent/explore/dataset/bezetting-parkeergarages-real-time/information/) and [metadata API](https://data.stad.gent/api/explore/v2.1/catalog/datasets/bezetting-parkeergarages-real-time) identify Mobiliteitsbedrijf Gent as publisher and permit [Modellicentie Gratis Hergebruik](https://www.vlaanderen.be/digitaal-vlaanderen/onze-diensten-en-platformen/open-data/voorwaarden-voor-het-hergebruik-van-overheidsinformatie/modellicentie-gratis-hergebruik). Attribution names the publisher, dataset, licence and NIPKaart normalization. `source.licence` is null because the named model licence has no verified identifier compatible with core's licence-code field; the full terms URL and original licence name remain in attribution. This is established reuse evidence, not a claim that the data has no licence.

The full [source response](https://data.stad.gent/api/records/1.0/search/?dataset=bezetting-parkeergarages-real-time&rows=100&sort=id) reported 14 records. Pagination uses `nhits`, ordered original IDs, page lengths and unique-ID checks; exceeding the safety ceiling fails instead of silently truncating. Both streams map all 14: 10 garages, 2 P+R and 2 parking lots. This is complete coverage of this feed, not of all parking in Gent: the separate [locations dataset](https://data.stad.gent/explore/dataset/locaties-openbare-parkings-gent/information/) contained 36 records. The former `real-time-bezetting-pr-gent` endpoint returned 404 and is not used.

Identity is the original `fields.id` facility URL, not the changing portal `recordid`, name or coordinate. Two repeated complete reads retained all 14 original IDs while all measurement times advanced. This establishes observed continuity, not an operator guarantee against future ID changes. Catalog and observations use the same original facility IDs and selection; no live refresh creates, removes or publishes a facility. Gent uses `be-ins` / `44021` (also present in source metadata `be_80_44021`), province `BE-VOV`; core already supports this code scheme.

### Facility types

The feed's `offStreetParkingGround` label is not reliable enough to equate every row with a surface parking lot. Use the [city’s P+R directory](https://stad.gent/nl/mobiliteit-openbare-werken/parkeren/park-and-ride-pr) to recognise municipal facility IDs under `park-and-ride-pr/pr-…` in the live feed. The Loop matches this path. Ledeberg uses a regular parking URL and still needs an explicit override. No additional HTTP request is needed.

| Facility | Delivered type | Evidence |
| --- | --- | --- |
| Dok noord | `garage` | Official feed description: underground garage; [municipal operator reference](https://stad.gent/en/opening-hours-addresses/parking-dok-noord). |
| Tolhuis | `garage` | [Gent municipal page](https://stad.gent/nl/mobiliteit-openbare-werken/parkeren/parkings-gent/parking-tolhuis): underground public parking, Tolhuislaan 77–79 / entrance Berouw 55. This is not the Tolhuis parking in Antwerp. |
| Getouw | `garage` | [Municipal facilities table](https://stad.gent/nl/mobiliteit-openbare-werken/parkeren/parkings-gent/parking-het-getouw): above-ground garage. |
| Ledeberg | `park_and_ride` | [Municipal page](https://stad.gent/nl/mobiliteit-openbare-werken/parkeren/parkings-gent/parking-ledeberg): garage with explicitly described P+R use. |
| P+R The Loop | `park_and_ride` | [Municipal P+R description](https://stad.gent/nl/mobiliteit-openbare-werken/parkeren/park-and-ride-pr/pr-loop). |
| The Loop | `parking_lot` | [Municipal page](https://stad.gent/nl/loop/mobiliteit-loop): public parking grounds B/C; a separate source ID from P+R The Loop. |
| B-Park Dampoort | `parking_lot` | [NMBS public parking](https://www.belgiantrain.be/nl/station-information/car-or-bike-at-station/b-parking/my-b-parking/gent-dampoort); source type `offStreetParkingGround`. |

Other source `carPark` rows map to `garage`; other `offStreetParkingGround` rows map to `parking_lot`. Unknown source types fail the delivery. Overrides select facility type only and never replace the original identity or name.

### Observations and limits

`lastupdate` is the original timezone-aware measurement time, converted to UTC. Portal processing and fetch times do not replace it. The metadata advertises updates every three minutes; repeated reads on this date showed advances of 1–74 seconds in individual source times, with reading ages around four minutes. The two-minute poll reuses the existing cadence and does not promise that each facility updates on each poll. Core's ten-minute freshness threshold remains unchanged.

`totalcapacity` is theoretical general capacity and explicitly includes reserved/accessibility spaces; `availablecapacity` is the reported general free count. Neither proves accessible availability. `temporaryclosed=true` or `isopennow=false` maps to `closed` without rewriting counts. Otherwise known counts map to `counting`, or an explicit open flag to `open`. Unknown counts remain null; zero remains zero. `source_state=ok` means a successfully retrieved and decoded source record, not verified sensor health; the source has no separate sensor-health guarantee. Failed retrieval delivers nothing. Missing/invalid/undated source times stay unknown, and core does not replace newer dated measurements with them.

The collector pins the published [odp-gent v1.0.0](https://github.com/klaasnicolaas/python-odp-gent/releases/tag/v1.0.0) in both dependency files; no Git dependency is required. Deploy the compatible core `parking_lot` consumer/migration first. Real local exports and the isolated core acceptance test are evidence of contract behavior; live R2 uptake, administrator approval/publication in the target environment and production activation under core#1303 remain separate gates.

## Selection by name

Brussels and Liège fetch the full feed, then compare candidate names with `GARAGES` and `EXCLUDED` before filtering. Keep one exclusion per source row, including repeated names. Check collector logs or run `offstreet validate DATASET` for added and missing names. Unreviewed names stay out. A missing or ambiguous selected name stops that delivery and triggers the normal retry. Verify changes with the publisher before updating the lists. A simultaneous addition and removal does not prove a rename.

## Brussels

On 2026-12-30 the [City of Brussels and mobilite.brussels](https://opendata.brussels.be/explore/assets/bruxelles_parkings_publics/) published 28 paid parking locations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [adapter](../app/adapters/belgium/brussel.py) selects 22 reviewed garages. Public access evidence includes [Interparking](https://www.interparking.be/en/parkings/brussels/city-2/), [Q-Park](https://www.q-park.be/nl-be/parkeren/brussel/pacheco/), [Indigo](https://www.indigoneo.be/en/parkings/14915/parking-up-site), [Rouppe](https://www.parkme.com/lot/143227/rouppe-fontainas-brussels-belgium) and the [Warwick non-guest tariff](https://www.warwickhotels.com/nl/warwick-brussels/contact-en-locatie).

The [Eurostat LAU 2024](https://gisco-services.ec.europa.eu/distribution/v2/lau/geojson/LAU_RG_01M_2024_4326.geojson) boundary screen for BE_21004 placed CCN, Vleurgat and Porte de Hal - Parvis outside the city and Rogier on the margin. Hold these four for address review. Exclude P+R Heysel and Passage 44 (current public access unconfirmed). Keep display points separate from entrances.

`ODPBrussel.all_garages()` checks the full feed against `nhits` and rejects duplicate IDs. All ten portal IDs in the [2024 sample](https://github.com/klaasnicolaas/python-brussel/blob/ee615e5f22bf22fe9f85cc2ed9b1306695c5a8d3/tests/fixtures/garages.json) changed by December 2026. French names select the reviewed set. Preserve each current `recordid` for core identity reconciliation and display the Dutch name where available. Round WGS84 points to core's seven decimal places. The nine overlapping garages in the 2024 sample moved by less than a millimetre between projections. No capacity, availability or portal update times are delivered.

## Liège

Schedules starting with `sur abonnement` or `sur réservation` exclude ten offers as of 2026-12-30. These need no individual exclusions. If the restriction disappears, the name enters the usual review. If a selected garage gains a restriction, stop delivery for review. Other opening hours alone cannot establish public access or distinguish a garage from a surface lot.

Checked on 2026-12-30. [Ville de Liège](https://opendata.liege.be/api/explore/v2.1/catalog/datasets/parkings-voitures-hors-voirie) publishes 35 offstreet locations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The newest record-level `last_modified` was 2026-10-16. The daily catalog contains no observations. All selected points are within [Eurostat LAU 2024](https://gisco-services.ec.europa.eu/distribution/v2/lau/) BE_62063.

The [adapter](../app/adapters/belgium/liege.py) selects 12 public garages by exact source name. Evidence comes from [Effia](https://parking.effia.be/villes/liege) (five garages), [Cité](https://www.interparking.be/fr/parkings/liege/cite/), [Saint-Georges](https://www.interparking.be/fr/parkings/liege/saint-georges/), [Aquarium](https://www.illico-park.be/parkings/aquarium/), [Neujean](https://www.indigoneo.be/fr/parkings/26716/parking-neujean), [Central Park](https://parkingcentral-park.be/), [Saint-Paul](https://www.parkingstpaul.be/) and [Anneau d'Or](https://parkinganneaudor.be/). Exclude [P+R including Guillemins](https://www.liege.be/mes-services/mobilite/se-stationner/parkings-relais-p-r), subscription or reservation sites and unverified locations. The city lists two Sauvenière entries.

`ODPLiege.all_garages()` checks the [full response](https://opendata.liege.be/api/records/1.0/search/?dataset=parkings-voitures-hors-voirie&rows=100) against `nhits` and requires unique municipal IDs. All five selected names also found in the [older sample](https://github.com/klaasnicolaas/python-liege/blob/e861a0e48ec2345a565823532112f7f8faa56e5e/tests/fixtures/garages.json) have different IDs today. Export the current `gid` unchanged as text. Core reviews identity changes.

## Münster

Checked 2026-12-30. [Stadt Münster](https://opendata.stadt-muenster.de/dataset/parkleitsystem-parkhausbelegung-aktuell) lists the [municipal dashboard](https://www.stadt-muenster.de/rathaus/smartes-muenster/parkleitsystem) and the [XML feed](https://www.stadt-muenster.de/ms/tiefbauamt/pls/PLS-INet.xml) under [DL-DE-BY 2.0](https://www.govdata.de/dl-de/by-2-0). The [dashboard map](https://www.arcgis.com/sharing/rest/content/items/71d42c241c62461392e583df5ac6559d/data?f=json) uses the [parking layer](https://portal66.stadt-muenster.de/ags/rest/services/66_PLS/PLS/FeatureServer/0). Attribution follows the city dataset. The layer itself has no separate licence statement. The old GeoJSON endpoint returned 404.

The [adapter](../app/adapters/germany/muenster.py) uses one complete WGS84 query through `StadtMuenster.garages()`. The package rejects transfer-limit flags, empty results and duplicate OBJECTIDs. All 19 points were inside [Eurostat LAU 2024](https://gisco-services.ec.europa.eu/distribution/v2/lau/) DE_05515000. Keep the 12 Parkhaus records after excluding six Parkplatz records and the mixed PP Hafenmarkt entry. The latter reported 234 free out of 103 while XML separately listed a garage and a lot. Never join these by name. OBJECTIDs matched across five reads but can change on layer replacement. They are unrelated to the retired LFDNR.

The [Stadtwerke directory](https://www.stadtwerke-muenster.de/hilfe/mobilitaet/park-and-ride) identifies three overlaps in the [16 municipal P+R records](nrw-pr.md). Use the city garage layer once for each. The other 13 are outside this garage catalog.

| P+R ID suffix | Municipal garage | Address |
| --- | --- | --- |
| 775 | 13 Bremer Platz | Bremer Platz 44 |
| 763 | 15 Bahnhofstraße | Von-Steuben-Straße 9 |
| 776 | 1 Coesfelder Kreuz | Domagkstraße 62 |

The adapter enforces **one request per minute** across catalog and observation commands sharing the same state directory. Both Compose services use `/data/offstreet`. Local commands use `$XDG_STATE_HOME/offstreet` (default `~/.local/state/offstreet`). Coordinate separate hosts manually. A busy or recent request fails immediately so the scheduler can continue with other datasets.

The [layer metadata](https://portal66.stadt-muenster.de/ags/rest/services/66_PLS/PLS/FeatureServer/0?f=json) labels `last_refresh` as `Stand` and lists no sensor health field, status domain or historical queries. Five reads between 13:20 and 13:26 UTC yielded three distinct sets of refresh times. The source supplies local `last_refresh` values without an offset. Interpret them in Europe/Berlin, leaving ambiguous times unknown. They describe layer updates and do not establish sensor health.

The daily catalog is registered. Observations remain local pending [#788](https://github.com/NIPKaart/offstreet-parking/issues/788). Only consistent general counts with status `frei` are usable. Treat `besetzt` as full and `geschlossen` as closed even with a positive free count. Coesfelder Kreuz reported 500 free while closed. Unknown states, missing times or inconsistent open counts cannot establish current availability.

## NRW distribution decisions

Checked 2026-12-29 using [mobidrom 0.1.0](https://github.com/NIPKaart/python-mobidrom/releases/tag/v0.1.0). The links below identify the JSON distributions on MOBIDROM. The provider and licence apply to that distribution. [BY](https://www.govdata.de/dl-de/by-2-0) requires attribution. Retain the provider, dataset, licence link and changes in the source description. [Zero](https://www.govdata.de/dl-de/zero-2-0) denotes DL-DE-ZERO 2.0.

| Distribution and provider | Scope and route | Evidence from the sample (UTC) |
| --- | --- | --- |
| [Düsseldorf](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-duesseldorf) · Stadt Düsseldorf · BY | Primary for reviewed Düsseldorf garages under [#734](https://github.com/NIPKaart/offstreet-parking/issues/734). Keep district totals, P+R and the [trial holds](nrw-parking.md#düsseldorf) outside that selection. | Published 15:00 on Dec 29. 73 rows, 39 site free counts. Earlier reads ranged from 50 to 73 rows. |
| [Dortmund](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkpltaeze-dortmund) · Stadt Dortmund · Zero | [13 independently classified garages](dortmund.md) from 20 records. Daily catalog only. | Dec 30 checks found 19 stale readings and one missing clock in both distributions. |
| [Wuppertal](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-wuppertal) · Stadt Wuppertal · Zero | [Five public garages](wuppertal.md) for local review. Exclude all assignments and avoid parallel operator imports. | 29 Dec 23:41–23:45 UTC, 61 IDs matched the bundle, 26 had general counts. |
| [Köln](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-koeln) · Stadt Köln · Zero | [31 reviewed garages](koeln.md) from 41 records in the sample. Municipal catalog only. | Dec 30 maintenance warning. No observations until the city restores reliable readings. |
| [APCOA](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parking-apcoa) · APCOA Deutschland GmbH · BY | [Operator comparison](operators.md). Hold pending identity and type review. | Published 13:00 on Dec 29. 81 rows with update times, no general free counts. |
| [Contipark](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-contipark) · Contipark · BY | [Six public Köln garages](operators.md) in a separate daily catalog. No observations. | Published 17:00 on Dec 28. 143 rows without site update times or general free counts. |
| [Bielefeld](nrw-remaining.md#bielefeld) · Stadt Bielefeld · CC BY 4.0 | [Local catalog of 16 garages](bielefeld.md) out of 853. | 21 untimed counts. |
| [Herne](nrw-remaining.md#herne) · Stadt Herne · Zero | Four reviewed public garages. | No capacity or readings. |
| [GOLDBECK](nrw-remaining.md#operators-on-hold) · GOLDBECK Parking Services GmbH · Zero | Hold 49 sites including a misplaced point. | 12 stale counts. |
| [APAG](nrw-remaining.md#operators-on-hold) · MOBIDROM · CC0 | Hold seven sites pending access and type checks. | Seven stale counts. |
| [Bergkamen](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-bergkamen) · Stadt Bergkamen · Zero | Municipal parking catalog on hold under [#739](https://github.com/NIPKaart/offstreet-parking/issues/739). | HTTP 200 with no sites or publication time. The bundle had 15 IDs starting with `parking-garages-bergkamen-`. |
| [Bottrop](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parking-bottrop) · Stadt Bottrop · Zero | General parking catalog on hold pending identity review. P+R and municipal disabled bays are separate products. | Published Dec 4. 33 rows, 18 IDs, 14 repeated IDs, no site times. None of the 18 IDs occurred in the bundle. |
| [Parken NRW](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parken-nrw) · MOBIDROM · BY | Regional comparison only. No automatic fallback. | Published 15:00 on Dec 29. 1,403 IDs, 352 site times. No common observation time. |

See the [30 December distribution review](nrw-remaining.md) for selections and the Bergkamen and Bottrop holds.

### Overlap and source choice

For each of Düsseldorf, Köln, APCOA and Contipark, every row matched the regional bundle on **both** the full ID and the exact display coordinates (73, 41, 81 and 143 respectively). These copies cannot independently establish coverage. Check physical overlap across different IDs as well. In the same sample the municipal and Contipark display points for Düsseldorf `108[PH 17 - Grupellostraße]` and `parking-contipark-0b987316-9ea0-442e-813f-48647efe2145` were about 10 m apart. Köln `PH02` and `parking-contipark-ffb4fdb6-9c86-44c7-a592-796e274a5cfe` both named Am Dom and were about 8 m apart. Treat proximity as a review lead. Compare addresses, entrances and operator evidence before choosing one source. Never combine capacities or infer accessible availability.

Keep the municipal route for a reviewed facility until a separate decision changes it. A switch to a bundle requires a reviewed change to the URL, rights, area and expected IDs, independent coverage evidence and a comparison of publication times against the primary source and previous snapshots. Reject missing, stale or regressing evidence during that review. The runtime checks the chosen URL and requires a publication time for the regional bundle. It never picks a replacement feed. Only `lastUpdate` can date a site's general reading. Preserve missing dates and zero counts independently.

### Evidence required before delivery

Define the feed, geographic bounds, source type, output type and ID rule in [FacilitySelection](../app/providers/mobidrom.py). Select from the current publication. Keep the provider's full ID even when a selection rule reads only part of it. Never match by a saved name, point or occupancy count.

| Source | Selection basis |
| --- | --- |
| [Köln](koeln.md) | Municipal PH numbers with explicit holds and four independently verified D_P garages. |
| [Düsseldorf](duesseldorf.md) | PH numbers in the municipal IDs with explicit holds and Heerdt. |
| [Dortmund P+R](nrw-pr.md) | Dedicated municipal distribution and numeric P+R IDs. |
| [Dortmund garages](dortmund.md) and [Bielefeld](bielefeld.md) | Reviewed IDs because the feed uses `other` for several facility types. |
| [Herne](nrw-remaining.md#herne) | Keep the four reviewed IDs. The municipal feed labels both surface lots and garages as `carPark`. |
| [Wuppertal](wuppertal.md) and [Contipark](operators.md) | Reviewed IDs because the source type cannot establish public access, structure or overlap. |

Check the URL and all source IDs before selection, including ignored rows. Reject malformed or duplicate IDs, empty selections, invalid selected names, unexpected selected types and out-of-bounds points. Keep the previous files on failure. Changes to ordinary names and valid display points flow into the current catalog. Hold changes to selection rules and exceptions for independent source review.

The [offline control](../tests/test_nrw_selection.py) covers two garages only. The [city inventory](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/) lists Am Dom and Philharmonie as underground garages. Both saved Köln publications identify them as `PH02` and `PH09` in the test window. Exclude `PH03` because the inventory and source description report closure despite a positive count. The window is a test boundary, not a city boundary. Run `uv run python -m unittest tests.test_nrw_selection`. This proves the two-site check and both v3 export paths. It grants no completeness claim for either city.

Each MOBIDROM distribution returns a single unpaginated publication without an independent total. Count the matching rows actually processed. Completeness refers to processing that selection, not municipal coverage. A syntactically valid publication with fewer rows can reflect upstream data loss. Inspect missing records in [core catalog review](https://github.com/NIPKaart/core/blob/main/docs/development/integration-contracts.md#source-identity-reconciliation) before accepting changes. Never infer permanent closure from absence. Observations cannot create or remove a facility.

The [catalog](../app/export.py) and [observation](../app/observations.py) writers verify counts and identity sets before replacing files. Use the same response for observations and identity records. The [Syrupy tests](../tests/test_snapshots.py) compare normalized exports from offline inputs. Reference values stay in tests. Keep the unbounded [research replay](nrw-parking.md) separate.
