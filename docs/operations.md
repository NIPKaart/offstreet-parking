# Operations

How the collector runs and delivers. The formats are in [formats.md](formats.md).

## Dataset commands

Run `uv run offstreet` for help. The offline list shows each dataset code, its legacy alias and the state of each stream. An `enabled` stream allows private R2 delivery, `local-only` allows validation and export, and `unsupported` means the adapter cannot produce that stream.

```sh
uv run offstreet list
uv run offstreet list -c DE --json
uv run offstreet info de-bielefeld-garages
uv run offstreet validate de-bielefeld-garages
uv run offstreet export de-dortmund-pr -o /tmp/dortmund-pr.json
uv run offstreet validate de-wuppertal-garages -k observations \
  --snapshot tests/fixtures/nrw/wuppertal/20261229T234144Z.json
```

Use `list --json` for scripts. Each object has `dataset`, `city` (legacy alias), `country`, `catalog` and `observations`. The optional country filter accepts registered two-letter codes, ignoring case. Use `info` to check the registered selection, publisher, source URL, licence, terms and attribution offline. These commands describe the registry and do not verify live source health.

For optional dataset completion in a Bash session, run the following from the repository root. Type `offstreet validate de-ko` and press Tab to complete either Köln selection. Completion reads only the local registry.

```bash
uv sync --locked
source .venv/bin/activate
source <(offstreet --show-completion)
```

Pass the dataset code after the command. The compatibility options `--dataset CODE` and `--city ALIAS` also work. Choose exactly one form. Short options include `-c` for `--country`, `-k` for `--kind` and `-o` for `--output`. The default `--kind` is `catalog`. The `validate` and `export` commands fetch the source unless given a raw MOBIDROM publication named `YYYYMMDDTHHMMSSZ.json`. Use a file from the selected feed. Replay takes the UTC retrieval time from the filename and the feed URL from the registration. It cannot independently establish provenance. Neither command accesses R2. Validation runs the same size and serialization checks in memory. Export replaces the destination only after success.

## Delivery

`uv run offstreet collect de-koeln-contipark --directory /data` **uploads to private R2**. Select one enabled dataset explicitly. Replay is unavailable for delivery. Exit codes are 0 for success, 1 for a runtime failure (including a source timeout) and 2 for invalid arguments or disabled delivery.

The standalone `export.py` and `collector.py` commands remain available. Legacy `main.py --city hamburg --kind observations` still invokes the collector. Without a selector, `collector.py` and legacy `main.py --kind catalog` run all enabled datasets for that stream, continue after individual failures and return a nonzero exit if any failed.

| Stream | Default cadence | R2 key |
| --- | --- | --- |
| Catalog | Daily | `offstreet/<dataset>/<delivery_id>.json` |
| Observations | Every 2 minutes | `offstreet-observations/<dataset>/<YYYYMMDDTHHMMSSZ>-<delivery_id>.json` |

## Scheduling

```bash
docker compose up -d
```

`compose.yaml` runs two independent services on one volume. Each has its own lock and a deadline for each run:

- `collector`: Amsterdam, Hamburg, Gent, Dortmund and both Köln catalogs, every `COLLECTOR_INTERVAL_SECONDS` (default 86,400); retries after at most 5 minutes.
- `observations`: Amsterdam, Hamburg and Gent observations, every `OBSERVATION_INTERVAL_SECONDS` (default 120).

Each scheduler starts one finite command per eligible dataset, with a separate retry deadline per dataset and a shared-volume lock per stream. Catalog pending/last files remain under their dataset folders; Amsterdam's existing paths stay intact. A failed Hamburg command does not prevent the scheduler from trying Amsterdam and cannot replace its pending catalog.

### Catalog-only registration

All adapters are listed in [DATASETS](../app/datasets.py). Local catalog export works for every entry. Both R2 settings default to off. Set `catalog_enabled=True` to schedule and permit catalog delivery. The register derives `supports_observations` from the [adapter contract](../app/adapters/__init__.py). An adapter implementing async `observe()` can export observations locally even when delivery is disabled. Enabling their delivery requires that capability, an enabled catalog and `observations_enabled=True`. These settings stay out of delivery payloads.

For example, `uv run python export.py --city bielefeld --output /tmp/bielefeld.json` writes a local catalog. The corresponding `collector.py --city bielefeld` request fails before accessing credentials or pending files while delivery is disabled.

The scheduler reads the collector command's `--kind` (default `catalog`). A catalog-only source has no observation process, retry deadline or observation object. A scheduler with no eligible sources waits for shutdown. One-shot batch collection exits successfully for an empty stream. Explicit observation requests for a catalog-only source fail before fetching or uploading.

Dortmund delivers a daily catalog of 13 garages. Check it locally with `uv run python export.py --city dortmund --output /tmp/dortmund.json`. After deployment, verify `offstreet/de-dortmund-garages/` and confirm there are no corresponding observation objects. Review this source separately from the municipal disabled-parking dataset.

Köln has two independent catalog jobs. Run `uv run python export.py --city koeln --output /tmp/koeln.json` and `uv run python export.py --city koeln-contipark --output /tmp/koeln-contipark.json` to verify them locally. After deployment, check the separate `offstreet/de-koeln-garages/` and `offstreet/de-koeln-contipark/` prefixes. Expect no matching observation objects. Review each source and catalog separately in core.

Bielefeld, Dortmund P+R, Düsseldorf and Wuppertal have both delivery settings off. Keep the adapters in the application because Docker excludes `examples/`. Review each stream before enabling it. Check existing pending files before reactivation. Rebuild and recreate both services after registry changes. Verify the catalog key, absence of observation uploads for the new dataset and normal observation delivery for existing sources. Core approval is separate.

On 2026-09-28 Amsterdam's observations had a median age of ~40 seconds (range 17 seconds to 5 minutes), so the feed refreshes about once a minute. Existing jobs and legacy data are not touched.

Hamburg now delivers original source IDs plus same-fetch identity claims in version-3 observations; no reviewed collector-side registry is needed. Deploy the compatible core consumer before this producer. Core may apply unambiguous observations to published facilities without staging a catalog import per refresh; new/ambiguous facilities still require catalog review. Daily catalogs and two-minute observations keep their separate schedules. Immutable pending catalogs still retry their original bytes before new source retrieval.

## R2 delivery

Deliver to the existing private EU bucket `nipkaart-imports`, next to the municipal collector's `municipal/` prefix. Reuse the municipal collector's R2 token (Object Read & Write, scoped to that bucket) and enter it in `.env` (see `.env.example`). The collector itself never overwrites or deletes objects. Core reads with its existing credentials.

```bash
uv run --env-file .env python collector.py --city amsterdam --directory /tmp/offstreet
uv run --env-file .env python collector.py --city amsterdam --kind observations
```

Every upload is one `PutObject` with `If-None-Match: *` and a SHA-256 checksum. If the object already exists, the upload only succeeds when the remote bytes are identical. The collector never deletes or overwrites objects.

- **Catalog:** first saved as `<directory>/nl-amsterdam-garages/pending.json`. After a failure, that same file is retried before anything new is fetched, and it moves to `last.json` once it is delivered. Do not edit or delete the pending file to recover.
- **Observations:** fetched and uploaded straight away, with no local state. A failure delivers nothing; the next run two minutes later is newer anyway.

## Retention

Set these two lifecycle rules on `nipkaart-imports` once, before the first delivery:

| Rule name | Prefix | Delete after | Why |
| --- | --- | --- | --- |
| `expire-offstreet-catalog` | `offstreet/` | 14 days | Gives recovery time beyond the 7-day Core outage window |
| `expire-offstreet-observations` | `offstreet-observations/` | 48 hours | Recent troubleshooting history; Core processes only the latest observation |

The trailing slash matters: `offstreet/` does not match `offstreet-observations/`. Never add a rule without a prefix, because it would also delete municipal deliveries.

**Dashboard:** R2 → `nipkaart-imports` → Settings → Object lifecycle rules. Add or edit the rule for each prefix. Enter the name and prefix, choose to delete objects after the number of days in the table, and save. Repeat for the second rule.

**To create missing rules with Wrangler** (after `npx wrangler login`; the bucket is in the EU jurisdiction):

```bash
npx wrangler r2 bucket lifecycle add nipkaart-imports expire-offstreet-catalog offstreet/ --expire-days 14 --jurisdiction eu
npx wrangler r2 bucket lifecycle add nipkaart-imports expire-offstreet-observations offstreet-observations/ --expire-days 2 --jurisdiction eu
npx wrangler r2 bucket lifecycle list nipkaart-imports --jurisdiction eu
```

The list should show both offstreet rules plus the [disabled-parking rules](https://github.com/NIPKaart/disabled-parking/blob/main/docs/collector.md#retention) for `municipal/` (30 days) and `proposals/` (14 days).

## Local export

Write one delivery to a file without R2 or core. A failed export keeps the previous file intact.

```bash
uv run python export.py --city amsterdam --output /tmp/catalog.json
uv run python export.py --city amsterdam --kind observations --output /tmp/observations.json
uv run python export.py --city hamburg --output /tmp/hamburg-catalog.json
uv run python export.py --city hamburg --kind observations --output /tmp/hamburg-observations.json
```

Gent reuses daily catalogs and two-minute observations. Deploy the core consumer/migration supporting `parking_lot` before enabling Gent; do not upload its new catalogs to an older consumer. The collector uses the exact published `odp-gent==1.0.0` version in `pyproject.toml` and `uv.lock`.

## Production activation

Core discovery and one-time source approval, record review and publication are separate steps. Production activation remains [core #1303](https://github.com/NIPKaart/core/issues/1303); successful local exports do not establish live R2 delivery or production acceptance.
