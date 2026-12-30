# Bielefeld garage pilot

Use [Stadt Bielefeld, Parkplätze Bielefeld](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-bielefeld) via [MOBIDROM JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-bielefeld.json), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). NIPKaart selects and normalises the records. The export carries this credit, the source and licence URLs and the modification notice.

```sh
uv run python -m examples.bielefeld --output /tmp/bielefeld.json
uv run python -m examples.bielefeld --snapshot tests/fixtures/nrw/bielefeld/20261230T015828Z.json --output /tmp/replay.json
```

On 30 December 2026 two retrievals at 01:58 and 02:00 UTC yielded the same 16 catalog records. The [full ID selection](nrw-remaining.md#bielefeld) is fixed independently of occupancy. The first publication contained 853 unique IDs. The replay fixture is an attributed subset including the excluded Ritterstraße.

## Public access and identity

We compared each name against the [municipal parking directory](https://www.bielefeld.de/parken). All 16 have garage designations, public tariffs or tariff links, and published hours. Entry and exit restrictions apply, especially at Ankergärten, Kesselbrink, LOOM, Marktpassage and Willy-Brandt-Platz. Preserve the gas vehicle warning at Marktpassage. A temporary closed status cannot establish permanent closure.

All reviewed WGS84 points fall within Bielefeld (DE-NW, AGS 05711000) in the [VG250 screen](nrw-remaining.md). The last column compares the feed point with the city map marker using a local approximation of 69 km per longitude degree and 111 km per latitude degree. City references and access text below support identity review only. Never route to a display point as a verified entrance.

| City no. | Facility | Feed access reference | Marker difference |
| --- | --- | --- | ---: |
| [1](https://www.bielefeld.de/parken?pnr=1) | Tiefgarage Kesselbrink | Friedrich-Ebert-Straße 17 und Friedrich-Verleger Straße 16 | 95 m |
| [2](https://www.bielefeld.de/parken?pnr=2) | Parkhaus Bahnhofsviertel 1 | Joseph-Massolle-Straße 1 | 37 m |
| [5](https://www.bielefeld.de/parken?pnr=5) | Parkhaus Centrum | Herforder Straße 9 | 30 m |
| [6](https://www.bielefeld.de/parken?pnr=6) | Parkhaus LOOM | gegenüber Zimmerstraße 10 | 17 m |
| [7](https://www.bielefeld.de/parken?pnr=7) | Parkhaus Am Jahnplatz | gegenüber Renteistraße 6 | 9 m |
| [8](https://www.bielefeld.de/parken?pnr=8) | Parkhaus Karstadt | Elsa-Brändström-Straße 6 | 12 m |
| [10](https://www.bielefeld.de/parken?pnr=10) | Parkhaus Stadthalle | gegenüber Nahariyastraße 1 | 6 m |
| [11](https://www.bielefeld.de/parken?pnr=11) | Tiefgarage Neues Rathaus | über Körnerstraße | 11 m |
| [12](https://www.bielefeld.de/parken?pnr=12) | Parkhaus Am Hauptbahnhof | Große-Kurfürsten-Straße 81 und Jöllenbecker Straße 21 | 91 m |
| [13](https://www.bielefeld.de/parken?pnr=13) | Tiefgarage Altstadt-Carré | Waldhof 19 | 11 m |
| [15](https://www.bielefeld.de/parken?pnr=15) | Parkhaus Ankergärten | zwischen Ravensberger Straße 10b und 12a | 20 m |
| [16](https://www.bielefeld.de/parken?pnr=16) | Tiefgarage Marktpassage (nicht für gasbetriebene Fahrzeuge!) | Friedenstraße 20 | 9 m |
| [17](https://www.bielefeld.de/parken?pnr=17) | Tiefgarage Am Theater | Brunnenstraße 4 | 25 m |
| [18](https://www.bielefeld.de/parken?pnr=18) | Tiefgarage Willy-Brandt-Platz | Kavalleriestraße 13 und Herforder Straße 22 | 67 m |
| [19](https://www.bielefeld.de/parken?pnr=19) | Tiefgarage Welle | Am Bach 20 | 14 m |
| [21](https://www.bielefeld.de/parken?pnr=21) | Parkhaus Am Zwinger | Am Zwinger 14 | 21 m |

The two largest offsets are Kesselbrink and Am Hauptbahnhof. Both pairs of entrance streets and numbers match the directory. For Ankergärten the city describes access opposite 10b and the feed places it between 10b and 12a. Retain the supplied geometry.

### Nearby operator records

Compare [GOLDBECK](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-goldbeck) separately. Neither operator record is imported.

- Stadthalle (city 10, opposite Nahariyastraße 1) is about 77 m from Alte Post (Herforder Straße 14). Different names and access streets support keeping the city record.
- Willy-Brandt-Platz (city 18) is about 79 m from H1 (operator address Kavallierstraße 10). The city lists Kavalleriestraße 17 while the feed gives 13. Both give Herforder Straße 22. The [garage operator](https://www.proeinzelhandel-owl.de/parkhaeuser/tiefgarage-willy-brandt-platz/) links city entry 18 and lists short-stay terms. Keep that identity and leave the disputed entrance unresolved.

## Delivery boundary

Local v3 catalog only, de-bielefeld-garages / reviewed-garages. Require the exact municipal feed, unique source IDs and all 16 reviewed names, types, addresses, access descriptions and points. Ignore unrelated IDs after identity validation. A change to a reviewed identity blocks replacement of the previous catalog. Completeness refers only to the selection.

No scheduler registration or observation delivery. The municipal counts have no site times. Do not copy regional timestamps, infer accessible availability, or combine this selection with P+R or municipal disabled bays.
