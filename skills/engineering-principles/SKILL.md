---
name: engineering-principles
description: >-
  Use this skill when designing architectures, writing or refactoring code,
  authoring APIs/CLIs/docs/skills, or performing code reviews. Applies three
  core engineering principles: Progressive Disclosure (渐进式披露), Code as
  Documentation (代码即文档), and the Open-Closed Principle (开闭原则).
---

# Engineering Principles

Apply these three principles as default design constraints whenever writing, refactoring, or reviewing code and technical artifacts.

## 1. Progressive Disclosure (渐进式披露原则)

Reveal only the information, options, and complexity needed at the current layer; defer deeper details until explicitly needed.

- **Layered entry points**: Keep top-level APIs, CLIs, READMEs, and `SKILL.md` concise with safe defaults; push advanced knobs, specs, and edge-case guides to lower layers (`references/`, subcommands, optional config).
- **Hide mechanics, expose intent**: Public interfaces expose domain concepts; implementation details stay private behind clear module boundaries.
- **Red flags**: Giant option structs with no defaults, walls of upfront docs before a minimal example, or leaking internal helpers into public exports.
- Deep guide: [progressive-disclosure.md](./references/progressive-disclosure.md)

## 2. Code as Documentation (代码即文档)

Make the code itself the primary, trustworthy specification of behavior so readers rarely need external prose to understand *what* it does.

- **Name for intent, not mechanics**: Use precise domain names for functions, variables, types, and files; encode invariants in types/schemas rather than comments.
- **Single source of truth**: Derive docs, help text, and validation rules from declarative code/data where possible instead of duplicating them in prose.
- **Comments explain *why*, never *what***: Delete comments that restate the next line; keep comments only for non-obvious invariants, trade-offs, external constraints, or workarounds.
- **Red flags**: Out-of-sync comments, magic numbers/strings, boolean flag parameters (`process(data, true, false)`), or prose repeating code structure line by line.
- Deep guide: [code-as-documentation.md](./references/code-as-documentation.md)

## 3. Open-Closed Principle (开闭原则)

Design modules to be **open for extension, closed for modification**: new variants or behaviors should be added by extending data/plugins/implementations rather than editing existing core control flow.

- **Prefer extension seams**: Use declarative registries, strategy/adapter interfaces, composition, or plugin hooks instead of growing `if/else` or `switch` chains across multiple files.
- **Wait for real variation (avoid speculative abstraction)**: Introduce an extension seam when a real axis of change exists (e.g., multiple adapters/providers/formats), not for a hypothetical single case.
- **Isolate change**: Adding a new variant should touch at most one registration point plus the new variant itself, leaving core orchestration untouched.
- **Red flags**: Adding a new type requires editing 3+ `switch`/`case` blocks in unrelated functions, or modifying tested core logic to support a new provider.
- Deep guide: [open-closed-principle.md](./references/open-closed-principle.md)

## Workflow

1. **Before coding / designing**: Identify the primary abstraction boundary (Progressive Disclosure), the domain vocabulary and types (Code as Documentation), and the real axes of variation (Open-Closed).
2. **During implementation**: Keep entry points minimal, prefer declarative tables/interfaces over branching sprawl, and let naming + structure carry the explanation.
3. **Self-review before finishing**:
   - Can a newcomer understand the entry point in under 60 seconds without reading internals?
   - Does any comment merely paraphrase the code, or duplicate a rule already encoded elsewhere?
   - If one more variant/provider/rule is added tomorrow, how many existing functions must be modified?
4. **Load references on demand**: Only read the specific file in `./references/` when doing a deep refactor, architecture review, or when concrete anti-pattern examples are needed.
