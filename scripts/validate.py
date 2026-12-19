#!/usr/bin/env python3
"""Validate manifests, skills, repository policies, and AGY plugin conformance."""

from __future__ import annotations

from pathlib import Path
import sys

from plugin_repo import (
    Finding,
    validate_agy_plugin,
    validate_manifests,
    validate_policies,
    validate_skills,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _report_section(title: str, findings: list[Finding]) -> int:
    print(f"==> {title}")
    if not findings:
        print("  OK")
        return 0
    for finding in findings:
        print(f"  ERROR [{finding.severity}] {finding.file}: {finding.message}", file=sys.stderr)
    return len(findings)


def main() -> int:
    errors = 0
    errors += _report_section("Manifests & SemVer alignment", validate_manifests(REPO_ROOT))
    errors += _report_section("Skills & relative links", validate_skills(REPO_ROOT))
    errors += _report_section("Repository policies (All English, No PII)", validate_policies(REPO_ROOT))

    agy_findings, components = validate_agy_plugin(REPO_ROOT)
    if components is None and not agy_findings:
        print("==> AGY plugin check")
        print("  SKIP (agy CLI not found)")
    else:
        if components is not None:
            summary = " · ".join(f"{k} {v}" for k, v in sorted(components.items()))
            print(f"==> AGY plugin check ({summary})")
        else:
            print("==> AGY plugin check")
        if not agy_findings:
            print("  OK")
        else:
            for finding in agy_findings:
                print(f"  ERROR [{finding.severity}] {finding.file}: {finding.message}", file=sys.stderr)
            errors += len(agy_findings)

    if errors:
        print(f"Validation failed with {errors} error(s).", file=sys.stderr)
        return 1

    print("All validations passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
