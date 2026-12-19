---
name: elegant-tech-doc
description: Writes elegant technical explainer documents (principles, architecture, flows, mechanisms) as a single self-contained HTML file with inline SVG diagrams, embeddable in other web pages. Use when asked for a technical explainer, a design or principles walkthrough, or a visual explanation of how a system works. Not for API reference, changelogs or plain Markdown notes.
compatibility: Needs bash and Python 3.6+. Screenshots and runtime checks need a headless Chromium (Playwright chrome-headless-shell, google-chrome or chromium); without one, only static checks run.
metadata:
  author: moilkzhang
  version: "1.10.1"
---

# Elegant Tech Doc

The goal is a technical document that is a pleasure to read and to look at, delivered as a **single self-contained HTML file**, ready to be embedded in other web pages.

## Approach

A document exists to serve its reader. Where the reader would **stall** — a term they lack, a structure they cannot picture, a process too long to hold in mind — something on the page has to clear it. Everything below follows from that one idea.

- **Find the stalls, then pick the form.** A stall suggests its own remedy: prose for what can be said plainly, a table for enumerations and comparisons, a diagram for structure, flow, sequence and space, and animation or an interactive component where a static figure cannot carry it. A section that clears no stall earns no place.
- **Keep a through-line.** Decide what the reader should understand by the end, and clear the stalls in the order they occur. Each section grows out of the one before.
- **Write precisely and professionally.** Use the terms the code and the domain use; coin none. A well-turned sentence is welcome when it sharpens a point. See [references/writing.md](references/writing.md).
- **Describe only the current, final form.** Leave out mechanisms that are disabled, deprecated or kept only for compatibility. Write for someone meeting the module for the first time: start simple, go deeper gradually, skip what the reader already knows.
- **Ground every fact.** Check defaults, branches and numbers against the code or configuration, not memory. A value you cannot confirm is called configurable.

## Constraints and defaults

A document is embedded in someone else's page, so four things are binding. `lint_doc.py` fails on the first three; the fourth follows from them and shows up in the screenshots.

- No chrome of its own: no navigation, footer, progress bar, back-to-top button, no `position: fixed`. A `position: sticky` contents list inside the root is fine.
- No `max-width` on the root `.etd`; width belongs to the host. Narrow screens are handled with `@container`, because inside a host the container is not the viewport.
- Every selector scoped under `.etd`, no external resources.
- Wide figures in `.fig` and tables in `.tbl`, so they scroll inside themselves rather than breaking the host layout.

`lint_doc.py` also checks details that keep a document scalable and legible (every `<svg>` has a `viewBox`, ids are unique, responsive rules exist, inline code has a colour); fix what it reports.

Everything else in this skill — the palette, the section shapes, the components, the examples — is a **default that has worked well**. The references show one document's working out: the method carries over, while the sections, figures and colours answered that document's material. Depart from a default when your material gives a reason, and write a component of your own when none of them fits.

## Workflow

1. **Name the reader and their stalls.** Who is reading, and where will they stop? State what they should grasp afterwards in one sentence, then order the sections so each stall is cleared in turn.
2. **Set up the source in a scratch directory.** Copy `assets/skeleton.html` into a working directory outside the repository (e.g. `$(mktemp -d)`). It is a shell — root, two-column layout, contents, one empty section — that suits most explainers; a document whose material wants another shape can reshape it. Components are looked up as the material calls for them. There is no need to read the styles or the helper library; the build inlines them.
3. **Write.** Open each section with the sentence that states its point, then develop it. A contents list helps once the reader could lose their place (markup in [components](references/components.md)).
4. **Build.** `python3 scripts/build.py <scratch>/doc.src.html <destination>/doc.html`
5. **Self-check.** `python3 scripts/selfcheck.py <destination>/doc.html`. Clear every ERROR, then open each screenshot and walk the [self-review checklist](references/self-review.md). Fix the source in the scratch directory and rebuild until clean.
6. **Deliver.** Tell the user where the built file is and how to embed it (see [references/embedding.md](references/embedding.md)). Deliver only the built HTML; the source and screenshots stay in the scratch directory, or go.

## Reading guide

Read only what the task needs:

| When you need to | Read |
|---|---|
| Structure the document, write good prose | [references/writing.md](references/writing.md) |
| Decide colours, type, layout, components | [references/design-system.md](references/design-system.md) |
| Choose a form and draw it: diagram, animation, timeline | [references/diagram-patterns.md](references/diagram-patterns.md) |
| Look up a drawing helper, the player or control API, or contents markup | [references/components.md](references/components.md) |
| Embed into a host page, or debug a style conflict | [references/embedding.md](references/embedding.md) |
| Review your work by hand | [references/self-review.md](references/self-review.md) |
| Diagnose a broken layout or a misbehaving animation | [references/pitfalls.md](references/pitfalls.md) |
