"""Offline views of dataset metadata and stream support."""

from typing import TYPE_CHECKING

from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text

if TYPE_CHECKING:
    from app.datasets import Dataset


def summary(dataset: Dataset) -> dict[str, str]:
    """Describe support and delivery independently for both streams."""
    catalog = "enabled" if dataset.enabled_for("catalog") else dataset.admission
    observations = "enabled" if dataset.enabled_for("observations") else "local-only"
    if dataset.admission != "active":
        observations = dataset.admission
    return {
        "dataset": dataset.code,
        "municipality": dataset.description.municipality_name,
        "country": dataset.description.country,
        "catalog": catalog,
        "observations": observations
        if dataset.supports_observations
        else "unsupported",
    }


def state(value: str) -> Text:
    """Keep state labels readable even with colour disabled."""
    styles = {
        "enabled": "green",
        "local-only": "yellow",
        "unsupported": "dim",
        "candidate": "yellow",
        "rejected": "red",
    }
    return Text(value, style=styles[value])


def show_list(rows: list[dict[str, str]]) -> None:
    """Switch to stacked rows before codes or statuses would be truncated."""
    console = Console()
    table = Table(
        "Dataset",
        "Municipality",
        "Country",
        "Catalog",
        "Observations",
        header_style="bold cyan",
        box=box.SIMPLE,
        collapse_padding=True,
    )
    for row in rows:
        table.add_row(
            row["dataset"],
            row["municipality"],
            row["country"],
            state(row["catalog"]),
            state(row["observations"]),
        )
    for column in table.columns:
        column.overflow = "fold"
    if console.width >= 80:
        console.print(table)
        return
    for row in rows:
        console.print(row["dataset"], style="bold cyan")
        console.print(f"{row['country']} · {row['municipality']}")
        console.print(
            "Catalog",
            state(row["catalog"]),
            "· Observations",
            state(row["observations"]),
        )
        console.print()


def show_info(dataset: Dataset) -> None:
    """Group registered source, reuse terms and delivery settings."""
    console = Console(markup=False, highlight=False)
    source = dataset.description
    row = summary(dataset)
    console.print(dataset.code, style="bold cyan")
    console.print(f"{source.municipality_name} · {source.country}")
    sections = {
        "Source": {
            "Name": source.name,
            "Publisher": source.publisher,
            "Selection": dataset.selection,
            "URL": source.source_url,
        },
        "Licence": {
            "Licence": source.licence or "Unknown",
            "Terms": source.terms_url,
            "Attribution": source.attribution,
        },
        "R2 delivery": {
            "Catalog": state(row["catalog"]),
            "Observations": state(row["observations"]),
        },
    }
    for title, fields in sections.items():
        console.print()
        console.print(title, style="bold")
        table = Table.grid(padding=(0, 2))
        table.add_column(style="cyan")
        table.add_column(overflow="fold")
        for key, value in fields.items():
            table.add_row(key, value)
        console.print(table)
