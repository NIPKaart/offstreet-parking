"""Inspect offstreet datasets, validate or export locally, or deliver to private R2."""

import argparse
import sys

import collector
import export
from app.datasets import DATASETS
from collector import main as collect


def list_datasets() -> int:
    """Show adapter support and delivery state without instantiating adapters."""
    print("dataset\tcity\tcatalog\tobservations")
    for city, dataset in DATASETS.items():
        catalog = "enabled" if dataset.catalog_enabled else "local-only"
        observations = "enabled" if dataset.observations_enabled else "local-only"
        if not dataset.supports_observations:
            observations = "unsupported"
        print(f"{dataset.code}\t{city}\t{catalog}\t{observations}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Keep offline help as the default and preserve legacy collector options."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments and arguments[0].split("=")[0] in {"--city", "--kind", "--directory"}:
        return collect(arguments)
    parser = argparse.ArgumentParser(
        description=__doc__,
        allow_abbrev=False,
        epilog="Use --dataset CODE or --city ALIAS and --kind catalog|observations.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List datasets and delivery states offline")
    validate = commands.add_parser(
        "validate", help="Check a local delivery in memory", allow_abbrev=False
    )
    export.configure(validate, validate=True)
    local = commands.add_parser(
        "export", help="Write a local JSON file", allow_abbrev=False
    )
    export.configure(local)
    delivery = commands.add_parser(
        "collect", help="Deliver one enabled dataset to R2", allow_abbrev=False
    )
    collector.configure(delivery)
    args = parser.parse_args(arguments or ["--help"])
    if args.command == "list":
        return list_datasets()
    if args.command == "collect":
        return collector.deliver(delivery, args)
    return export.run(validate if args.command == "validate" else local, args)


if __name__ == "__main__":
    raise SystemExit(main())
