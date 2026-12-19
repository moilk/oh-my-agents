#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from domain import PluginRepository

REPO = PluginRepository(Path(__file__).resolve().parent.parent)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bump SemVer across all plugin manifests.")
    parser.add_argument("version")
    args = parser.parse_args(argv)

    try:
        updated = REPO.release(args.version)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Released {args.version} ({len(updated)} manifests updated)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
