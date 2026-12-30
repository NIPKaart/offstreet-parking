#!/usr/bin/env python
"""Compatibility entry point for the original script and batch options."""

import sys

from app.cli import app
from app.cli.options import invoke
from collector import main as collect


def main(argv: list[str] | None = None) -> int:
    """Keep offline help as the default and preserve legacy collector options."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments and arguments[0].split("=")[0] in {"--city", "--kind", "--directory"}:
        return collect(arguments)
    return invoke(app, arguments or ["--help"])


if __name__ == "__main__":
    raise SystemExit(main())
