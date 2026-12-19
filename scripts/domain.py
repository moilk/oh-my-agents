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

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CJK_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")
TEXT_SUFFIXES = frozenset({
    ".css", ".html", ".js", ".json", ".md", ".py", ".sh", ".svg", ".toml", ".txt", ".yaml", ".yml",
})
SKIP_DIRS = frozenset({".git", "__pycache__", ".venv", "node_modules"})

PII_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("machine-specific home path", re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/)")),
    ("private key header", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("access token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
)


@dataclass(frozen=True)
class Finding:
    severity: str
    file: str
    message: str


@dataclass(frozen=True)
class ValidationResult:
    findings: list[Finding]
    components: dict[str, int] | None = None

    @property
    def ok(self) -> bool:
        return not self.findings


@dataclass(frozen=True)
class SyncAction:
    target_id: str
    kind: str
    source: Path
    destination: Path
    detail: str = ""


@dataclass(frozen=True)
class SemVer:
    raw: str

    _RE = re.compile(
        r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
        r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
        r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
    )

    @classmethod
    def parse(cls, value: Any) -> SemVer:
        if not isinstance(value, str) or not cls._RE.match(value):
            raise ValueError(f"Invalid SemVer: {value!r}")
        return cls(value)


@dataclass(frozen=True)
class Manifest:
    path: str
    version_keys: tuple[str | int, ...] = ()

    @property
    def versioned(self) -> bool:
        return bool(self.version_keys)

    def load(self, root: Path) -> Any:
        return json.loads((root / self.path).read_text(encoding="utf-8"))

    def extract_version(self, data: Any) -> Any:
        node = data
        for key in self.version_keys:
            if isinstance(key, int):
                if not isinstance(node, list) or key >= len(node):
                    return None
            elif not isinstance(node, dict) or key not in node:
                return None
            node = node[key]
        return node

    def render_with_version(self, root: Path, version: SemVer) -> str:
        data = self.load(root)
        node = data
        for key in self.version_keys[:-1]:
            node = node[key]
        node[self.version_keys[-1]] = version.raw
        return json.dumps(data, indent=2) + "\n"


MANIFESTS: tuple[Manifest, ...] = (
    Manifest("plugin.json", ("version",)),
    Manifest(".claude-plugin/plugin.json", ("version",)),
    Manifest(".claude-plugin/marketplace.json", ("plugins", 0, "version")),
    Manifest(".codex-plugin/plugin.json", ("version",)),
    Manifest(".codebuddy-plugin/plugin.json", ("version",)),
    Manifest(".codebuddy-plugin/marketplace.json", ("plugins", 0, "version")),
    Manifest(".agents/plugins/marketplace.json"),
)


def _check_relative_links(md_file: Path, root: Path) -> list[Finding]:
    rel = md_file.relative_to(root).as_posix()
    findings: list[Finding] = []
    for match in MD_LINK_RE.finditer(md_file.read_text(encoding="utf-8")):
        target = match.group(1).strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path_part = target.split("#", 1)[0]
        if path_part and not (md_file.parent / path_part).resolve().exists():
            findings.append(Finding("error", rel, f"Broken relative link: {target}"))
    return findings


@dataclass(frozen=True)
class Skill:
    directory: Path

    @property
    def name(self) -> str:
        return self.directory.name

    @property
    def entrypoint(self) -> Path:
        return self.directory / "SKILL.md"

    @classmethod
    def discover(cls, root: Path) -> list[Skill]:
        skills_dir = root / "skills"
        if not skills_dir.is_dir():
            return []
        return [
            cls(path)
            for path in sorted(skills_dir.iterdir())
            if path.is_dir() and not path.name.startswith(".")
        ]

    def validate(self, root: Path) -> list[Finding]:
        if not self.entrypoint.is_file():
            return [Finding("error", self.directory.relative_to(root).as_posix(), "Missing SKILL.md")]

        rel = self.entrypoint.relative_to(root).as_posix()
        text = self.entrypoint.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---" not in text[4:]:
            return [Finding("error", rel, "Missing or unclosed YAML frontmatter")]

        fm = text[4:text.find("\n---", 4)]
        findings: list[Finding] = []
        name_match = re.search(r"^name:\s*['\"]?([^'\"\n]+)['\"]?\s*$", fm, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)

        if not name_match:
            findings.append(Finding("error", rel, "Frontmatter missing 'name'"))
        else:
            declared = name_match.group(1).strip()
            if not KEBAB_RE.match(declared):
                findings.append(Finding("error", rel, f"Skill name '{declared}' must be kebab-case"))
            if declared != self.name:
                findings.append(Finding("error", rel, f"Skill name '{declared}' does not match directory '{self.name}'"))

        if not desc_match or not desc_match.group(1).strip():
            findings.append(Finding("error", rel, "Frontmatter missing 'description'"))

        for md_file in sorted(self.directory.rglob("*.md")):
            findings.extend(_check_relative_links(md_file, root))

        return findings


class InstallMode(Enum):
    PLUGIN = "plugin"
    SKILLS = "skills"


@dataclass(frozen=True)
class AgentTarget:
    id: str
    mode: InstallMode
    relative_dest: Path

    def desired_links(self, repo_root: Path, skills: list[Skill], home: Path) -> list[tuple[Path, Path]]:
        dest = home / self.relative_dest
        if self.mode is InstallMode.PLUGIN:
            return [(repo_root, dest)]
        return [(skill.directory, dest / skill.name) for skill in skills if skill.entrypoint.is_file()]


AGENT_TARGETS: tuple[AgentTarget, ...] = (
    AgentTarget("agy", InstallMode.PLUGIN, Path(".gemini/config/plugins") / PLUGIN_NAME),
    AgentTarget("claude", InstallMode.SKILLS, Path(".claude/skills")),
    AgentTarget("codex", InstallMode.SKILLS, Path(".agents/skills")),
    AgentTarget("workbuddy", InstallMode.SKILLS, Path(".codebuddy/skills")),
)
TARGETS_BY_ID: dict[str, AgentTarget] = {target.id: target for target in AGENT_TARGETS}


class PluginRepository:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def skills(self) -> list[Skill]:
        return Skill.discover(self.root)

    def validate_manifests(self) -> list[Finding]:
        findings: list[Finding] = []
        versions: dict[str, str] = {}

        for manifest in MANIFESTS:
            path = self.root / manifest.path
            if not path.is_file():
                findings.append(Finding("error", manifest.path, "Missing manifest"))
                continue
            try:
                data = manifest.load(self.root)
            except json.JSONDecodeError as exc:
                findings.append(Finding("error", manifest.path, f"Invalid JSON: {exc}"))
                continue

            if manifest.versioned:
                raw_version = manifest.extract_version(data)
                try:
                    versions[manifest.path] = SemVer.parse(raw_version).raw
                except ValueError as exc:
                    findings.append(Finding("error", manifest.path, str(exc)))

            if manifest.path == "plugin.json":
                logo = data.get("logo")
                if isinstance(logo, str) and not (self.root / logo).is_file():
                    findings.append(Finding("error", manifest.path, f"Missing logo: {logo}"))

        if len(set(versions.values())) > 1:
            detail = ", ".join(f"{k}={v}" for k, v in sorted(versions.items()))
            findings.append(Finding("error", "plugin.json", f"Manifest version mismatch: {detail}"))

        return findings

    def validate_skills(self) -> list[Finding]:
        if not (self.root / "skills").is_dir():
            return [Finding("error", "skills", "Missing skills/ directory")]
        findings: list[Finding] = []
        for skill in self.skills():
            findings.extend(skill.validate(self.root))
        return findings

    def validate_policies(self) -> list[Finding]:
        findings: list[Finding] = []
        for dirpath, dirs, files in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            base = Path(dirpath)
            for filename in sorted(files):
                path = base / filename
                if path.suffix.lower() not in TEXT_SUFFIXES and filename not in {"LICENSE", ".gitignore"}:
                    continue
                rel = path.relative_to(self.root).as_posix()
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue

                lines = text.splitlines()
                for line_no, line in enumerate(lines, 1):
                    if CJK_RE.search(line):
                        findings.append(Finding("error", rel, f"Line {line_no}: non-English text"))
                        break

                for label, pattern in PII_RULES:
                    for line_no, line in enumerate(lines, 1):
                        if pattern.search(line):
                            findings.append(Finding("error", rel, f"Line {line_no}: potential {label}"))
                            break

                if path.suffix.lower() == ".md" and not rel.startswith("skills/"):
                    findings.extend(_check_relative_links(path, self.root))

        return findings

    def validate_agy(self, agy_bin: str | None = None) -> ValidationResult:
        binary = agy_bin or shutil.which("agy") or str(Path.home() / ".local/bin/agy")
        if not (Path(binary).is_file() and os.access(binary, os.X_OK)):
            return ValidationResult([], None)

        proc = subprocess.run(
            [binary, "plugin", "validate", "--json", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        if not proc.stdout.strip():
            return ValidationResult([Finding("error", "plugin.json", proc.stderr.strip() or "agy validation failed")])

        report = json.loads(proc.stdout)
        findings = [
            Finding(str(item.get("severity", "")), str(item.get("file", ".")), str(item.get("message", "")))
            for item in (report.get("findings") or [])
            if item.get("severity") in ("error", "warning")
            and not (
                item.get("severity") == "warning"
                and item.get("file") == "AGENTS.md"
                and "plugins load rules only from rules/" in str(item.get("message", ""))
            )
        ]
        components = report.get("components")
        return ValidationResult(findings, components if isinstance(components, dict) else None)

    def validate(self, *, check_agy: bool = True) -> ValidationResult:
        findings = [*self.validate_manifests(), *self.validate_skills(), *self.validate_policies()]
        components = None
        if check_agy:
            agy = self.validate_agy()
            findings.extend(agy.findings)
            components = agy.components
        return ValidationResult(findings, components)

    def release(self, version: str) -> list[str]:
        semver = SemVer.parse(version)
        staged = [
            (self.root / manifest.path, manifest.path, manifest.render_with_version(self.root, semver))
            for manifest in MANIFESTS
            if manifest.versioned
        ]
        for path, _, rendered in staged:
            path.write_text(rendered, encoding="utf-8")
        return [rel for _, rel, _ in staged]

    def install(
        self,
        requested: Iterable[str],
        *,
        home: Path | None = None,
        uninstall: bool = False,
        dry_run: bool = False,
    ) -> list[SyncAction]:
        base_home = home if home is not None else Path.home()
        skills = self.skills()
        actions: list[SyncAction] = []

        for target in _resolve_targets(requested):
            for source, dest in target.desired_links(self.root, skills, base_home):
                actions.append(_sync_symlink(target.id, source, dest, uninstall=uninstall, dry_run=dry_run))
        return actions


def _resolve_targets(requested: Iterable[str]) -> list[AgentTarget]:
    resolved: list[AgentTarget] = []
    seen: set[str] = set()
    for name in requested:
        group = list(AGENT_TARGETS) if name == "all" else [TARGETS_BY_ID[name]] if name in TARGETS_BY_ID else None
        if group is None:
            valid = ", ".join([*(t.id for t in AGENT_TARGETS), "all"])
            raise ValueError(f"Unsupported target {name!r}; expected one of: {valid}")
        for target in group:
            if target.id not in seen:
                seen.add(target.id)
                resolved.append(target)
    return resolved


def _sync_symlink(
    target_id: str,
    source: Path,
    dest: Path,
    *,
    uninstall: bool,
    dry_run: bool,
) -> SyncAction:
    resolved_src = source.resolve()

    if uninstall:
        if not dest.is_symlink():
            return SyncAction(target_id, "unchanged", source, dest, "not linked")
        current = Path(os.readlink(dest))
        if current != source and current.resolve() != resolved_src:
            return SyncAction(target_id, "skipped", source, dest, f"points elsewhere: {current}")
        if not dry_run:
            dest.unlink()
        return SyncAction(target_id, "removed", source, dest)

    if dest.is_symlink():
        current = Path(os.readlink(dest))
        if current == source or current.resolve() == resolved_src:
            return SyncAction(target_id, "unchanged", source, dest)
        if not dry_run:
            dest.unlink()
            dest.symlink_to(source)
        return SyncAction(target_id, "updated", source, dest)

    if dest.exists():
        return SyncAction(target_id, "skipped", source, dest, "exists and is not a symlink")

    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(source)
    return SyncAction(target_id, "linked", source, dest)
