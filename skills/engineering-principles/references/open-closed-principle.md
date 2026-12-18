# Open-Closed Principle (开闭原则)

## Core Idea

Software entities (modules, pipelines, scripts, plugins) should be **open for extension, but closed for modification**. When a new variant arrives along an expected axis of change, extend the system by adding a new unit or registration entry rather than editing existing core logic.

## Practical Patterns

1. **Data-driven registries**:
   - Replace parallel `switch`/`case` blocks (parsing, dispatch, help output, cleanup) with a single table of descriptors processed by generic core logic.
2. **Strategy / Adapter interfaces**:
   - Define a small, stable contract (`Provider`, `Formatter`, `StorageAdapter`) so new implementations plug in without altering the caller.
3. **Composition & hooks over conditionals**:
   - Compose pipelines or middleware instead of inserting feature flags and special-case branches into a monolithic function.
4. **Directory / convention discovery**:
   - Discover skills, plugins, or migrations from a directory convention (`skills/*/SKILL.md`) so adding a new item requires zero edits to central manifests or loaders.

## Guardrail Against Over-Engineering

OCP is a tool against **real, recurring change**, not a mandate to abstract everything upfront:
- **Rule of Three / Known Axis**: Add an extension seam immediately when the domain inherently supports multiple variants (e.g., multiple AI agents, storage backends, parsers); otherwise keep it simple until the second or third concrete variant clarifies the right interface.
- Keep extension contracts small — an overly complex interface is harder to extend than a direct edit.

## Review Checklist

- [ ] Adding a new variant along a known axis of change requires editing how many existing functions? (Target: 0 core logic edits, at most 1 registration line.)
- [ ] Are validation, dispatch, and teardown driven from the same registry/contract rather than separate `switch` blocks?
- [ ] Is every abstraction justified by a real axis of variation rather than speculation?
