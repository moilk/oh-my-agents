#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from domain import AGENT_TARGETS, PluginRepository

REPO = PluginRepository(Path(__file__).resolve().parent.parent)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Symlink oh-my-agents into local AI agent directories.")
    parser.add_argument("-t", "--target", action="append", choices=[*(t.id for t in AGENT_TARGETS), "all"])
    parser.add_argument("-u", "--uninstall", action="store_true")
    parser.add_argument("-n", "--dry-run", action="store_true")
    args = parser.parse_args(argv)

    prefix = "[dry-run] " if args.dry_run else ""
    for action in REPO.install(args.target or ["all"], uninstall=args.uninstall, dry_run=args.dry_run):
        detail = f" ({action.detail})" if action.detail else ""
        print(f"{prefix}[{action.target_id}] {action.kind}: {action.destination} -> {action.source}{detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
