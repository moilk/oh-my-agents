# AGENTS.md

## Principles

1. **No personal information** — no PII, secrets, internal IDs, or local paths.
2. **Progressive disclosure**
3. **Code as documentation**
4. **TDD**
5. **Domain-Driven Design**
6. **All English** — all files, skills, docs, and commits.
7. **Final form only** — no legacy fallbacks or compatibility cruft.
8. **Less is more**
9. **Be elegant**
10. **Version management** — SemVer via `./scripts/release.py` and atomic commits.

## Workflow

- Keep skills under `skills/<kebab-case-name>/SKILL.md` (templates in `templates/`).
- Verify before commit: `python3 -m unittest discover -s tests && ./scripts/validate.py`.
