# Contributing Guide

This repository (`oh-my-agents`) is a personal, single-source-of-truth AI agent plugin designed to work across **AGY (Antigravity)**, **Claude Code**, **Codex**, and **WorkBuddy / CodeBuddy**.

## Repository Conventions

1. **Single Source of Truth**:
   - All skills live under `skills/<skill-name>/SKILL.md`.
   - Do not duplicate skills across platform-specific folders.
   - Keep `templates/` outside `skills/` so templates are never accidentally discovered as active skills.

2. **Skill Authoring Rules**:
   - Directory name must be lowercase `kebab-case` and match the `name` field in `SKILL.md` frontmatter.
   - `SKILL.md` must begin with YAML frontmatter containing `name` and `description`.
   - Write `description` clearly in third-person, explaining **what** the skill does and **when** to trigger it.
   - Use progressive disclosure: keep `SKILL.md` focused and move bulky docs to `references/`, reusable templates to `assets/`, and deterministic helpers to `scripts/`.

3. **Manifest Synchronization**:
   - When bumping the plugin version, update all manifest files together:
     - `plugin.json`
     - `.claude-plugin/plugin.json`
     - `.claude-plugin/marketplace.json`
     - `.codex-plugin/plugin.json`
     - `.codebuddy-plugin/plugin.json`
     - `.codebuddy-plugin/marketplace.json`

4. **Validation**:
   - Always run `./scripts/validate.sh` before committing changes.
