#!/usr/bin/env bash
set -euo pipefail

readonly REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly PLUGIN_NAME="oh-my-agents"
readonly SKILLS_DIR="${REPO_ROOT}/skills"

# Declarative target registry (Open-Closed: add a new agent by appending one line).
# Format: id|label|mode(plugin|skills)|destination
readonly AGENT_TARGETS=(
  "agy|AGY / Antigravity|plugin|${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  "claude|Claude Code|skills|${HOME}/.claude/skills"
  "codex|Codex|skills|${HOME}/.agents/skills"
  "workbuddy|WorkBuddy / CodeBuddy|skills|${HOME}/.codebuddy/skills"
)

REQUESTED_TARGETS=()
DRY_RUN=0
UNINSTALL=0

log() { printf '%s\n' "$*"; }

list_target_ids() {
  local entry id out=""
  for entry in "${AGENT_TARGETS[@]}"; do
    IFS='|' read -r id _ <<< "$entry"
    out+="${out:+ | }${id}"
  done
  printf '%s' "$out"
}

usage() {
  local target_ids
  target_ids="$(list_target_ids)"
  cat <<EOF
Usage: ./scripts/install.sh [OPTIONS]

Link this local plugin/skills repository into one or more AI agents.

Options:
  -t, --target <name>   Target agent: ${target_ids} | all
                        (repeatable; default: all)
  -u, --uninstall       Remove symlinks created by this script
  -n, --dry-run         Print actions without modifying the filesystem
  -h, --help            Show this help message

Examples:
  ./scripts/install.sh --target agy
  ./scripts/install.sh --target claude --target codex
  ./scripts/install.sh --target all --dry-run
  ./scripts/install.sh --uninstall --target all
EOF
}

run_fs() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    log "[dry-run] $*"
  else
    "$@"
  fi
}

sync_symlink() {
  local src="$1"
  local dst="$2"
  local parent
  parent="$(dirname "$dst")"

  if [[ "$UNINSTALL" -eq 1 ]]; then
    [[ -L "$dst" ]] || return 0
    local current_target
    current_target="$(readlink "$dst")"
    if [[ "$current_target" == "$src" ]]; then
      log "Removing symlink: $dst"
      run_fs rm "$dst"
    else
      log "Skipping $dst (points elsewhere: $current_target)"
    fi
    return 0
  fi

  [[ -d "$parent" ]] || run_fs mkdir -p "$parent"

  if [[ -L "$dst" ]]; then
    local current_target
    current_target="$(readlink "$dst")"
    if [[ "$current_target" == "$src" ]]; then
      log "Already linked: $dst -> $src"
      return 0
    fi
    log "Updating symlink: $dst -> $src"
    run_fs ln -sfn "$src" "$dst"
  elif [[ -e "$dst" ]]; then
    log "WARN: $dst already exists and is not a symlink; skipping."
  else
    log "Linking: $dst -> $src"
    run_fs ln -s "$src" "$dst"
  fi
}

sync_skills_mode() {
  local dest_dir="$1"
  local found=0 skill_path skill_name

  if [[ -d "$SKILLS_DIR" ]]; then
    for skill_path in "$SKILLS_DIR"/*; do
      [[ -d "$skill_path" && -f "${skill_path}/SKILL.md" ]] || continue
      found=1
      skill_name="$(basename "$skill_path")"
      sync_symlink "$skill_path" "${dest_dir}/${skill_name}"
    done
  fi

  if [[ "$found" -eq 0 ]]; then
    log "No skills with SKILL.md found under ${SKILLS_DIR} yet."
  fi
}

lookup_target() {
  local wanted="$1" entry id
  for entry in "${AGENT_TARGETS[@]}"; do
    IFS='|' read -r id _ <<< "$entry"
    if [[ "$id" == "$wanted" ]]; then
      printf '%s' "$entry"
      return 0
    fi
  done
  return 1
}

apply_target() {
  local entry="$1"
  local id label mode dest
  IFS='|' read -r id label mode dest <<< "$entry"

  log "==> ${label} (${dest})"
  case "$mode" in
    plugin) sync_symlink "$REPO_ROOT" "$dest" ;;
    skills) sync_skills_mode "$dest" ;;
    *)
      log "ERROR: Unsupported mode '${mode}' for target '${id}'"
      exit 1
      ;;
  esac
}

parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      -t|--target)
        [[ $# -ge 2 ]] || { log "ERROR: --target requires a value"; exit 1; }
        REQUESTED_TARGETS+=("$2")
        shift 2
        ;;
      -u|--uninstall)
        UNINSTALL=1
        shift
        ;;
      -n|--dry-run)
        DRY_RUN=1
        shift
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        log "ERROR: Unknown argument: $1"
        usage
        exit 1
        ;;
    esac
  done

  if [[ ${#REQUESTED_TARGETS[@]} -eq 0 ]]; then
    REQUESTED_TARGETS=("all")
  fi
}

main() {
  parse_args "$@"

  local resolved=() req entry id
  for req in "${REQUESTED_TARGETS[@]}"; do
    if [[ "$req" == "all" ]]; then
      for entry in "${AGENT_TARGETS[@]}"; do
        IFS='|' read -r id _ <<< "$entry"
        resolved+=("$id")
      done
    elif lookup_target "$req" >/dev/null; then
      resolved+=("$req")
    else
      log "ERROR: Unsupported target '${req}'. Expected: $(list_target_ids) | all"
      exit 1
    fi
  done

  local seen=""
  for id in "${resolved[@]}"; do
    case " $seen " in *" $id "*) continue ;; esac
    seen="$seen $id"
    apply_target "$(lookup_target "$id")"
  done

  log "Done."
}

main "$@"
