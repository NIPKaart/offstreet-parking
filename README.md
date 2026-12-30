<!--
*** To avoid retyping too much info. Do a search and replace for the following:
*** github_username, repo_name
-->

<!-- Banner -->
![alt Banner of the offstreet parking project](assets/banner_offstreet_parking.png)

<!-- PROJECT SHIELDS -->
[![GitHub Activity][commits-shield]][commits]
[![GitHub Last Commit][last-commit-shield]][commits]
[![Linting][linting-shield]][linting-url]

![Project Maintenance][maintenance-shield]
[![License][license-shield]](LICENSE.md)
[![Contributors][contributors-shield]][contributors-url]

[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]

## About

Collect Amsterdam car garages/P+R, Hamburg P+R, Gent garages/parking lots/P+R and selected garages in Köln and Dortmund for [NIPKaart][nipkaart] as two separate streams, delivered as JSON files to a private Cloudflare R2 bucket. Core picks them up from there. This collector has no core API or database credentials.

Catalogs describe facilities; observations carry source times, status and general availability. Enabled catalogs run daily. Only datasets with [observations enabled](docs/operations.md#catalog-only-registration) run the two-minute observation job.

## Documentation

- [Sources](docs/sources.md): source packages, selections, provenance and limits.
- [Delivery formats](docs/formats.md): envelopes, the source block, catalog and observation records, and validation rules.
- [Operations](docs/operations.md): scheduling, R2 delivery, retention and local export.

## Development

Use Python 3.14 and [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked --python 3.14
uv run python -m pytest -v
uv run pre-commit run --all-files
```

Pytest blocks Internet sockets and allows Unix sockets for asyncio. CI also starts pytest in a network namespace so child processes such as the installed CLI run offline.

The [contract tests](tests/test_contracts.py) run for every registered dataset and supported stream, including local-only exports. New MOBIDROM selections reuse the publication for their feed. For a new feed, pin the exact reviewed file in [PUBLICATIONS](tests/samples.py). For a new provider, supply its response through the [offline dataset fixture](tests/conftest.py). Keep reusable sample builders in [samples.py](tests/samples.py).

Review the source selection, terms, coordinates, IDs, counts and missing values before accepting snapshots. [Snapshot tests](tests/test_snapshots.py) check the observation envelope against the presence of identity records. The snapshot pins the exact format per dataset. Each failure case must preserve the previous export byte for byte. Invalid observations must also be rejected before upload.

Syrupy omits only generated delivery IDs and retrieval times. For an intentional change run `uv run python -m pytest tests/test_snapshots.py --snapshot-update`, review the diff in `tests/__snapshots__` and rerun the full suite without updating. CI never updates snapshots.

Source HTTP and parsing live in the universal packages; this collector selects and maps their records. Source packages are pinned to exact versions in `pyproject.toml` and `uv.lock`.

## Datasets

| Source | Selection |
| --- | --- |
| Amsterdam | Car garages and P+R |
| Hamburg | P+R |
| Gent | All facilities in the unified live feed |
| [Dortmund](docs/dortmund.md) | 13 municipal garages, catalog only |
| [Köln](docs/koeln.md) | 31 municipal garages, catalog only |
| [Köln · Contipark](docs/operators.md) | Six additional garages, catalog only |
| [Bielefeld](docs/bielefeld.md) | 16 garages, local catalog only |
| [Dortmund P+R](docs/nrw-pr.md) | Four facilities, local catalog only |
| [Düsseldorf](docs/duesseldorf.md) | 31 garages, local catalog and observations |
| [Wuppertal](docs/wuppertal.md) | Five garages, local catalog and observations |

Run `uv run offstreet list` offline to find a dataset code and its supported streams. Filter the list with `--country DE`, add `--json` for scripts or inspect attribution with `uv run offstreet info de-bielefeld-garages`. Use `validate` to check a delivery in memory, `export` to save a local file or `collect` to deliver an enabled stream to private R2. The two Compose services run `offstreet schedule` and select eligible datasets from the same register.

See [sources](docs/sources.md) for coverage and limitations, and [operations](docs/operations.md) for local exports and R2 commands.

## Contributing

Would you like to contribute to the development of this project? Then read the prepared [contribution guidelines](CONTRIBUTING.md) and go ahead!

Thank you for being involved! :heart_eyes:

## License

MIT License

Copyright (c) 2021-2024 Klaas Schoute

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

[nipkaart]: https://nipkaart.nl

<!-- MARKDOWN LINKS & IMAGES -->
[maintenance-shield]: https://img.shields.io/maintenance/yes/2024.svg
[contributors-shield]: https://img.shields.io/github/contributors/nipkaart/offstreet-parking.svg
[contributors-url]: https://github.com/nipkaart/offstreet-parking/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/nipkaart/offstreet-parking.svg
[forks-url]: https://github.com/nipkaart/offstreet-parking/network/members
[stars-shield]: https://img.shields.io/github/stars/nipkaart/offstreet-parking.svg
[stars-url]: https://github.com/nipkaart/offstreet-parking/stargazers
[issues-shield]: https://img.shields.io/github/issues/nipkaart/offstreet-parking.svg
[issues-url]: https://github.com/nipkaart/offstreet-parking/issues
[license-shield]: https://img.shields.io/github/license/nipkaart/offstreet-parking.svg
[commits-shield]: https://img.shields.io/github/commit-activity/y/nipkaart/offstreet-parking.svg
[commits]: https://github.com/nipkaart/offstreet-parking/commits/main
[last-commit-shield]: https://img.shields.io/github/last-commit/nipkaart/offstreet-parking.svg
[linting-shield]: https://github.com/NIPKaart/offstreet-parking/actions/workflows/linting.yaml/badge.svg
[linting-url]: https://github.com/NIPKaart/offstreet-parking/actions/workflows/linting.yaml

[pre-commit]: https://pre-commit.com
