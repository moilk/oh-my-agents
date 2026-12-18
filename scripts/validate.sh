#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ERRORS=0

log() {
  printf '%s\n' "$*"
}

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  ERRORS=$((ERRORS + 1))
}

log "==> Validating JSON manifests..."
MANIFESTS=(
  "plugin.json"
  ".claude-plugin/plugin.json"
  ".claude-plugin/marketplace.json"
  ".codex-plugin/plugin.json"
  ".codebuddy-plugin/plugin.json"
  ".codebuddy-plugin/marketplace.json"
  ".agents/plugins/marketplace.json"
)

for rel in "${MANIFESTS[@]}"; do
  file="${REPO_ROOT}/${rel}"
  if [[ ! -f "$file" ]]; then
    fail "Missing manifest: ${rel}"
    continue
  fi
  if python3 -m json.tool "$file" >/dev/null 2>&1; then
    log "  OK  ${rel}"
  else
    fail "Invalid JSON: ${rel}"
  fi
done

log "==> Validating manifest version consistency..."
if ! python3 - "$REPO_ROOT" <<'PY'
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
version_files = [
    ("plugin.json", lambda d: d.get("version")),
    (".claude-plugin/plugin.json", lambda d: d.get("version")),
    (".claude-plugin/marketplace.json", lambda d: (d.get("plugins") or [{}])[0].get("version")),
    (".codex-plugin/plugin.json", lambda d: d.get("version")),
    (".codebuddy-plugin/plugin.json", lambda d: d.get("version")),
    (".codebuddy-plugin/marketplace.json", lambda d: (d.get("plugins") or [{}])[0].get("version")),
]

versions = {}
for rel, getter in version_files:
    data = json.loads((root / rel).read_text(encoding="utf-8"))
    versions[rel] = getter(data)

unique = set(versions.values())
if len(unique) != 1 or None in unique:
    print("Manifest version mismatch:", versions, file=sys.stderr)
    sys.exit(1)
print(f"  OK  All manifests aligned at version {next(iter(unique))}")
PY
then
  ERRORS=$((ERRORS + 1))
fi

log "==> Validating skills/ frontmatter..."
if ! python3 - "$REPO_ROOT/skills" <<'PY'
import pathlib
import re
import sys

skills_dir = pathlib.Path(sys.argv[1])
if not skills_dir.exists():
    print("ERROR: skills/ directory does not exist", file=sys.stderr)
    sys.exit(1)

skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
if not skill_dirs:
    print("  NOTE No skills found under skills/ yet.")
    sys.exit(0)

failed = False
name_re = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

for sdir in skill_dirs:
    skill_md = sdir / "SKILL.md"
    if not skill_md.is_file():
        print(f"ERROR: {sdir.name}/ is missing SKILL.md", file=sys.stderr)
        failed = True
        continue

    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        print(f"ERROR: {sdir.name}/SKILL.md must start with YAML frontmatter (---)", file=sys.stderr)
        failed = True
        continue

    end_idx = text.find("\n---", 4)
    if end_idx == -1:
        print(f"ERROR: {sdir.name}/SKILL.md frontmatter is not closed with ---", file=sys.stderr)
        failed = True
        continue

    fm = text[4:end_idx]
    m_name = re.search(r"^name:\s*['\"]?([^'\"\n]+)['\"]?\s*$", fm, re.MULTILINE)
    m_desc = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)

    if not m_name:
        print(f"ERROR: {sdir.name}/SKILL.md frontmatter missing 'name'", file=sys.stderr)
        failed = True
    else:
        skill_name = m_name.group(1).strip()
        if not name_re.match(skill_name):
            print(f"ERROR: {sdir.name}/SKILL.md name '{skill_name}' must be kebab-case", file=sys.stderr)
            failed = True
        if skill_name != sdir.name:
            print(f"ERROR: {sdir.name}/SKILL.md name '{skill_name}' does not match directory name '{sdir.name}'", file=sys.stderr)
            failed = True

    if not m_desc or not m_desc.group(1).strip():
        print(f"ERROR: {sdir.name}/SKILL.md frontmatter missing 'description'", file=sys.stderr)
        failed = True

    if not failed:
        print(f"  OK  skills/{sdir.name}/SKILL.md")

sys.exit(1 if failed else 0)
PY
then
  ERRORS=$((ERRORS + 1))
fi

AGY_BIN=""
if command -v agy >/dev/null 2>&1; then
  AGY_BIN="agy"
elif [[ -x "${HOME}/.local/bin/agy" ]]; then
  AGY_BIN="${HOME}/.local/bin/agy"
fi

if [[ -n "$AGY_BIN" ]]; then
  log "==> Running agy plugin validate --strict..."
  if ! "$AGY_BIN" plugin validate --strict "$REPO_ROOT"; then
    ERRORS=$((ERRORS + 1))
  fi
else
  log "==> Skipping agy plugin validate (agy CLI not found in PATH)"
fi

if [[ "$ERRORS" -gt 0 ]]; then
  log "Validation failed with ${ERRORS} error(s)."
  exit 1
fi

log "All validations passed."
