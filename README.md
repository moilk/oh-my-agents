<p align="center">
  <img src="./assets/logo.svg" alt="oh-my-agents logo" width="112" height="112" style="border-radius: 22px;" />
</p>

# oh-my-agents

Single-source-of-truth AI agent skills plugin for **AGY (Antigravity)**, **Claude Code**, **Codex**, and **WorkBuddy / CodeBuddy**.

## Skills

| Skill | Purpose |
| :--- | :--- |
| [elegant-tech-doc](./skills/elegant-tech-doc/SKILL.md) | Self-contained, embeddable HTML technical explainers with inline SVG diagrams and automated checks |

## Install

### Native Plugin Install

**AGY (Antigravity)**
```bash
agy plugin install https://github.com/moilk/oh-my-agents
```

**Claude Code**
```text
/plugin marketplace add moilk/oh-my-agents
/plugin install oh-my-agents@oh-my-agents
```

**Codex**
- Load via `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`, or link locally below.

**WorkBuddy / CodeBuddy**
```text
/plugin marketplace add https://github.com/moilk/oh-my-agents
/plugin install oh-my-agents
```

### Local Development Symlinks

```bash
./scripts/install.py --target all --dry-run
./scripts/install.py --target all
./scripts/install.py --uninstall --target all
```

Run `./scripts/install.py --help` for individual agent targets (`agy`, `claude`, `codex`, `workbuddy`).

## Authoring & Release

1. Scaffold a skill from [templates/skill-template](./templates/skill-template/SKILL.md) into `skills/<kebab-case-name>/`.
2. Follow [AGENTS.md](./AGENTS.md) and verify locally:
   ```bash
   python3 -m unittest discover -s tests
   ./scripts/validate.py
   ```
3. Bump all platform manifests atomically before tagging a release:
   ```bash
   ./scripts/release.py <major.minor.patch>
   ```
