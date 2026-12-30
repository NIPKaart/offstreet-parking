# Köln garage catalog

Local review for [#735](https://github.com/NIPKaart/offstreet-parking/issues/735), 2026-12-30. Use a fresh directory. Omit the snapshot for a municipal fetch.

```sh
uv run python -m examples.koeln --output catalog.json --snapshot tests/fixtures/nrw/koeln/20261229T103226Z.json
uv run python -m unittest tests.test_koeln
```

Only `de-koeln-garages` / `reviewed-garages` catalog v3. Registered for daily catalog delivery as `koeln`. No observation job. Deployment and core approval are separate. The [city](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/) warns that occupancy is out of date during maintenance. Neither general counts nor user assignments establish available accessible spaces.

## Source and coverage

Use [Stadt Köln via MOBIDROM](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-koeln), [DL-DE-ZERO-2.0](https://www.govdata.de/dl-de/zero-2-0). Preserve the full ID, original name and WGS84 display point, longitude first. Points do not establish entrance positions. [AGS 05315000](https://www.statistikportal.de/de/gemeindeverzeichnis/05315000), DE-NW. The review window (6.93, 50.93, 7.005, 50.955) covers the selected central, Deutz and Kalk garages.

The [adapter](../app/adapters/germany/koeln.py) requires exactly 41 unique IDs including the ten exclusions. Both saved responses from Dec 29 and five Dec 30 checks support this roster. A partial response, duplicate, unexpected ID or changed selected name, type or out-of-window point stops replacement. Completeness applies only to the 31 reviewed identities. The city also lists sites absent from the feed, including Rheinauhafen.

## Identity review

The city lists public opening hours for these garages. Preserve source names including Karstadt (PH20, Galeria Breite Straße at Richmodstraße 31). The [arena](https://www.lanxess-arena.de/besucherinfos/faq) confirms public access to P1, P2 and P4. Their identities remain separate.

| ID | Source name | City listing | Structure |
| --- | --- | --- | --- |
| `D_P001` | LANXESS arena P1 | [LANXESS arena P1](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#lanxess_arena_p1) | Parkhaus |
| `D_P002` | LANXESS arena P2 | [LANXESS arena P2](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#lanxess_arena_p2) | Tiefgarage |
| `D_P004` | LANXESS arena P4 | [LANXESS arena P4](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#lanxess_arena_p4) | Tiefgarage |
| `D_P006` | Köln Arcaden | [Köln Arcaden](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#koeln_arcaden) | Parkhaus/Tiefgarage |
| `PH01` | Hauptbahnhof | [Hauptbahnhof](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#hauptbahnhof) | Tiefgarage |
| `PH02` | Am Dom | [Am Dom](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#am_dom) | Tiefgarage |
| `PH04` | Brückenstraße | [Brückenstraße](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#brueckenstrasse) | Parkhaus |
| `PH05` | REWE | [REWE](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#rewe) | Parkhaus |
| `PH06` | Maastrichter Straße | [Maastrichter Straße](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#maastrichter_strasse) | Parkhaus |
| `PH07` | Im Klapperhof | [Klapperhof](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#klapperhof) | Tiefgarage |
| `PH09` | Philharmonie | [Philharmonie](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#philharmonie) | Tiefgarage |
| `PH10` | Stadtmitte | [Stadtmitte](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#stadtmitte) | Tiefgarage |
| `PH13` | Schildergasse | [Schildergasse](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#schildergasse) | Tiefgarage |
| `PH14` | Theater | [Theater](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#theater) | Parkhaus |
| `PH15` | Opern Passagen | [Opern Passagen](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#opern_passagen) | Parkhaus |
| `PH16` | Maritim | [Maritim](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#maritim) | Tiefgarage |
| `PH17` | Am Neumarkt | [Am Neumarkt](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#am_neumarkt) | Parkhaus |
| `PH18` | Am Friesenplatz (Alte Wallgasse) | [Am Friesenplatz (Alte Wallgasse)](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#am_friesenplatz_(alte_wallgasse)) | Parkhaus |
| `PH19` | Am Gürzenich | [Am Gürzenich](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#am_guerzenich) | Tiefgarage |
| `PH20` | Karstadt | [Galeria Köln Breite Straße](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#galeria_koeln_breite_strasse) | Parkhaus |
| `PH22` | Heumarkt | [Heumarkt](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#heumarkt) | Tiefgarage |
| `PH23` | Lungengasse | [Lungengasse](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#lungengasse) | Parkhaus |
| `PH24` | Wolfsstraße | [Wolfsstraße](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#wolfsstrasse) | Parkhaus |
| `PH25` | Bazaar de Cologne | [Bazaar de Cologne](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#bazaar_de_cologne) | Tiefgarage |
| `PH26` | Quincy | [Quincy/Breite Straße (ehemals DuMont Carré)](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#quincy/breite_strasse_(ehemals_dumont_carre)) | Tiefgarage |
| `PH29` | Kaiser-Wilhelm-Ring | [Kaiser-Wilhelm-Ring](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#kaiser-wilhelm-ring) | Tiefgarage |
| `PH30` | Rudolfplatz | [Rudolfplatz](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#rudolfplatz) | Tiefgarage |
| `PH31` | An Farina | [An Farina](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#an_farina) | Tiefgarage |
| `PH33` | Mediapark | [Mediapark](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#mediapark) | Tiefgarage |
| `PH35` | Ring Karree | [Ring Karree](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#ring_karree) | Tiefgarage |
| `PH38` | Altstadt-Nord/Hbf | [Altstadt-Nord/Hbf](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/#altstadt-nord/hbf) | Parkhaus |

### Exclusions

- PH03 Groß Sankt Martin reports open with 47 free despite closure in its description and city listing. Require consistent reopening evidence.
- PH11 reports one ID and capacity of 1,260 for [Galeria garages A and B](https://www.galeria.de/filialen/l/koln/hohe-strasse-41-53/001309) with distinct hours. Require unambiguous facility identities before inclusion.
- D_P003 requires a prepaid premium ticket. All seven W_P sites are event parking. Stadion P2 belongs to [P+R review](https://github.com/NIPKaart/offstreet-parking/issues/703), separate from arena P2.

## Occupancy checks

Compare the [municipal response](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-koeln.json) with the [regional bundle](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parken-nrw.json) by exact full ID. All 41 occurred once in each bundle of 1,403. All site fields matched, including coordinates, capacity, free count, open flag and lastUpdate. Publication times advanced while the site records remained unchanged.

| Retrieval UTC on Dec 30 (city / bundle) | Older than 600 s at city retrieval, all 41 | Original 32 | Selected 31 |
| --- | ---: | ---: | ---: |
| 00:28:14 / 00:28:15 | 7 | 3 | 3 |
| 00:29:29 / 00:29:29 | 11 | 3 | 3 |
| 00:30:44 / 00:30:44 | 11 | 3 | 3 |
| 00:31:30 / 00:31:30 | 11 | 3 | 3 |
| 00:33:16 / 00:33:17 | 11 | 3 | 3 |

PH01, PH33 and PH38 were stale throughout the selection. Only PH01 lacked capacity, so its zero free count is unusable. All 41 had a timestamp, free count and open flag. Twelve reported closed, five of the original 32 and four of the selected 31. See also the [earlier daytime trial](nrw-parking.md).

Before enabling observations, verify the maintenance notice has cleared, repeat daytime and closing-time checks against published hours, and confirm individual clocks and counts advance reliably. Keep the bundle out of delivery. Keep [operator overlaps](operators.md) out of the separate Contipark catalog. Proximity alone cannot establish identity, as arena P1 and P2 are only about 70 m apart.
