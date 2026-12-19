#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import sys

from domain import PluginRepository

REPO = PluginRepository(Path(__file__).resolve().parent.parent)


def main() -> int:
    result = REPO.validate()
    if result.components:
        print("components:", " · ".join(f"{k} {v}" for k, v in sorted(result.components.items())))
    if not result.ok:
        for f in result.findings:
            print(f"ERROR [{f.severity}] {f.file}: {f.message}", file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
