<p align="center">
  <img src="./assets/logo.jpg" alt="oh-my-agents logo" width="128" height="128" style="border-radius: 24px;" />
</p>

# oh-my-agents

个人打磨的 AI Agent Skills 插件仓库，采用 **Single Source of Truth** 设计：所有 Skill 只需在 `skills/` 下维护一份，即可同时作为 **AGY (Antigravity)**、**Claude Code**、**Codex**、**WorkBuddy / CodeBuddy** 等 AI Agent 的插件使用。

## 已收录 Skills

| Skill | 说明 |
| :--- | :--- |
| [elegant-tech-doc](./skills/elegant-tech-doc/SKILL.md) | 编写单文件自包含、可嵌入宿主页的技术原理解析 HTML 文档（含内联 SVG 图表与自检脚本） |
| [engineering-principles](./skills/engineering-principles/SKILL.md) | 渐进式披露、代码即文档、开闭原则：覆盖架构设计、编码、重构与 Code Review |

## 目录结构

```text
oh-my-agents/
├── plugin.json                         # AGY (Antigravity) 原生插件清单
├── .claude-plugin/
│   ├── plugin.json                     # Claude Code 插件清单
│   └── marketplace.json                # Claude Code 插件市场索引
├── .codex-plugin/
│   └── plugin.json                     # OpenAI Codex 插件清单
├── .codebuddy-plugin/
│   ├── plugin.json                     # WorkBuddy / CodeBuddy 插件清单
│   └── marketplace.json                # WorkBuddy / CodeBuddy 插件市场索引
├── .agents/
│   └── plugins/
│       └── marketplace.json            # Codex 本地/仓库级市场索引
├── skills/                             # 所有个人 Agent Skills（唯一事实来源）
│   └── <skill-name>/
│       ├── SKILL.md                    # 必需：YAML frontmatter + 指令正文
│       ├── references/                 # 可选：按需加载的参考文档
│       ├── scripts/                    # 可选：确定性辅助脚本
│       └── assets/                     # 可选：模板或静态资源
├── assets/
│   └── logo.jpg                        # 插件图标
├── templates/
│   └── skill-template/
│       └── SKILL.md                    # 新增 Skill 的模板
├── scripts/
│   ├── install.sh                      # 本地开发软链安装 / 卸载脚本
│   └── validate.sh                     # 清单与 Skill 格式校验脚本
└── CONTRIBUTING.md                     # 仓库协作与 Skill 编写规范
```

## 安装与使用

### 方式一：本地开发直接软链（推荐日常打磨 Skill 时使用）

修改仓库中的 Skill 后立即在各 Agent 中生效，无需反复重装：

```bash
# 预览将要创建的软链
./scripts/install.sh --target all --dry-run

# 仅安装到指定 Agent（支持 agy / claude / codex / workbuddy / all）
./scripts/install.sh --target agy
./scripts/install.sh --target claude --target codex

# 卸载本脚本创建的软链
./scripts/install.sh --uninstall --target all
```

软链映射位置：
- **AGY (Antigravity)**：`~/.gemini/config/plugins/oh-my-agents -> <repo>`
- **Claude Code**：`~/.claude/skills/<skill-name> -> <repo>/skills/<skill-name>`
- **Codex**：`~/.agents/skills/<skill-name> -> <repo>/skills/<skill-name>`
- **WorkBuddy / CodeBuddy**：`~/.codebuddy/skills/<skill-name> -> <repo>/skills/<skill-name>`

### 方式二：各 Agent 原生插件安装（推送到 Git 仓库后）

#### AGY (Antigravity)
```bash
# 从本地目录安装
agy plugin install /path/to/oh-my-agents

# 或推送到 GitHub 后直接安装
agy plugin install https://github.com/moilk/oh-my-agents
```

#### Claude Code
在 Claude Code 中添加市场并安装插件：
```text
/plugin marketplace add moilk/oh-my-agents
/plugin install oh-my-agents@oh-my-agents
```

#### OpenAI Codex
- 通过仓库内置的 `.codex-plugin/plugin.json` 与 `.agents/plugins/marketplace.json` 集成，或直接将 `skills/` 中的 Skill 安装到 `~/.agents/skills/`。

#### WorkBuddy / CodeBuddy
通过仓库内置的 `.codebuddy-plugin/marketplace.json` 与 `.codebuddy-plugin/plugin.json` 导入插件：
```text
/plugin marketplace add https://github.com/moilk/oh-my-agents
/plugin install oh-my-agents
```

## 新增一个 Skill

1. 从模板复制目录到 `skills/` 下（目录名使用小写 `kebab-case`）：
   ```bash
   cp -r templates/skill-template skills/<your-skill-name>
   ```
2. 编辑 `skills/<your-skill-name>/SKILL.md`，确保 YAML frontmatter 中的 `name` 与目录名一致，且 `description` 清晰说明触发条件。
3. 运行校验脚本确认所有清单与 Skill 格式无误：
   ```bash
   ./scripts/validate.sh
   ```
4. 若本地使用软链模式，重新执行 `./scripts/install.sh --target all` 即可把新 Skill 同步到各 Agent（AGY 插件模式会自动发现新增 Skill，无需重新软链）。

## 后续扩展

当需要超越纯 Skills 能力时，可按需在仓库根目录扩展：
- `rules/AGENTS.md`：插件级共享规则
- `hooks.json`（AGY 根目录）或 `hooks/hooks.json`（Claude / CodeBuddy）：生命周期钩子
- `mcp_config.json`（AGY） / `.mcp.json`（Claude / Codex / CodeBuddy）：内置 MCP Server 配置
