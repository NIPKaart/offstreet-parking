# Operations

How the collector runs and delivers. The formats are in [formats.md](formats.md).

## Delivery status

Track evidence per dataset and stream. Leave unverified steps unknown.

| Stage | Evidence |
| --- | --- |
| Implemented | Adapter and selection in the [registry](../app/datasets.py) at a specific commit. Check `offstreet info` and stream support in `offstreet list`. |
| Locally validated | Record the commit, command, fixture or live retrieval time (UTC), counts and test result. Replay only verifies the saved input. |
| Enabled | `uv run offstreet list --json` reports `enabled` in that revision. This permits scheduled R2 delivery without proving deployment. |
| Accepted in production | Record the deployed revision, R2 object, core import, source approval, review and publication in [NIPKaart/core#1303](https://github.com/NIPKaart/core/issues/1303). Verify observation processing separately when applicable. |

## Dataset commands

Run `uv run offstreet` for help. The offline list shows each dataset code, its municipality and the state of each stream. An `enabled` stream allows private R2 delivery, `local-only` allows validation and export, and `unsupported` means the adapter cannot produce that stream.

```sh
uv run offstreet list
uv run offstreet list -c DE --json
uv run offstreet info de-bielefeld-garages
uv run offstreet export de-dortmund-pr --snapshot tests/fixtures/nrw/dortmund-pr/20261230T012602Z.json -o /tmp/dortmund-pr.json
uv run offstreet validate de-wuppertal-garages -k observations \
  --snapshot tests/fixtures/nrw/wuppertal/20261229T234144Z.json
```

For optional dataset completion in a Bash session, run the following from the repository root. Type `offstreet validate de-ko` and press Tab to complete either Köln selection. Completion reads only the local registry.

```bash
uv sync --locked
source .venv/bin/activate
source <(offstreet --show-completion)
```

Pass the dataset code after the command. Short options include `-c` for `--country`, `-k` for `--kind` and `-o` for `--output`. The default `--kind` is `catalog`. The `validate` and `export` commands fetch the source unless given a raw MOBIDROM publication named `YYYYMMDDTHHMMSSZ.json`. Use a file from the selected feed. Replay takes the UTC retrieval time from the filename and the feed URL from the registration. It cannot independently establish provenance. Neither command accesses R2. Validation runs the same size and serialization checks in memory. Export replaces the destination only after success.

## Add a source

1. Review the exact selection, stable IDs, bounds, overlap and reuse rights. Register the original publisher, URL, licence, terms, required attribution and changes. Document limits and dated evidence in the [source notes](sources.md) linked to the adapter.
2. Keep HTTP and parsing in the source package. Pin its version in `pyproject.toml` and update `uv.lock`. Put selection and mapping in a [country adapter](../app/adapters/), sharing provider logic in [providers](../app/providers/). Implement async `collect()` for a complete catalog. Add async `observe()` only for verified observations. Preserve unknown measurements and times.
3. Add a unique dataset code and source URL/selection pair to [DATASETS](../app/datasets.py). New datasets default to `candidate` for local validation and export. A `rejected` dataset is also blocked from local CLI retrieval. Both states block scheduling, manual delivery and retries. Leave observations off by default. Check `list` and `info`, then validate and export each supported stream locally.
4. Reuse the reviewed MOBIDROM fixture for the feed or pin a new UTC-named publication in [PUBLICATIONS](../tests/samples.py). For another provider, supply its response in [offline_dataset](../tests/conftest.py). Run `uv run python -m pytest tests/test_snapshots.py --snapshot-update` and review the diff for IDs, coordinates, attribution, counts and unknowns versus zero. Run `uv run python -m pytest` without updating snapshots.
5. Apply the [shared admission policy](https://github.com/NIPKaart/core/blob/main/docs/development/integration-contracts.md#admission-policy-for-external-parking-data) here. Record evidence, reuse rights and the decision in the source issue or PR. Set `admission="active"` only after catalog acceptance. Set `observations_enabled=True` only after separate review of `observe()`, measurement times and polling limits. Check pending files, rebuild the services and verify the expected R2 keys for each stream. Track production acceptance separately.

## Delivery

`uv run offstreet collect de-koeln-contipark --directory /data` **uploads to private R2**. Select one registered dataset explicitly. Replay is unavailable for delivery. Exit codes are 0 for success, 1 for a runtime failure (including a source timeout) and 2 for invalid arguments or disabled delivery.

| Stream | Default cadence | R2 key |
| --- | --- | --- |
| Catalog | Daily | `offstreet/<dataset>/<delivery_id>.json` |
| Observations | Every 2 minutes | `offstreet-observations/<dataset>/<YYYYMMDDTHHMMSSZ>-<delivery_id>.json` |

## Scheduling

```bash
docker compose config --quiet
docker compose up -d --build
```

`compose.yaml` runs two independent services on one volume. Each has its own lock and a deadline for each run:

- `collector`: all active catalogs every `COLLECTOR_INTERVAL_SECONDS` (default 86,400); retries after at most 5 minutes.
- `observations`: explicitly enabled observations every `OBSERVATION_INTERVAL_SECONDS` (default 120).

The image entry point is `offstreet`. Each service runs `schedule` and starts one finite `offstreet collect DATASET --kind STREAM` command per enabled dataset, with a separate retry deadline per dataset and a shared-volume lock per stream. Catalog pending/last files remain under their dataset folders; Amsterdam's existing paths stay intact. Disabling a dataset leaves its pending files untouched.

### Recovery and rollback

Deploy the image and Compose file from the same revision. The catalog scheduler holds `/data/scheduler.lock` and allows 300 seconds per dataset. Observations use `/data/observations-scheduler.lock` and 90 seconds. A failed dataset retries after the shorter of its interval and 300 seconds. A stream with no enabled datasets waits for shutdown.

1. Inspect `docker compose logs collector observations` for the dataset code. Stop the affected service before intervening. Keep the existing `collector-data` volume mounted at `/data`.
2. Fix the source or credentials, then restart the service. When changing a registration, rebuild and recreate the affected services. To stop one catalog, revert its registration and redeploy. Keep pending files intact. Restoring the same registration retries its pending catalog before fetching a new one.
3. For rollback, stop both services and restore the previous image **and** its matching Compose file. Reuse the same Compose project and volume. Never run `down -v` or remove pending files. Verify the original delivery ID in the logs and check that Amsterdam still uses `/data/nl-amsterdam-garages/` for `pending.json`, `last.json` and `delivery.lock`.

## R2 delivery

Deliver to the existing private EU bucket `nipkaart-imports`, next to the municipal collector's `municipal/` prefix. Reuse the municipal collector's R2 token (Object Read & Write, scoped to that bucket) and enter it in `.env` (see `.env.example`). The collector itself never overwrites or deletes objects. Core reads with its existing credentials.

```bash
uv run --env-file .env offstreet collect nl-amsterdam-garages --directory /tmp/offstreet
uv run --env-file .env offstreet collect nl-amsterdam-garages --kind observations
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
