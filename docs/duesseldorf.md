# Düsseldorf garage review

Reviewed on 2026-12-29 for [#734](https://github.com/NIPKaart/offstreet-parking/issues/734). The local pilot covers 31 public garages in Düsseldorf (DE-NW, de-ags 05111000). The municipal [parking guidance system](https://www.duesseldorf.de/verkehrsmanagement/mobil-in-duesseldorf/mit-dem-auto/parken-in-duesseldorf) also reports district totals and other facility types. Only the exact set below can be marked complete.

## Reproduce the core handoff

Run from the repository root with the locked client. Use a separate directory for each snapshot.

```bash
uv sync --locked
uv run python -m examples.duesseldorf --directory /tmp/dus-review \
  --snapshot tests/fixtures/nrw/duesseldorf/20261229T103223Z.json
uv run python -m examples.duesseldorf --directory /tmp/dus-live
```

The first command after installation replays the saved response with its original UTC retrieval time. The second fetches [Parkplätze Düsseldorf](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-duesseldorf) once. Each run generates new delivery UUIDs. Give core the matching `catalog.json` and `observations.json` for local import testing. Both use [v3](formats.md) with `de-duesseldorf-garages` / `reviewed-garages`. The catalog records are exactly the observation identity records. Preserve the source block including attribution to Landeshauptstadt Düsseldorf under [DL-DE-BY 2.0](https://www.govdata.de/dl-de/by-2-0).

The local command has no upload step. Adding this dataset to `DATASETS` would start another daily catalog and a two-minute observation job (721 scheduled fetches per day before retries). Keep registration separate until core has checked identity overlap, approved the source and confirmed import behavior and the polling budget. No production acceptance is implied.

## Selection evidence

For each municipal car park below, the link provides independent evidence of a Düsseldorf garage with visitor access, such as a short-stay tariff, opening hours or visitor directions. Parking directories are secondary evidence for PH 03, 06, 10 and 40. Recheck these against the operators before activation. Coordinates are rounded MOBIDROM display points in longitude, latitude order. They do not identify validated entrances. The review window spans 6.715–6.805 E and 51.205–51.245 N.

| Full source ID and evidence | Display point |
| --- | --- |
| [`103[Heerdt]`](https://www.parkhaus-heerdt.de/) | 6.71950, 51.24084 |
| [`1[PH 01 - Ratinger Tor]`](https://www.bb-parkhaus.de/index.php/staedte/duesseldorf/parkhaus-ratinger-tor) | 6.77633, 51.23005 |
| [`3[PH 03 - Kunsthalle]`](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-grabbeplatz-kunsthalle-duesseldorf-1510) | 6.77579, 51.22734 |
| [`4[PH 04 - Carlsplatz]`](https://www.parkita.de/carlsplatz) | 6.77378, 51.22286 |
| [`5[PH 05 - Carsch-Haus]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/carsch-haus/) | 6.77652, 51.22438 |
| [`6[PH 06 - Kaufhof Kö]`](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-galeria-kaufhof-koe-duesseldorf-1954) | 6.77776, 51.22590 |
| [`9[PH 09 - KII / Schauspielhaus]`](https://www.apcoa.de/einmal-parken/standorte/duesseldorf/kii-/-schauspielhaus) | 6.78297, 51.22742 |
| [`10[PH 10 - Bleichstraße]`](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-schadowstrasse-bleichstrasse-duesseldorf-1521) | 6.78552, 51.22802 |
| [`11[PH 11 - Stadtmitte]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/stadtmitte/) | 6.78727, 51.22615 |
| [`12[PH 12 - Kaufhof Wehrhahn]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/kaufhof-wehrhahn/) | 6.78861, 51.22724 |
| [`13[PH 13 - Am Wehrhahn 72]`](https://www.farmont.com/p-wehrhahn.html) | 6.79367, 51.22933 |
| [`16[PH 16 - Japan-Center]`](https://www.apcoa.de/einmal-parken/standorte/duesseldorf/deutsch-japanisches-center) | 6.78881, 51.22245 |
| [`108[PH 17 - Grupellostraße]`](https://www.contipark.de/de/parken/duesseldorf/parkhaus-grupellostrasse/) | 6.78859, 51.21993 |
| [`18[PH 18 - Bendemannstraße]`](https://www.contipark.de/de/parken/duesseldorf/parkhaus-bendemannstrasse/) | 6.79187, 51.22316 |
| [`20[PH 20 - Charlottenstr. 50]`](https://www.farmont.com/pcharlottenstrasse.html) | 6.78735, 51.22105 |
| [`21[PH 21 - ParkCenter Kö]`](https://parkcenter-koe.de/) | 6.78398, 51.22153 |
| [`22[PH 22 - Kreuzstraße 27]`](https://www.farmont.com/kreuzstrasse.html) | 6.78455, 51.22349 |
| [`23[PH 23 - Crown]`](https://www.parkhaus-crown.de/) | 6.78296, 51.21939 |
| [`25[PH 25 - Talstraße]`](https://www.farmont.com/p-koenigsallee.html) | 6.77999, 51.21710 |
| [`29[PH 29 - Friedrichstr.]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/friedrichstra%C3%9Fe/) | 6.77718, 51.21536 |
| [`34[PH 34 - Kaiser-Park]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/kaiserpark/) | 6.77786, 51.23808 |
| [`39[PH 39 - Kö-Galerie]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/k%C3%B6-galerie/) | 6.78074, 51.22177 |
| [`40[PH 40 - Kreuzstraße 62]`](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-kreuzstrasse-62-duesseldorf-1757) | 6.78351, 51.22200 |
| [`42[PH 42 - Rheinufer]`](https://www.contipark.de/de/parken/duesseldorf/tiefgarage-altstadt-rheinufer/) | 6.76966, 51.22405 |
| [`46[PH 46 - SCHADOW ARKADEN]`](https://www.schadowarkaden.com/parken/index.php) | 6.78197, 51.22503 |
| [`48[PH 48 - SEVENS/Saturn]`](https://www.apcoa.de/einmal-parken/standorte/duesseldorf/sevens) | 6.78062, 51.22258 |
| [`50[PH 50 - KÖ 59]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/k%C3%B659/) | 6.77771, 51.22011 |
| [`51[PH 51 - GAP 15]`](https://www.kunstsammlung.de/de/visit) | 6.77591, 51.21958 |
| [`52[PH 52 - Düsseldorf Arcaden]`](https://www.contipark.de/de/parken/duesseldorf/parkhaus-duesseldorf-arcaden/) | 6.77378, 51.20890 |
| [`53[PH 53 - Kö-Bogen/Breuninger]`](https://www.apcoa.de/einmal-parken/standorte/duesseldorf/koe-bogen) | 6.77821, 51.22658 |
| [`72[PH 54 - Barbarossaplatz]`](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/barbarossaplatz/) | 6.75329, 51.23136 |

## Held candidates

The following ten candidates remain outside the reviewed set. Evidence of a nearby garage alone cannot establish its precise identity or present public access.

| Candidate | Reason to hold |
| --- | --- |
| PH 02 Kunstsammlung | [K20 directions](https://www.kunstsammlung.de/de/visit) refer to Grabbeplatz. Verify the separate entrance and identity against PH 03. |
| PH 07 Trinkaus-Center | [Directory listing](https://www.parkme.com/de/lot/106655/trinkauscenter-dusseldorf-nw-germany) needs current confirmation of public access. |
| PH 08 Hohe Straße | [Listing](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-hohe-strasse-siegfried-klein-strasse-duesseldorf-1515) refers to a different entrance street. Verify the point. |
| PH 24 Moll | [Listing](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-adelbert-moll-duesseldorf-2002) gives 200 places against a source value of 450. Verify the facility scope. |
| PH 33 EDEKA/ALDI | [Nearby garage](https://nordstrasse-duesseldorf.org/geschaefte/parkhaus-nordstrasse/) has a different name. Check customer restrictions and identity. |
| PH 35 Wehrhahn-Center | [Oststraße 10](https://www.parkinglist.de/parkplatz/duesseldorf/tiefgarage-wehrhahn-center-duesseldorf-1137) needs a current operator check, distinct from PH 12. |
| PH 37 Hauptbahnhof-Ost | [Station listing](https://viafrei.de/de/station/duesseldorf-hbf) uses MOBIDROM. Confirm the connection to the [operator garage](https://www.contipark.de/de/parken/duesseldorf/parkhaus-hauptbahnhof-p3/) independently. |
| PH 43 Liesegangstraße | [Goldbeck listing](https://www.dasoertliche.de/Themen/Goldbeck-Parking-Liesegangstra%C3%9Fe-D%C3%BCsseldorf-Liesegangstr) needs confirmation of visitor terms and separation from PH 11. |
| PH 44 Stern-Verlag | [P2 listing](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-stern-verlag-p2-duesseldorf-2033) does not establish current operation after redevelopment. |
| PH 45 Klosterstraße | Confirm the original point against the separate listings for [94](https://www.parkinglist.de/parkplatz/duesseldorf/parkhaus-klosterstrasse-duesseldorf-1994) and [112](https://www.parkinglist.de/parkplatz/duesseldorf/parkgarage-klosterstrasse-112-duesseldorf-1753). |

Also retain the [trial exclusions](nrw-parking.md#düsseldorf) for PH 26, PH 47, FLOAT, Neuss, district totals and P+R (#703). The [adapter](../app/cities/germany/duesseldorf.py) lists the full IDs for all exclusions inside the window. Follow the [selection change process](sources.md#evidence-required-before-delivery) for any new candidate, changed identity or missing expected ID. A failed selection leaves both previous files untouched. Each file is replaced atomically. Use a fresh directory to avoid mixing runs after a disk failure.

## Measurement checks

Both saved responses and the live sample at 15:36 UTC contained the 31 reviewed IDs. The live sample had 26 general free counts. Missing counts remain unknown. Preserve each site's original lastUpdate even when absent or earlier than before. Core decides freshness. A closure takes precedence over counting. No observation describes accessible-space availability.

For PH 34 the saved responses gave 75 spaces and the live response gave 335. [Q-Park](https://www.q-park.de/de-de/staedte/d%C3%BCsseldorf/kaiserpark/) lists 332. The cause is unknown. Keep capacity only alongside its original observation. Never replace the reported value with the operator figure.
