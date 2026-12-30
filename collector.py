"""Compatibility entry point for scheduled and batch R2 delivery."""

from app.cli import legacy
from app.cli.options import invoke


def main(argv: list[str] | None = None) -> int:
    """Keep the original scheduler entry point."""
    return invoke(legacy, argv)


if __name__ == "__main__":
    raise SystemExit(main())
