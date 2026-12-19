#!/usr/bin/env bash
set -euo pipefail

readonly REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ERRORS=0

log() { printf '%s\n' "$*"; }

validate_manifests_and_skills() {
  python3 - "$REPO_ROOT" <<'PY'
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])

# Declarative manifest registry: (relative_path, version_accessor_or_None)
MANIFEST_SPECS = [
    ("plugin.json", lambda d: d.get("version")),
    (".claude-plugin/plugin.json", lambda d: d.get("version")),
    (".claude-plugin/marketplace.json", lambda d: (d.get("plugins") or [{}])[0].get("version")),
    (".codex-plugin/plugin.json", lambda d: d.get("version")),
    (".codebuddy-plugin/plugin.json", lambda d: d.get("version")),
    (".codebuddy-plugin/marketplace.json", lambda d: (d.get("plugins") or [{}])[0].get("version")),
    (".agents/plugins/marketplace.json", None),
]

errors = []
versions = {}

print("==> Validating JSON manifests...")
for rel, version_getter in MANIFEST_SPECS:
    path = root / rel
    if not path.is_file():
        errors.append(f"Missing manifest: {rel}")
        continue
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {rel}: {exc}")
        continue
    print(f"  OK  {rel}")
    if version_getter is not None:
        versions[rel] = version_getter(data)

print("==> Validating manifest version consistency...")
unique_versions = set(versions.values())
if len(unique_versions) != 1 or None in unique_versions:
    errors.append(f"Manifest version mismatch: {versions}")
else:
    print(f"  OK  All manifests aligned at version {next(iter(unique_versions))}")

print("==> Validating skills/ frontmatter...")
skills_dir = root / "skills"
if not skills_dir.is_dir():
    errors.append("skills/ directory does not exist")
else:
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skill_dirs:
        print("  NOTE No skills found under skills/ yet.")

    kebab_re = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{sdir.name}/ is missing SKILL.md")
            continue

        text = skill_md.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---" not in text[4:]:
            errors.append(f"{sdir.name}/SKILL.md must contain valid YAML frontmatter (---)")
            continue

        fm = text[4:text.find("\n---", 4)]
        m_name = re.search(r"^name:\s*['\"]?([^'\"\n]+)['\"]?\s*$", fm, re.MULTILINE)
        m_desc = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)

        skill_errors = []
        if not m_name:
            skill_errors.append(f"{sdir.name}/SKILL.md missing 'name'")
        else:
            name = m_name.group(1).strip()
            if not kebab_re.match(name):
                skill_errors.append(f"{sdir.name}/SKILL.md name '{name}' must be kebab-case")
            if name != sdir.name:
                skill_errors.append(f"{sdir.name}/SKILL.md name '{name}' != directory '{sdir.name}'")

        if not m_desc or not m_desc.group(1).strip():
            skill_errors.append(f"{sdir.name}/SKILL.md missing 'description'")

        if skill_errors:
            errors.extend(skill_errors)
        else:
            print(f"  OK  skills/{sdir.name}/SKILL.md")

if errors:
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    sys.exit(1)
PY
}

find_agy_bin() {
  if command -v agy >/dev/null 2>&1; then
    command -v agy
  elif [[ -x "${HOME}/.local/bin/agy" ]]; then
    printf '%s' "${HOME}/.local/bin/agy"
  fi
}

if ! validate_manifests_and_skills; then
  ERRORS=$((ERRORS + 1))
fi

AGY_BIN="$(find_agy_bin || true)"
if [[ -n "$AGY_BIN" ]]; then
  log "==> Running agy plugin validate..."
  AGY_JSON="$("$AGY_BIN" plugin validate --json "$REPO_ROOT" || true)"
  if ! python3 - "$AGY_JSON" <<'PY'
import json
import sys

report = json.loads(sys.argv[1])
findings = report.get("findings") or []
components = report.get("components") or {}

# Root AGENTS.md holds repo contributor guidelines, intentionally outside plugin rules/.
def is_expected_root_agents_warning(finding):
    return (
        finding.get("severity") == "warning"
        and finding.get("file") == "AGENTS.md"
        and "plugins load rules only from rules/" in finding.get("message", "")
    )

unexpected = [f for f in findings if f.get("severity") in ("error", "warning") and not is_expected_root_agents_warning(f)]
summary = " · ".join(f"{k} {v}" for k, v in components.items())
print(f"  {summary}")

if unexpected:
    for f in unexpected:
        print(f"ERROR [{f.get('severity')}] {f.get('file')}: {f.get('message')}", file=sys.stderr)
    sys.exit(1)

print("  OK  agy plugin validation passed")
PY
  then
    ERRORS=$((ERRORS + 1))
  fi
else
  log "==> Skipping agy plugin validate (agy CLI not found)"
fi

if [[ "$ERRORS" -gt 0 ]]; then
  log "Validation failed with ${ERRORS} error(s)."
  exit 1
fi

log "All validations passed."
