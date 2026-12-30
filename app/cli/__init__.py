"""Inspect offstreet datasets, validate or export locally, or deliver to private R2."""

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from app.cli.display import show_info, show_list, summary
from app.cli.options import City, Code, DatasetArg, Directory, Kind, invoke, selection
from app.datasets import DATASETS, cities_for
from app.delivery import ConfigurationError, deliver
from app.local import prepare
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError

app = typer.Typer(
    help=__doc__,
    pretty_exceptions_enable=False,
    epilog="Use DATASET or --city ALIAS. Select a stream with --kind.",
)
Snapshot = Annotated[
    Path | None, typer.Option(help="Replay raw MOBIDROM YYYYMMDDTHHMMSSZ.json offline.")
]


@app.command("list")
def list_datasets(
    *,
    country: Annotated[
        str | None,
        typer.Option("--country", "-c", help="Filter by two-letter country code."),
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print a JSON array for scripts.")
    ] = False,
) -> None:
    """List dataset aliases and stream states offline."""
    countries = {item.description.country for item in DATASETS.values()}
    if country is not None and country.upper() not in countries:
        msg = f"Choose from {', '.join(sorted(countries))}."
        raise typer.BadParameter(msg, param_hint="--country")
    rows = [
        summary(alias, item)
        for alias, item in DATASETS.items()
        if country is None or item.description.country == country.upper()
    ]
    if as_json:
        typer.echo(json.dumps(rows, ensure_ascii=False))
        return
    show_list(rows)


@app.command()
def info(code: DatasetArg = None, dataset: Code = None, city: City = None) -> None:
    """Inspect source, licence and delivery settings offline."""
    alias = selection(dataset, city, code)
    show_info(alias, DATASETS[alias])


def local(alias: str, kind: str, snapshot: Path | None, output: Path | None) -> None:
    """Check local options and report failures without a traceback."""
    item = DATASETS[alias]
    if kind == "observations" and not item.supports_observations:
        msg = f"{item.code} does not support observations"
        raise typer.BadParameter(msg)
    if snapshot and not issubclass(item.source, MobidromCatalog):
        msg = "Snapshot replay requires a MOBIDROM dataset"
        raise typer.BadParameter(msg)
    try:
        if snapshot and output and snapshot.resolve() == output.resolve():
            msg = "--output must differ from --snapshot"
            raise typer.BadParameter(msg)
        count = asyncio.run(prepare(alias, kind, snapshot, output))
    except (SourceError, OSError, ValueError, TypeError, KeyError) as error:
        reason = "timed out" if isinstance(error, TimeoutError) else f"failed: {error}"
        Console(stderr=True, markup=False).print(
            f"{item.code} {kind} {reason}", style="red"
        )
        raise typer.Exit(1) from error
    label = "observations" if kind == "observations" else "catalog records"
    records = f"{count} {label} for {item.code}"
    typer.echo(
        f"Exported {records} to {output}." if output else f"Validated {records}."
    )


@app.command()
def validate(
    code: DatasetArg = None,
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Validate a delivery in memory without writing files or contacting R2."""
    local(selection(dataset, city, code), kind, snapshot, None)


@app.command()
def export(  # noqa: PLR0913 - keep both legacy dataset options
    *,
    output: Annotated[
        Path, typer.Option("--output", "-o", help="Destination JSON file.")
    ],
    code: DatasetArg = None,
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Write a verified local JSON file atomically without contacting R2."""
    local(selection(dataset, city, code), kind, snapshot, output)


@app.command("collect")
def collect(
    code: DatasetArg = None,
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    directory: Directory = Path("/data"),
) -> None:
    """Deliver one enabled dataset to private R2."""
    run_delivery(selection(dataset, city, code), kind, directory)


legacy = typer.Typer(add_completion=False, pretty_exceptions_enable=False)


@legacy.command()
def batch(
    directory: Directory = Path("/data"),
    kind: Kind = "catalog",
    dataset: Code = None,
    city: City = None,
) -> None:
    """Deliver one dataset or all enabled datasets for the selected stream."""
    selected = None if dataset is None and city is None else selection(dataset, city)
    run_delivery(selected, kind, directory)


def run_delivery(selected: str | None, kind: str, directory: Path) -> None:
    """Reject disabled streams before touching credentials or pending files."""
    cities = cities_for(kind)
    if selected is not None:
        if selected not in cities:
            msg = f"{DATASETS[selected].code} delivery disabled for {kind}"
            raise typer.BadParameter(msg)
        cities = [selected]
    if cities:
        try:
            failed = deliver(cities, kind, directory)
        except ConfigurationError as error:
            raise typer.BadParameter(str(error)) from error
        if failed:
            raise typer.Exit(1)


def main() -> int:
    """Show help unless a command is explicitly requested."""
    return invoke(app, sys.argv[1:] or ["--help"])
