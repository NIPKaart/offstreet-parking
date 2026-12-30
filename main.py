#!/usr/bin/env python
"""Inspect offstreet datasets, validate or export locally, or deliver to private R2."""

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich import box
from rich.console import Console
from rich.table import Table

from app.cli import City, Code, Directory, Kind, invoke, selection
from app.datasets import DATASETS, Dataset
from app.local import prepare
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError
from collector import main as collect
from collector import run_delivery

app = typer.Typer(
    help=__doc__,
    pretty_exceptions_enable=False,
    epilog="Use --dataset CODE or --city ALIAS and --kind catalog|observations.",
)
Snapshot = Annotated[
    Path | None, typer.Option(help="Replay raw MOBIDROM YYYYMMDDTHHMMSSZ.json offline.")
]


def summary(alias: str, dataset: Dataset) -> dict[str, str]:
    """Describe support and delivery independently for both streams."""
    observations = "enabled" if dataset.observations_enabled else "local-only"
    return {
        "dataset": dataset.code,
        "city": alias,
        "country": dataset.description.country,
        "catalog": "enabled" if dataset.catalog_enabled else "local-only",
        "observations": observations
        if dataset.supports_observations
        else "unsupported",
    }


@app.command("list")
def list_datasets(
    *,
    country: Annotated[
        str | None, typer.Option(help="Filter by two-letter country code.")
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
    table = Table(
        "Dataset",
        "City alias",
        "Country",
        "Catalog",
        "Observations",
        header_style="bold cyan",
        box=box.SIMPLE,
        collapse_padding=True,
    )
    for row in rows:
        table.add_row(*row.values())
    Console().print(table)


@app.command()
def info(dataset: Code = None, city: City = None) -> None:
    """Show registered source, licence, selection and stream states offline."""
    alias = selection(dataset, city)
    item = DATASETS[alias]
    source = item.description
    fields = {
        **summary(alias, item),
        "municipality": source.municipality_name,
        "selection": item.selection,
        "source": source.name,
        "publisher": source.publisher,
        "url": source.source_url,
        "licence": source.licence or "Unknown",
        "terms": source.terms_url,
        "attribution": source.attribution,
    }
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold cyan")
    table.add_column(overflow="fold")
    for key, value in fields.items():
        table.add_row(key.capitalize(), value)
    Console(markup=False, highlight=False).print(table)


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
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Validate a delivery in memory without writing files or contacting R2."""
    local(selection(dataset, city), kind, snapshot, None)


@app.command()
def export(
    output: Annotated[Path, typer.Option(help="Destination JSON file.")],
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Write a verified local JSON file atomically without contacting R2."""
    local(selection(dataset, city), kind, snapshot, output)


@app.command("collect")
def deliver(
    dataset: Code = None,
    city: City = None,
    kind: Kind = "catalog",
    directory: Directory = Path("/data"),
) -> None:
    """Deliver one enabled dataset to private R2."""
    run_delivery(selection(dataset, city), kind, directory)


def main(argv: list[str] | None = None) -> int:
    """Keep offline help as the default and preserve legacy collector options."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments and arguments[0].split("=")[0] in {"--city", "--kind", "--directory"}:
        return collect(arguments)
    return invoke(app, arguments or ["--help"])


if __name__ == "__main__":
    raise SystemExit(main())
