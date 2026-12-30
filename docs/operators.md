# Operator review, 2026-12-30

[Issue #738](https://github.com/NIPKaart/offstreet-parking/issues/738). Use the operator as primary only for the six garages below. Keep all other operator records out of this pilot.

```sh
uv run python -m examples.contipark_koeln --output catalog.json --snapshot tests/fixtures/nrw/contipark/20261230T004125Z.json
uv run python -m unittest tests.test_contipark_koeln
```

Omit the snapshot for a fresh operator fetch. The v3 catalog uses `de-koeln-contipark` / `reviewed-garages`, [Köln AGS 05315000](https://www.statistikportal.de/de/gemeindeverzeichnis/05315000), DE-NW. [Full operator responses, attribution and distribution links](../tests/fixtures/nrw/README.md#operator-evidence) are retained under DL-DE-BY-2.0. The catalog identifies both Contipark publishers and marks the NIPKaart selection and normalization.

## Public garages

Each linked operator page lists short-stay prices and visitor hours. Times are local, subject to change and excluded from export. Display points are longitude first, not verified entrances. Distances are approximate to the nearest selected municipal display point.

| Operator page | Street | Visitor hours | Point | Nearest municipal site |
| --- | --- | --- | --- | --- |
| [Mülheim](https://www.contipark.de/de/parken/koeln/tiefgarage-muelheim/) | Jan-Wellem-Straße 2, 51065 | Daily 06–23:59, no exit after closing | 7.005528, 50.960295 | D_P006, 2522 m |
| [Am Zoo](https://www.contipark.de/de/parken/koeln/parkhaus-am-zoo/) | Riehlerstraße 190, 50735 | Mon–Fri 06–22, weekends 09–18:30, separate zoo rate | 6.976415, 50.958346 | PH38, 1888 m |
| [Neptunplatz](https://www.contipark.de/de/parken/koeln/tiefgarage-neptunplatz/) | Neptunstraße, 50823 | Mon–Sat 07–01, Sun 09–01 | 6.918699, 50.946589 | PH06, 1608 m |
| [Kalk](https://www.contipark.de/de/parken/koeln/tiefgarage-kalk/) | Kalker Hauptstraße 247, 51103 | Mon–Thu 06:30–22, Fri 06:30–17 | 7.008757, 50.939153 | D_P006, 790 m |
| [Galerie Wiener Platz](https://www.contipark.de/de/parken/koeln/parkhaus-galerie-wiener-platz/) | Genovevastraße 11-15, 51065 | Mon–Sat 05–20, restricted entry after hours | 7.005994, 50.963252 | D_P006, 2850 m |
| [Am Willy-Millowitsch-Platz](https://www.contipark.de/de/parken/koeln/tiefgarage-am-willy-millowitsch-platz/) | Breite Str. 169-177, 50667 | 24 hours | 6.945611, 50.938444 | PH24, 102 m |

Am Willy-Millowitsch-Platz at Breite Straße 169–177 is distinct from PH24 at Wolfsstraße 6–14. Kalk is separate from Köln Arcaden at Barcelona Allee 6. The nearest APCOA point to any selected garage was about 387 m away. Do not equate opening hours with observed availability.

## Scope and evidence

At 00:41:25, 00:42:56 and 00:45:04 UTC the two feeds returned identical sets of 143 Contipark and 81 APCOA sites. All 224 also matched the [bundle](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parken-nrw.json) by full ID and site fields on each pass. This is a duplicate distribution. Neither operator supplied general free counts. Contipark had no site times. APCOA site updates do not date individual assignments. Preserve the 76 and 65 records containing disabled assignments respectively as evidence for [#705](https://github.com/NIPKaart/offstreet-parking/issues/705), including zero values. No derived counts or accessible availability.

Exactly 24 Contipark display points fell within 6.91–7.02 E, 50.93–50.97 N, matching all 24 operator links under /koeln/. [The adapter](../app/cities/germany/contipark_koeln.py) checks this roster including exclusions. Missing, additional or duplicate local IDs stop export. So do selected name, type, address, point, schedule, access-note or temporary closure changes. An ordinary closed hour does not remove a garage. Completeness covers only the six reviewed identities. Recheck public access before activation.

## Municipal precedence

Compare both operator feeds to the 31 [Düsseldorf](duesseldorf.md) and 31 [Köln](koeln.md) selections using names, addresses, linked facility pages and points. Keep the municipal ID for each pair below. These are exclusions from operator delivery, never automatic cross-source merges. Review ambiguous entrances separately. A short distance alone would miss KII and Kö-Bogen and could wrongly combine different garages on Cäcilienstraße.

| Municipal ID | Operator ID | Operator address | Approx. distance |
| --- | --- | --- | ---: |
| `42[PH 42 - Rheinufer]` | `parking-contipark-b1b466be-3996-4c81-9458-75c179ac8a3a` | Rheinufertunnel, 40213 | 93 m |
| `108[PH 17 - Grupellostraße]` | `parking-contipark-0b987316-9ea0-442e-813f-48647efe2145` | Grupellostraße 34, 40210 | 10 m |
| `18[PH 18 - Bendemannstraße]` | `parking-contipark-d9aba698-a660-4c91-9e5e-9bcd2aa9e5f7` | Bendemannstraße 5, 40210 | 25 m |
| `52[PH 52 - Düsseldorf Arcaden]` | `parking-contipark-81fe89c6-332e-46d2-9284-c3dd4f9515d0` | Bachstraße 141, 40217 | 56 m |
| `39[PH 39 - Kö-Galerie]` | `parking-apcoa-4619` | Königsallee 60, 40212 Dusseldorf | 41 m |
| `16[PH 16 - Japan-Center]` | `parking-apcoa-4623` | Immermannstr. 45, 40210 Dusseldorf | 40 m |
| `53[PH 53 - Kö-Bogen/Breuninger]` | `parking-apcoa-4625` | Königsallee 2, 40212 Dusseldorf | 172 m |
| `9[PH 09 - KII / Schauspielhaus]` | `parking-apcoa-14013` | Gustaf-Gründgens-Platz (Zufahrt via Kö-Bogen Tunnel), 40211 Dusseldorf | 243 m |
| `48[PH 48 - SEVENS/Saturn]` | `parking-apcoa-4620` | Königsallee 56, 40212 Dusseldorf | 42 m |
| `PH18` | `parking-contipark-7aa84d96-6f7e-4706-81bf-2c09a61b6010` | Magnusstraße, 50672 | 73 m |
| `PH01` | `parking-contipark-98706f24-9f79-4aba-90aa-590d9d712743` | Am Alten Ufer, 50667 | 30 m |
| `PH23` | `parking-contipark-ec86ab2a-964d-484a-a428-38e295aa5118` | Lungengasse 37, 50676 | 24 m |
| `PH09` | `parking-contipark-d1771c13-08e0-49d9-8f34-33d29b0cbc45` | Bischofsgartenstraße, 50667 | 28 m |
| `PH15` | `parking-contipark-9f8fed7f-00a0-4ed1-97a3-a103d939147f` | Schwertnergasse 1, 50667 | 48 m |
| `PH22` | `parking-contipark-6a8f162e-2802-4de8-822f-f1311788bdf0` | Markmannsgasse 3, 50667 | 35 m |
| `PH13` | `parking-contipark-b6910feb-4fab-4063-a47c-a763d9d972b4` | Cäcilienstraße 32, 50667 | 29 m |
| `PH29` | `parking-contipark-7c99d292-4476-4f05-b31e-5c9ed4b0eab9` | Kaiser-Wilhelm-Ring, 50672 | 33 m |
| `PH38` | `parking-contipark-f86b6e6f-64ec-4dfd-937e-b918e85a8209` | Am Alten Ufer 35, 50668 | 21 m |
| `PH02` | `parking-contipark-ffb4fdb6-9c86-44c7-a592-796e274a5cfe` | Kurt-Hackenbergplatz 2, 50667 | 8 m |
| `PH33` | `parking-apcoa-5055` | Im Mediapark 5, 50670 Cologne | 37 m |
| `PH07` | `parking-apcoa-14697` | Im Klapperhof 13, 50670 Cologne | 75 m |
| `PH19` | `parking-apcoa-5057` | Quatermarkt 5, 50667 Cologne | 32 m |
| `PH10` | `parking-apcoa-5114` | Cäcilienstr. 29, 50667 Cologne | 23 m |

### Holds

- Köln Contipark has ten municipal overlaps above, six station surface lots (Domplatte P3, Mülheim P1/P2, Am Alten Ufer P6, Maximinenstraße P2, Trankgasse P5), Groß Sankt Martin (municipal closure) and MesseCity (inconsistent postal code 59679). Do not merge P6 into PH01. Check the boundaries of the station facilities and the capacity discrepancy at Am Dom before activation.
- Köln APCOA has four overlaps above. Hold the other three MediaPark records (5062–5064) for a shared-access review against PH33. Rheinauhafen 5154 is a [garage](https://www.apcoa.de/einmal-parken/standorte/koeln/rheinauhafen) but the feed says offStreetParkingGround. Resolve the type and check public access for the two Porz sites separately.
- Düsseldorf is outside the selection. Hold Momentum versus PH12 and Trinkaus Galerie versus PH06 pending entrance checks. Do not combine 4651 and 4652 at Aachener Straße 70a. Exclude station, airport, hotel, residential and unverified retail facilities. Keep the three Wuppertal overlap candidates in [#738](https://github.com/NIPKaart/offstreet-parking/issues/738) under municipal precedence.

## Delivery gate

Both [Compose services](../compose.yaml) invoke the [scheduler](../scheduler.py) over every DATASETS key. The observation job would call observe() on a catalog-only source and retry failures. The test exercises this path with temporary registration. Leave the pilot out of DATASETS until scheduling can select streams independently. Never generate an empty or fabricated observation. No R2 upload or production approval.
