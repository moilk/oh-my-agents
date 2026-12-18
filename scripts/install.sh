#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGIN_NAME="oh-my-agents"
SKILLS_DIR="${REPO_ROOT}/skills"

TARGETS=()
DRY_RUN=0
UNINSTALL=0

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [OPTIONS]

Link this local plugin/skills repository into one or more AI agents.

Options:
  -t, --target <name>   Target agent: agy | claude | codex | workbuddy | all
                        (can be specified multiple times; default: all)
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

log() {
  printf '%s\n' "$*"
}

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    log "[dry-run] $*"
  else
    "$@"
  fi
}

link_path() {
  local src="$1"
  local dst="$2"
  local parent
  parent="$(dirname "$dst")"

  if [[ "$UNINSTALL" -eq 1 ]]; then
    if [[ -L "$dst" ]]; then
      local current_target
      current_target="$(readlink "$dst")"
      if [[ "$current_target" == "$src" ]]; then
        log "Removing symlink: $dst"
        run_cmd rm "$dst"
      else
        log "Skipping $dst (points elsewhere: $current_target)"
      fi
    fi
    return
  fi

  if [[ ! -d "$parent" ]]; then
    run_cmd mkdir -p "$parent"
  fi

  if [[ -L "$dst" ]]; then
    local current_target
    current_target="$(readlink "$dst")"
    if [[ "$current_target" == "$src" ]]; then
      log "Already linked: $dst -> $src"
      return
    fi
    log "Updating symlink: $dst -> $src"
    run_cmd ln -sfn "$src" "$dst"
  elif [[ -e "$dst" ]]; then
    log "WARN: $dst already exists and is not a symlink; skipping."
  else
    log "Linking: $dst -> $src"
    run_cmd ln -s "$src" "$dst"
  fi
}

link_skills_into() {
  local agent_label="$1"
  local dest_skills_dir="$2"
  local found=0

  log "==> ${agent_label} (${dest_skills_dir})"

  if [[ -d "$SKILLS_DIR" ]]; then
    for skill_path in "$SKILLS_DIR"/*; do
      [[ -d "$skill_path" ]] || continue
      [[ -f "${skill_path}/SKILL.md" ]] || continue
      found=1
      local skill_name
      skill_name="$(basename "$skill_path")"
      link_path "$skill_path" "${dest_skills_dir}/${skill_name}"
    done
  fi

  if [[ "$found" -eq 0 ]]; then
    log "No skills with SKILL.md found under ${SKILLS_DIR} yet."
  fi
}

install_agy() {
  local dest="${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  log "==> AGY / Antigravity (${dest})"
  link_path "$REPO_ROOT" "$dest"
}

install_claude() {
  link_skills_into "Claude Code" "${HOME}/.claude/skills"
}

install_codex() {
  link_skills_into "Codex" "${HOME}/.agents/skills"
}

install_workbuddy() {
  link_skills_into "WorkBuddy / CodeBuddy" "${HOME}/.codebuddy/skills"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -t|--target)
      [[ $# -ge 2 ]] || { log "ERROR: --target requires a value"; exit 1; }
      TARGETS+=("$2")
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

if [[ ${#TARGETS[@]} -eq 0 ]]; then
  TARGETS=("all")
fi

EXPANDED=()
for t in "${TARGETS[@]}"; do
  case "$t" in
    all)
      EXPANDED+=(agy claude codex workbuddy)
      ;;
    agy|claude|codex|workbuddy)
      EXPANDED+=("$t")
      ;;
    *)
      log "ERROR: Unsupported target '$t'. Expected: agy | claude | codex | workbuddy | all"
      exit 1
      ;;
  esac
done

SEEN=""
for t in "${EXPANDED[@]}"; do
  case " $SEEN " in
    *" $t "*) continue ;;
  esac
  SEEN="$SEEN $t"
  case "$t" in
    agy) install_agy ;;
    claude) install_claude ;;
    codex) install_codex ;;
    workbuddy) install_workbuddy ;;
  esac
done

log "Done."
