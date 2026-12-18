# Code as Documentation (代码即文档)

## Core Idea

External documentation drifts; code is executed every day. Invest effort in making types, names, control flow, and data tables read like a clear specification.

## Practical Patterns

1. **Encode intent in types and names**:
   - Replace opaque primitives (`timeout: number`, `flag: boolean`) with explicit units, enums, or named options (`timeoutMs`, `mode: "dry-run" | "apply"`).
   - Name functions as domain actions (`syncPluginSymlinks`, `validateManifestVersions`) rather than vague verbs (`handleData`, `doProcess`).
2. **Replace prose duplication with declarative structures**:
   - A single declarative table (routes, agent targets, manifest schema, state transitions) documents the system *and* drives runtime behavior.
3. **Make control flow flat and linear**:
   - Use guard clauses / early returns to surface preconditions clearly at the top of a function.
   - Extract complex boolean conditions into well-named predicates (`isManagedSymlink`, `hasValidFrontmatter`).
4. **High-signal comments only**:
   - Good comment: explains a subtle invariant, external protocol quirk, performance constraint, or why a simpler approach failed.
   - Bad comment: `# increment counter by 1` or `# validate manifests` directly above `validate_manifests()`.
5. **Executable examples over static prose**:
   - Prefer concise unit tests and runnable templates over long paragraphs explaining expected inputs/outputs.

## Review Checklist

- [ ] Are there any comments that simply restate what the code already says?
- [ ] Are magic literals replaced with named constants or enums?
- [ ] Do function/parameter names make call sites readable without hovering for definitions?
- [ ] Is there any duplicated list/config maintained separately in code and docs that should have a single source of truth?
