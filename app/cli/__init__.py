"""Inspect offstreet datasets, validate or export locally, or deliver to private R2."""

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from app.cli.display import show_info, show_list, summary
from app.cli.options import DatasetArg, Directory, Kind  # noqa: TC001 - Typer
from app.datasets import DATASETS
from app.delivery import ConfigurationError, deliver
from app.local import prepare
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError
from app.scheduler import run_scheduler

app = typer.Typer(
    help=__doc__,
    pretty_exceptions_enable=False,
    epilog="Example: offstreet info de-bielefeld-garages",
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
    """List datasets and stream states offline."""
    countries = {item.description.country for item in DATASETS.values()}
    if country is not None and country.upper() not in countries:
        msg = f"Choose from {', '.join(sorted(countries))}."
        raise typer.BadParameter(msg, param_hint="--country")
    rows = [
        summary(item)
        for item in DATASETS.values()
        if country is None or item.description.country == country.upper()
    ]
    if as_json:
        typer.echo(json.dumps(rows, ensure_ascii=False))
        return
    show_list(rows)


@app.command()
def info(code: DatasetArg) -> None:
    """Inspect source, licence and delivery settings offline."""
    show_info(DATASETS[code])


def local(code: str, kind: str, snapshot: Path | None, output: Path | None) -> None:
    """Check local options and report failures without a traceback."""
    item = DATASETS[code]
    if item.admission == "rejected":
        msg = f"{code} is rejected"
        raise typer.BadParameter(msg)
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
        count = asyncio.run(prepare(code, kind, snapshot, output))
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
    code: DatasetArg,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Validate a delivery in memory without writing files or contacting R2."""
    local(code, kind, snapshot, None)


@app.command()
def export(
    output: Annotated[
        Path, typer.Option("--output", "-o", help="Destination JSON file.")
    ],
    code: DatasetArg,
    kind: Kind = "catalog",
    snapshot: Snapshot = None,
) -> None:
    """Write a verified local JSON file atomically without contacting R2."""
    local(code, kind, snapshot, output)


@app.command("collect")
def collect(
    code: DatasetArg,
    kind: Kind = "catalog",
    directory: Directory = Path("/data"),
) -> None:
    """Deliver one enabled dataset to private R2."""
    if not DATASETS[code].enabled_for(kind):
        msg = f"{code} delivery disabled for {kind}"
        raise typer.BadParameter(msg)
    try:
        if not deliver(code, kind, directory):
            raise typer.Exit(1)
    except ConfigurationError as error:
        raise typer.BadParameter(str(error)) from error


@app.command()
def schedule(
    kind: Kind,
    interval: Annotated[
        int, typer.Option(min=1, help="Seconds between successful runs.")
    ],
    timeout: Annotated[
        int, typer.Option(min=1, help="Deadline in seconds per dataset.")
    ],
    lock: Annotated[Path, typer.Option(help="Shared lock file for this stream.")],
) -> None:
    """Schedule enabled datasets for one stream until shutdown."""
    try:
        run_scheduler(kind, interval, timeout, lock)
    except OSError as error:
        typer.echo(f"Scheduler unavailable: {error}", err=True)
        raise typer.Exit(1) from error


def main() -> None:
    """Show help unless a command is explicitly requested."""
    app(args=sys.argv[1:] or ["--help"])
