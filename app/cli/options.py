"""Shared Typer options and registry lookup for offstreet commands."""

from difflib import get_close_matches
from pathlib import Path
from typing import Annotated, Literal

import typer

from app.datasets import DATASETS


def dataset_codes(incomplete: str) -> list[str]:
    """Complete canonical codes directly from the current registry."""
    return sorted(code for code in DATASETS if code.startswith(incomplete))


def check_code(value: str) -> str:
    """Reject unknown codes without silently selecting another dataset."""
    if value in DATASETS:
        return value
    matches = dataset_codes(value)[:3] or get_close_matches(
        value, DATASETS, n=2, cutoff=0.7
    )
    hint = f"Did you mean {' or '.join(matches)}?" if matches else "See offstreet list."
    msg = f"Unknown dataset '{value}'. {hint}"
    raise typer.BadParameter(msg)


DatasetArg = Annotated[
    str,
    typer.Argument(
        metavar="DATASET",
        help="Dataset code from list.",
        autocompletion=dataset_codes,
        callback=check_code,
    ),
]
Kind = Annotated[
    Literal["catalog", "observations"],
    typer.Option("--kind", "-k", help="Delivery stream."),
]
Directory = Annotated[Path, typer.Option(help="Local catalog delivery directory.")]
