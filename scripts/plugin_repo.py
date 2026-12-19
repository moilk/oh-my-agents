"""Domain model and operations for the oh-my-agents multi-agent plugin repository."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Iterable

PLUGIN_NAME = "oh-my-agents"

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CJK_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")

PII_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("machine-specific home path", re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/)")),
    ("private key header", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("access token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
)

TEXT_EXTENSIONS = frozenset({
    ".css", ".html", ".js", ".json", ".md", ".py", ".sh", ".svg", ".toml", ".txt", ".yaml", ".yml",
})
SKIP_DIRS = frozenset({".git", "__pycache__", ".venv", "node_modules"})


@dataclass(frozen=True)
class ManifestSpec:
    path: str
    version_path: tuple[str | int, ...] | None = None


MANIFEST_SPECS: tuple[ManifestSpec, ...] = (
    ManifestSpec("plugin.json", ("version",)),
    ManifestSpec(".claude-plugin/plugin.json", ("version",)),
    ManifestSpec(".claude-plugin/marketplace.json", ("plugins", 0, "version")),
    ManifestSpec(".codex-plugin/plugin.json", ("version",)),
    ManifestSpec(".codebuddy-plugin/plugin.json", ("version",)),
    ManifestSpec(".codebuddy-plugin/marketplace.json", ("plugins", 0, "version")),
    ManifestSpec(".agents/plugins/marketplace.json", None),
)


class InstallMode(Enum):
    PLUGIN = "plugin"
    SKILLS = "skills"


@dataclass(frozen=True)
class AgentTarget:
    id: str
    label: str
    mode: InstallMode
    relative_dest: Path

    def destination(self, home: Path) -> Path:
        return home / self.relative_dest


AGENT_TARGETS: tuple[AgentTarget, ...] = (
    AgentTarget("agy", "AGY / Antigravity", InstallMode.PLUGIN, Path(".gemini/config/plugins") / PLUGIN_NAME),
    AgentTarget("claude", "Claude Code", InstallMode.SKILLS, Path(".claude/skills")),
    AgentTarget("codex", "Codex", InstallMode.SKILLS, Path(".agents/skills")),
    AgentTarget("workbuddy", "WorkBuddy / CodeBuddy", InstallMode.SKILLS, Path(".codebuddy/skills")),
)

TARGETS_BY_ID: dict[str, AgentTarget] = {target.id: target for target in AGENT_TARGETS}


@dataclass(frozen=True)
class Finding:
    severity: str
    file: str
    message: str


@dataclass(frozen=True)
class SyncAction:
    target_id: str
    kind: str  # linked | updated | unchanged | removed | skipped
    source: Path
    destination: Path
    detail: str = ""


def _read_nested(data: Any, keys: tuple[str | int, ...]) -> Any:
    current = data
    for key in keys:
        if isinstance(key, int):
            if not isinstance(current, list) or key >= len(current):
                return None
            current = current[key]
        else:
            if not isinstance(current, dict) or key not in current:
                return None
            current = current[key]
    return current


def _write_nested(data: Any, keys: tuple[str | int, ...], value: Any) -> None:
    current = data
    for key in keys[:-1]:
        current = current[key]
    current[keys[-1]] = value


def discover_skills(repo_root: Path) -> list[Path]:
    skills_dir = repo_root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))


def validate_manifests(repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    versions: dict[str, str | None] = {}

    for spec in MANIFEST_SPECS:
        path = repo_root / spec.path
        if not path.is_file():
            findings.append(Finding("error", spec.path, "Missing manifest file"))
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            findings.append(Finding("error", spec.path, f"Invalid JSON: {exc}"))
            continue

        if spec.version_path is not None:
            version = _read_nested(data, spec.version_path)
            versions[spec.path] = version
            if not isinstance(version, str) or not SEMVER_RE.match(version):
                findings.append(Finding("error", spec.path, f"Invalid SemVer version: {version!r}"))

        if spec.path == "plugin.json":
            logo = data.get("logo")
            if isinstance(logo, str) and not (repo_root / logo).is_file():
                findings.append(Finding("error", spec.path, f"Logo file does not exist: {logo}"))

    valid_versions = {v for v in versions.values() if isinstance(v, str)}
    if len(valid_versions) > 1:
        summary = ", ".join(f"{k}={v}" for k, v in sorted(versions.items()))
        findings.append(Finding("error", "plugin.json", f"Manifest version mismatch: {summary}"))

    return findings


def _parse_frontmatter(text: str) -> str | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    return text[4:end]


def _validate_markdown_links(md_path: Path, repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    text = md_path.read_text(encoding="utf-8")
    rel_file = md_path.relative_to(repo_root).as_posix()

    for match in MD_LINK_RE.finditer(text):
        target = match.group(1).strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path_part = target.split("#", 1)[0]
        if not path_part:
            continue
        resolved = (md_path.parent / path_part).resolve()
        if not resolved.exists():
            findings.append(Finding("error", rel_file, f"Broken relative link: {target}"))

    return findings


def validate_skills(repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    skills_dir = repo_root / "skills"
    if not skills_dir.is_dir():
        return [Finding("error", "skills", "Missing skills/ directory")]

    for skill_dir in discover_skills(repo_root):
        skill_md = skill_dir / "SKILL.md"
        rel_md = skill_md.relative_to(repo_root).as_posix()
        if not skill_md.is_file():
            findings.append(Finding("error", skill_dir.relative_to(repo_root).as_posix(), "Missing SKILL.md"))
            continue

        text = skill_md.read_text(encoding="utf-8")
        frontmatter = _parse_frontmatter(text)
        if frontmatter is None:
            findings.append(Finding("error", rel_md, "Missing or unclosed YAML frontmatter"))
            continue

        name_match = re.search(r"^name:\s*['\"]?([^'\"\n]+)['\"]?\s*$", frontmatter, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)

        if not name_match:
            findings.append(Finding("error", rel_md, "Frontmatter missing 'name'"))
        else:
            name = name_match.group(1).strip()
            if not KEBAB_CASE_RE.match(name):
                findings.append(Finding("error", rel_md, f"Skill name '{name}' must be kebab-case"))
            if name != skill_dir.name:
                findings.append(
                    Finding("error", rel_md, f"Skill name '{name}' does not match directory '{skill_dir.name}'")
                )

        if not desc_match or not desc_match.group(1).strip():
            findings.append(Finding("error", rel_md, "Frontmatter missing 'description'"))

        for md_file in sorted(skill_dir.rglob("*.md")):
            findings.extend(_validate_markdown_links(md_file, repo_root))

    return findings


def _iter_repo_text_files(repo_root: Path) -> Iterable[Path]:
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        root_path = Path(root)
        for filename in sorted(files):
            path = root_path / filename
            if path.suffix.lower() in TEXT_EXTENSIONS or filename in {"LICENSE", ".gitignore"}:
                yield path


def validate_policies(repo_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in _iter_repo_text_files(repo_root):
        rel = path.relative_to(repo_root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for line_no, line in enumerate(text.splitlines(), 1):
            if CJK_RE.search(line):
                findings.append(Finding("error", rel, f"Line {line_no}: non-English CJK text violates All English policy"))
                break

        for label, pattern in PII_RULES:
            for line_no, line in enumerate(text.splitlines(), 1):
                if pattern.search(line):
                    findings.append(Finding("error", rel, f"Line {line_no}: potential {label} violates No Personal Information policy"))
                    break

        if path.suffix.lower() == ".md" and not rel.startswith("skills/"):
            findings.extend(_validate_markdown_links(path, repo_root))

    return findings


def find_agy_binary() -> str | None:
    found = shutil.which("agy")
    if found:
        return found
    fallback = Path.home() / ".local/bin/agy"
    return str(fallback) if fallback.is_file() and os.access(fallback, os.X_OK) else None


def _is_expected_root_agents_warning(finding: dict[str, Any]) -> bool:
    return (
        finding.get("severity") == "warning"
        and finding.get("file") == "AGENTS.md"
        and "plugins load rules only from rules/" in str(finding.get("message", ""))
    )


def validate_agy_plugin(repo_root: Path, agy_bin: str | None = None) -> tuple[list[Finding], dict[str, int] | None]:
    binary = agy_bin if agy_bin is not None else find_agy_binary()
    if not binary:
        return [], None

    proc = subprocess.run(
        [binary, "plugin", "validate", "--json", str(repo_root)],
        capture_output=True,
        text=True,
        check=False,
    )
    if not proc.stdout.strip():
        return [Finding("error", "plugin.json", f"agy plugin validate failed: {proc.stderr.strip()}")], None

    report = json.loads(proc.stdout)
    findings: list[Finding] = []
    for raw in report.get("findings") or []:
        severity = str(raw.get("severity", ""))
        if severity in ("error", "warning") and not _is_expected_root_agents_warning(raw):
            findings.append(Finding(severity, str(raw.get("file", ".")), str(raw.get("message", ""))))

    components = report.get("components")
    return findings, components if isinstance(components, dict) else None


def bump_version(repo_root: Path, new_version: str) -> list[str]:
    if not SEMVER_RE.match(new_version):
        raise ValueError(f"Invalid SemVer version: {new_version!r}")

    staged: list[tuple[Path, str, str]] = []
    for spec in MANIFEST_SPECS:
        if spec.version_path is None:
            continue
        path = repo_root / spec.path
        data = json.loads(path.read_text(encoding="utf-8"))
        _write_nested(data, spec.version_path, new_version)
        staged.append((path, spec.path, json.dumps(data, indent=2) + "\n"))

    updated: list[str] = []
    for path, rel, rendered in staged:
        path.write_text(rendered, encoding="utf-8")
        updated.append(rel)
    return updated


def resolve_targets(requested: Iterable[str]) -> list[AgentTarget]:
    expanded: list[AgentTarget] = []
    seen: set[str] = set()
    for name in requested:
        items = list(AGENT_TARGETS) if name == "all" else [TARGETS_BY_ID[name]] if name in TARGETS_BY_ID else None
        if items is None:
            valid = ", ".join([*(t.id for t in AGENT_TARGETS), "all"])
            raise ValueError(f"Unsupported target {name!r}. Expected one of: {valid}")
        for target in items:
            if target.id not in seen:
                seen.add(target.id)
                expanded.append(target)
    return expanded


def _sync_symlink(
    target_id: str,
    source: Path,
    destination: Path,
    *,
    uninstall: bool,
    dry_run: bool,
) -> SyncAction:
    resolved_src = source.resolve()

    if uninstall:
        if not destination.is_symlink():
            return SyncAction(target_id, "unchanged", source, destination, "not linked")
        current = Path(os.readlink(destination))
        if current != source and current.resolve() != resolved_src:
            return SyncAction(target_id, "skipped", source, destination, f"points elsewhere: {current}")
        if not dry_run:
            destination.unlink()
        return SyncAction(target_id, "removed", source, destination)

    if destination.is_symlink():
        current = Path(os.readlink(destination))
        if current == source or current.resolve() == resolved_src:
            return SyncAction(target_id, "unchanged", source, destination)
        if not dry_run:
            destination.unlink()
            destination.symlink_to(source)
        return SyncAction(target_id, "updated", source, destination)

    if destination.exists():
        return SyncAction(target_id, "skipped", source, destination, "exists and is not a symlink")

    if not dry_run:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(source)
    return SyncAction(target_id, "linked", source, destination)


def sync_targets(
    repo_root: Path,
    requested_targets: Iterable[str],
    *,
    home: Path | None = None,
    uninstall: bool = False,
    dry_run: bool = False,
) -> list[SyncAction]:
    base_home = home if home is not None else Path.home()
    resolved_repo = repo_root.resolve()
    skills = [s for s in discover_skills(resolved_repo) if (s / "SKILL.md").is_file()]
    actions: list[SyncAction] = []

    for target in resolve_targets(requested_targets):
        dest_root = target.destination(base_home)
        if target.mode is InstallMode.PLUGIN:
            actions.append(
                _sync_symlink(target.id, resolved_repo, dest_root, uninstall=uninstall, dry_run=dry_run)
            )
        else:
            for skill_dir in skills:
                actions.append(
                    _sync_symlink(
                        target.id,
                        skill_dir,
                        dest_root / skill_dir.name,
                        uninstall=uninstall,
                        dry_run=dry_run,
                    )
                )

    return actions
