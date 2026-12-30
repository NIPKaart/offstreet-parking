"""Common dataset selection for local commands and R2 delivery."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.datasets import DATASETS, KINDS

if TYPE_CHECKING:
    import argparse


def add_selection(parser: argparse.ArgumentParser, *, required: bool = True) -> None:
    """Resolve either a stable dataset code or a legacy alias to one registry key."""
    aliases = {dataset.code: city for city, dataset in DATASETS.items()}
    group = parser.add_mutually_exclusive_group(required=required)
    group.add_argument("--dataset", choices=aliases)
    group.add_argument("--city", choices=DATASETS, help="Legacy dataset alias")
    parser.add_argument("--kind", choices=KINDS, default="catalog")
    parser.set_defaults(aliases=aliases)


def selection(args: argparse.Namespace) -> str | None:
    """Allow omitted selections only for legacy batch collection."""
    return args.aliases[args.dataset] if args.dataset else args.city
