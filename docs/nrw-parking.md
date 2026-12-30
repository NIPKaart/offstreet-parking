# NRW Parking Light trial

For [#704](https://github.com/NIPKaart/offstreet-parking/issues/704), **keep both feeds local**. Düsseldorf offers a useful garage subset but very little measured P+R coverage. Köln can return a free count for every site even when every count is stale. Neither response supplies an independent total to establish a complete catalog.

## Published client check ([#732](https://github.com/NIPKaart/offstreet-parking/issues/732))

The offline replay uses [mobidrom 0.1.0](https://github.com/NIPKaart/python-mobidrom/releases/tag/v0.1.0) from the locked runtime dependencies. Run `uv sync --locked` and `uv run python -m unittest tests.test_nrw`. The client parses the saved publication. The trial applies the local selection and general occupancy rules.

On 2026-12-29 all four [saved responses](../tests/fixtures/nrw/README.md) produced the same catalog, observations and metrics as [#731](https://github.com/NIPKaart/offstreet-parking/pull/731). Each Düsseldorf snapshot selected 63 of 73 rows and each Köln snapshot selected 32 of 41. Two snapshot fields are new. `publication_time` keeps the exact source string, separate from the filename's retrieval time and each site's update time. `complete` remains null, even when counts agree. For example, replacing one ID can leave the row count unchanged while reducing the intersection across snapshots.

Negative availability is unknown and zero stays zero. An empty publication fails before selection. The Bottrop conflict fixture exercises 33 rows with 18 distinct IDs. The client preserves all rows and the trial rejects all 14 repeated IDs before filtering. The fixture is for validation only. No fallback, delivery or removal follows a failed or partial read.

## Reproduce with saved responses

Run this block from the repository root in Bash. Repeat the loop a few minutes apart, keeping the same scratch directory. The filename records UTC retrieval completion to the second.

```bash
scratch=$(mktemp -d)
base=https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter
for city in duesseldorf koeln; do
  mkdir -p "$scratch/$city"
  curl -fsS --max-time 30 "$base/parkplaetze-$city.json" -o "$scratch/$city.tmp" &&
    mv "$scratch/$city.tmp" "$scratch/$city/$(date -u +%Y%m%dT%H%M%SZ).json"
done
```

Replay one city at a time. The [offline example](../examples/nrw.py) writes one JSON line per snapshot with metrics and paired [catalog and observation records](formats.md). It never claims `complete: true`, writes a delivery or contacts a service.

```bash
for city in duesseldorf koeln; do
  uv run python -m examples.nrw "$city" "$scratch/$city/"*.json > "$scratch/$city.jsonl"
done
uv run python -m unittest tests.test_nrw
```

## Verify the bundled sample offline

The [saved responses and attribution](../tests/fixtures/nrw/) cover a separate two-poll sample per city on 2026-12-29 at 10:32–10:34 UTC. The original twelve responses per city were not included in #730. The table below can be reproduced independently of the earlier study.

```bash
for city in duesseldorf koeln; do
  uv run python -m examples.nrw --summary "$city" tests/fixtures/nrw/"$city"/*.json
done
```

| Metric | Düsseldorf | Köln |
| --- | ---: | ---: |
| Candidate rows without capacity / selected | 60 / 126 | 2 / 64 |
| Median age of dated free counts with capacity | 312.313 s | 598.9095 s |
| Older than 10 minutes | 0 / 58 | 29 / 62 |
| Changed free counts / comparable pairs | 0 / 29 | 0 / 31 |
| Clock regressions / comparable time pairs | 0 / 63 | 0 / 32 |

Use the same command with your own saved files for one city. The summary reports minimum and maximum source rows and reported counts, distinct IDs per type and the intersection of selected IDs across polls. It pools individual ages before taking the median. Missing counts still allow clock comparisons. A missing site breaks the sequence. Duplicate retrieval times are rejected.

## Original twelve-poll sample

Twelve successful retrievals per city, Düsseldorf first, on 2026-12-29 from 09:25 to 09:58 UTC. These irregular spot checks describe the sample only. A poll can repeat an earlier measurement.

| Metric | Düsseldorf | Köln |
| --- | ---: | ---: |
| Source rows per poll | 50–73 | 41 |
| Rows reporting free spaces per poll, before filtering | 27–41 | 41 |
| Distinct candidates (garage / P+R) | 41 / 22 | 32 / 0 |
| Present in every poll | 42 | 32 |
| Candidate rows with missing capacity / all candidate rows | 349 / 735 | 12 / 384 |
| Dated free counts with capacity | 363 | 372 |
| Median age across those readings | 295 s | 539 s |
| Older than 10 minutes | 0 / 363 | 139 / 372 |
| Free count changed / comparable consecutive pairs | 128 / 330 | 98 / 341 |
| Source time went backwards / comparable time pairs | 3 / 672 | 0 / 352 |

Age is retrieval time minus the site's `lastUpdate`. It measures the age of the source update, with no guarantee about the sensor. Compare the same full ID in adjacent responses only when both values exist. The change metric includes stale values. A fresh publication timestamp alone says nothing about a site's age.

## Düsseldorf

- The first 50 IDs were a subset of the next 73. A successful request alone is insufficient evidence of completeness. An absent row must never trigger a removal in this trial.
- Preserve the entire `id`, including spaces inside brackets. `1[PH 01 - Ratinger Tor]` and `1[PQu 01 - Altstadt]` share a numeric prefix. Exclude the six [districts](https://www.duesseldorf.de/verkehrsmanagement/mobil-in-duesseldorf/mit-dem-auto/parken-in-duesseldorf) to avoid double counting.
- From `carPark`, select P+R by `P+R` in the name or `Park and Ride` in the description (including Hilden S, Erkrath S and Ratingen Ost S). Only `67[P+R Wittlaer Nord]` supplied free counts. The catchment extends beyond the city. Resolve municipal scope before registration.
- Garage candidates use the `PH` label plus [Heerdt](https://www.parkhaus-heerdt.de/). Leave FLOAT and Neuss S pending access/type review. Hold back [PH 47 Rheinterrasse](https://www.parkplatz-dus.de/), a surface lot, and PH 26 Luisenstraße, where capacity changed from 350 to 5,452 and back between 09:29 and 09:40 UTC. Do not infer a corrected capacity.
- At 09:43:04 UTC Ratinger Tor reported 179 free as of 09:37:44.960. At 09:46:18 it omitted the count and reverted to 09:00:10.004. Retaining the newer reading keeps 179 temporarily, then hides it by 09:49:11 even though retrievals succeeded.

## Köln

- Select `carPark` rows with `PH` and two digits, plus `D_P001`, `D_P002`, `D_P004` and `D_P006`. Leave `D_P003` pending public access verification. The [municipal inventory](https://www.stadt-koeln.de/leben-in-koeln/verkehr/parken/parkhaeuser/) lists the seven stadium lots separately from Stadion P2 P+R, which was absent. Exclude the event lots even when their closed rows show positive counts.
- Hold back `PH03` (Groß Sankt Martin). Both its description and the city list a closure, yet the first snapshot reported open with 48 free. `PH01` reported zero free without capacity. `PH33` and `PH38` stayed stale. At 09:39:58 UTC all 41 source counts were older than ten minutes.

## Interpretation and reuse

Both lists share the same sorted source IDs. Only the observations carry general counts. Preserve zero free with known capacity, suppress free counts without a positive capacity, and let an explicit closure take precedence over counts. No count describes accessible bays. `source_state=ok` means the saved source record decoded successfully. Missing measurement times remain unknown. [Core](https://github.com/NIPKaart/core/blob/main/docs/adr/0007-offstreet-live-data-is-facility-wide-and-freshness-aware.md) owns freshness and replacement of older readings. The age metric never rewrites a source timestamp or claims live availability.

The figures above are filtered and aggregated from MOBIDROM's Parking Light responses. A production proposal would still need independent evidence of complete selections under [#733](https://github.com/NIPKaart/offstreet-parking/issues/733), stable identity across renames and source review in core.

- Stadt Düsseldorf, [Parkplätze Düsseldorf](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-duesseldorf), [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0).
- Stadt Köln, [Parkplätze Köln](https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/parkplaetze-koeln), [Datenlizenz Deutschland – Zero – Version 2.0](https://www.govdata.de/dl-de/zero-2-0).
