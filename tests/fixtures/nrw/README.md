# NRW Parking Light test data

Two saved JSON responses each for Düsseldorf and Köln from MOBIDROM on 2026-12-29. Filenames give UTC retrieval completion, rounded down to seconds. Only a trailing newline was added. These data retain the source terms below.

- Landeshauptstadt Düsseldorf, [Parkplätze Düsseldorf](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-duesseldorf), [JSON feed](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-duesseldorf.json), [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0).
- Stadt Köln, [Parkplätze Köln](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-koeln), [JSON feed](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-koeln.json), [Datenlizenz Deutschland – Zero – Version 2.0](https://www.govdata.de/dl-de/zero-2-0).

The separate Bottrop fixture is the full [Stadt Bottrop parking publication](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parking-bottrop) ([JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parking-bottrop.json), [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0)), retrieved on 2026-12-29 at 14:48:44 UTC with only a trailing newline added. It exercises conflicting IDs before selection.

See the [trial notes](../../../docs/nrw-parking.md) for the selection and offline replay commands.

[Wuppertal](../../../docs/wuppertal.md) includes two full [Stadt Wuppertal responses](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-wuppertal) from the [municipal feed](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-wuppertal.json), [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0). Filenames use the same UTC convention. Only a trailing newline was added.

## Operator evidence

Full responses retrieved 2026-12-30 00:41:25 UTC with a final newline, under [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0).

- Contipark Parkgaragen GmbH und Contipark International Parking GmbH, [Parkplätze Contipark](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-contipark), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-contipark.json).
- APCOA Deutschland GmbH, [Parkplätze APCOA](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parking-apcoa), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parking-apcoa.json).

[Operator review](../../../docs/operators.md) selects and normalizes six Contipark records. Retain the original assignments only for research.

## Dortmund

Stadt Dortmund, [Parkplätze Dortmund](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkpltaeze-dortmund), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkpltaeze-dortmund.json), [DL-DE-ZERO-2.0](https://www.govdata.de/dl-de/zero-2-0). Full response retrieved 2026-12-30 01:06:22 UTC with a final newline. See the [independent garage review](../../../docs/dortmund.md).

Stadt Dortmund, [Park+Ride Dortmund](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/pr-dortmund), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/pr-dortmund.json), [DL-DE-ZERO-2.0](https://www.govdata.de/dl-de/zero-2-0). Full response retrieved 2026-12-30 01:26:02 UTC with a final newline. See the [P+R comparison](../../../docs/nrw-pr.md).

## Bielefeld

Stadt Bielefeld, [Parkplätze Bielefeld](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-bielefeld), [JSON](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/parkplaetze-bielefeld.json), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 2026-12-30 01:58:28 UTC. NIPKaart reformatted the publication and retained the [16 reviewed garages](../../../docs/bielefeld.md) plus Ritterstraße as an exclusion case. All original fields on these 17 records are preserved.
