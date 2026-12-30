"""Compatibility entry point for local export."""

import sys

from main import main

if __name__ == "__main__":
    raise SystemExit(main(["export", *sys.argv[1:]]))
