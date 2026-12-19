#!/usr/bin/env python3
"""Bump the plugin SemVer version across all platform manifests atomically."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from plugin_repo import bump_version, validate_manifests

REPO_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Synchronize SemVer version across all plugin manifests.")
    parser.add_argument("version", help="New SemVer version (e.g. 0.2.0).")
    args = parser.parse_args(argv)

    try:
        updated = bump_version(REPO_ROOT, args.version)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    findings = validate_manifests(REPO_ROOT)
    if findings:
        for finding in findings:
            print(f"ERROR: {finding.file}: {finding.message}", file=sys.stderr)
        return 1

    print(f"Updated {len(updated)} manifests to {args.version}:")
    for rel in updated:
        print(f"  - {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
