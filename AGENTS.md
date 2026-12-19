# AGENTS.md

Repository guidelines for contributing to `oh-my-agents`.

## Core Principles

1. **No Personal Information**: Never commit PII, secrets, credentials, internal company/platform IDs, or machine-specific paths.
2. **Progressive Disclosure**: Keep entry points (`SKILL.md`, top-level APIs, README) minimal; defer details to `references/`, scripts, or lower layers on demand.
3. **Code as Documentation**: Express intent through clear naming, types, and declarative structures; avoid redundant prose or comments that restate the code.
4. **TDD**: Write failing tests before implementing behavior changes or bug fixes, then iterate until green.
5. **Domain-Driven Design**: Model modules, names, and boundaries around ubiquitous domain concepts rather than technical boilerplate.
6. **All English**: Write all repository files, skills, code, comments, documentation, and commit messages in English.
7. **Final Form Only**: Keep and document only the current, final design; remove deprecated mechanisms, legacy fallbacks, and compatibility cruft.
8. **Less is More**: Favor minimal, high-signal designs; omit anything that does not earn its place.
9. **Be Elegant**: Strive for clarity, restraint, and craft so the solution feels effortless and intentional.
10. **Version Management**: Follow SemVer, bump versions on meaningful releases, and use clean, atomic commits.

## Repo Mechanics

- **Single source of truth**: Maintain skills once under `skills/<kebab-case-name>/SKILL.md` (keep templates under `templates/`).
- **Manifest sync**: Bump versions via `./scripts/release.py <version>` to keep all platform manifests aligned.
- **Verify before commit**: Run `python3 -m unittest discover -s tests` and `./scripts/validate.py`.
