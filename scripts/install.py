#!/usr/bin/env python3
"""Link this local plugin/skills repository into one or more AI agents."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from plugin_repo import AGENT_TARGETS, sync_targets

REPO_ROOT = Path(__file__).resolve().parent.parent


def build_parser() -> argparse.ArgumentParser:
    choices = [*(t.id for t in AGENT_TARGETS), "all"]
    parser = argparse.ArgumentParser(
        description="Link oh-my-agents locally into supported AI agent directories.",
    )
    parser.add_argument(
        "-t",
        "--target",
        action="append",
        choices=choices,
        help="Target agent (repeatable; defaults to all).",
    )
    parser.add_argument("-u", "--uninstall", action="store_true", help="Remove managed symlinks.")
    parser.add_argument("-n", "--dry-run", action="store_true", help="Preview changes without modifying disk.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    targets = args.target or ["all"]
    actions = sync_targets(REPO_ROOT, targets, uninstall=args.uninstall, dry_run=args.dry_run)

    prefix = "[dry-run] " if args.dry_run else ""
    for action in actions:
        suffix = f" ({action.detail})" if action.detail else ""
        print(f"{prefix}[{action.target_id}] {action.kind}: {action.destination} -> {action.source}{suffix}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
