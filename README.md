<p align="center">
  <img src="./assets/logo.svg" alt="oh-my-agents" width="112" height="112" style="border-radius: 22px;" />
</p>

# oh-my-agents

Multi-agent skills plugin for AGY (Antigravity), Claude Code, Codex, and WorkBuddy.

## Skills

| Skill | Summary |
| :--- | :--- |
| [elegant-tech-doc](./skills/elegant-tech-doc/SKILL.md) | Self-contained, embeddable HTML technical explainers with inline SVG diagrams |

## Install

**AGY**
```bash
agy plugin install https://github.com/moilk/oh-my-agents
```

**Claude Code**
```text
/plugin marketplace add moilk/oh-my-agents
/plugin install oh-my-agents@oh-my-agents
```

**WorkBuddy / CodeBuddy**
```text
/plugin marketplace add https://github.com/moilk/oh-my-agents
/plugin install oh-my-agents
```

**Local symlinks (AGY, Claude Code, Codex, WorkBuddy)**
```bash
./scripts/install.py --target all
```

Contributing: [AGENTS.md](./AGENTS.md).
