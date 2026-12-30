"""Validate or export one complete offstreet delivery locally."""

import argparse
import asyncio
from pathlib import Path

from app.cli import add_selection, selection
from app.datasets import DATASETS
from app.export import collect_catalog, encode, write_payload
from app.observations import collect_observations
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError


def configure(parser: argparse.ArgumentParser, *, validate: bool = False) -> None:
    """Local commands accept saved publications and never take R2 options."""
    add_selection(parser)
    parser.add_argument(
        "--snapshot", type=Path, help="Raw MOBIDROM YYYYMMDDTHHMMSSZ.json"
    )
    if validate:
        parser.set_defaults(output=None)
    else:
        parser.add_argument("--output", required=True, type=Path)


def run(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """Use the same bounded serialization for validation and atomic export."""
    city = selection(args)
    dataset = DATASETS[city]
    if args.kind == "observations" and not dataset.supports_observations:
        parser.error(f"{dataset.code} does not support observations")
    if args.snapshot and not issubclass(dataset.source, MobidromCatalog):
        parser.error("Snapshot replay requires a MOBIDROM dataset")
    fetch = collect_observations if args.kind == "observations" else collect_catalog
    try:
        if (
            args.snapshot
            and args.output
            and args.snapshot.resolve() == args.output.resolve()
        ):
            parser.error("--output must differ from --snapshot")
        payload = asyncio.run(fetch(city, args.snapshot))
        if args.output:
            write_payload(payload, args.output)
        else:
            encode(payload)
    except TimeoutError:
        parser.exit(1, f"{dataset.code} {args.kind} timed out\n")
    except (SourceError, OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"{dataset.code} {args.kind} failed: {error}\n")
    summary = f"{payload['source_count']} {args.kind} records for {dataset.code}"
    print(
        f"Exported {summary} to {args.output}."
        if args.output
        else f"Validated {summary}."
    )
    return 0


def main() -> None:
    """Keep the original standalone local export command."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    configure(parser)
    run(parser, parser.parse_args())


if __name__ == "__main__":
    main()
