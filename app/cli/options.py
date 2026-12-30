"""Shared Typer options and registry lookup for offstreet commands."""

from difflib import get_close_matches
from pathlib import Path
from typing import Annotated, Literal

import typer

from app.datasets import DATASETS


def dataset_codes(incomplete: str) -> list[str]:
    """Complete canonical codes directly from the current registry."""
    return sorted(d.code for d in DATASETS.values() if d.code.startswith(incomplete))


DatasetArg = Annotated[
    str | None,
    typer.Argument(
        metavar="DATASET",
        help="Dataset code from list.",
        autocompletion=dataset_codes,
    ),
]
Code = Annotated[
    str | None,
    typer.Option(
        "--dataset", help="Dataset code from list.", autocompletion=dataset_codes
    ),
]
City = Annotated[
    str | None, typer.Option("--city", help="Legacy alias instead of --dataset.")
]
Kind = Annotated[
    Literal["catalog", "observations"],
    typer.Option("--kind", "-k", help="Delivery stream."),
]
Directory = Annotated[Path, typer.Option(help="Local catalog delivery directory.")]


def selection(dataset: str | None, city: str | None, code: str | None = None) -> str:
    """Resolve exactly one unambiguous dataset before any I/O."""
    if code is not None:
        if dataset is not None or city is not None:
            msg = "Use the dataset argument on its own, without --dataset or --city."
            raise typer.BadParameter(msg)
        dataset = code
    if (dataset is None) == (city is None):
        msg = "Choose one dataset from list. Use its code or --city alias."
        raise typer.BadParameter(msg)
    if city is not None:
        if city not in DATASETS:
            msg = f"Unknown alias '{city}'. See list."
            raise typer.BadParameter(msg, param_hint="--city")
        return city
    for alias, item in DATASETS.items():
        if item.code == dataset:
            return alias
    codes = dataset_codes("")
    matches = dataset_codes(dataset)[:3] or get_close_matches(
        dataset, codes, n=2, cutoff=0.7
    )
    hint = f"Did you mean {' or '.join(matches)}?" if matches else "See list."
    msg = f"Unknown dataset '{dataset}'. {hint}"
    raise typer.BadParameter(msg, param_hint="DATASET")


def invoke(command: typer.Typer, argv: list[str] | None) -> int:
    """Preserve the script return codes for callers invoking main directly."""
    try:
        command(args=argv)
    except SystemExit as error:
        if error.code == 2:
            raise
        return int(error.code or 0)
    return 0
