# Progressive Disclosure (渐进式披露原则)

## Core Idea

Match information density to the reader's current decision level. Give the 80% path immediately with minimal cognitive load, and expose the remaining 20% only when the reader drills down.

## Application Across Layers

| Surface | Layer 1 (Immediate) | Layer 2 (On Demand) | Layer 3 (Deep Detail) |
| :--- | :--- | :--- | :--- |
| **API / SDK** | High-level function with sane defaults | Optional config object / builder | Low-level primitives / hooks |
| **CLI** | Minimal required flags, clear `--help` summary | Subcommands & advanced flags | `--verbose` / debug diagnostics |
| **Codebase** | Clean entry module & concise public exports | Focused domain modules | Internal utilities & algorithms |
| **Agent Skills** | `name` + `description` frontmatter | Concise `SKILL.md` workflow | `references/`, `scripts/`, `assets/` |
| **UI / UX** | Primary action & essential state | Expandable sections / "Advanced" | Full raw config / audit logs |

## Practical Patterns

1. **Sane defaults over mandatory config**: A caller should be able to succeed with the fewest possible arguments; override only what differs from the default.
2. **Overview before mechanics**: In any file or module, put public types and high-level orchestration near the top and helper details below.
3. **Split bulky context**: When a doc or `SKILL.md` grows past ~150 lines or mixes rules with long examples, move examples and edge-case matrices to `references/` and link to them.

## Review Checklist

- [ ] Does the default usage require zero boilerplate?
- [ ] Are internal helpers kept unexported/private?
- [ ] Can the reader stop after the first screen and still use the module correctly?
- [ ] Are rare edge-case knobs separated from the common path?
