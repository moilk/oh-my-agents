# Self-review checklist

`scripts/selfcheck.py` judges what a machine can judge: conformance (the rules whose violation breaks embedding), JavaScript errors, whether the document overflows horizontally at 380px, and it produces the screenshots. What follows is **what only a person can judge**.

## 1. Content

- [ ] The through-line is clear: after reading, one can say what the document set out to explain. Sections clear their stalls in the order understanding builds, each follows from the last, and the text is neither a running log nor scattershot.
- [ ] Every section, figure and table clears a stall this material actually has, and its form was chosen for that stall. A section that would suit any other document just as well is doing no work.
- [ ] Where the user asked for a dark theme, it reads well with `data-theme="dark"` on the root (`selfcheck.py` adds dark screenshots for it): text contrast, diagrams, tables, code.
- [ ] The wording is professional and exact, with no invented terminology: every noun can be found in the code, the protocol or standard industry usage, and each concept keeps one name throughout.
- [ ] Every fact (default, branch condition, port, threshold, status code) has been checked against the code or configuration, and nothing is called a "default" that the code does not actually default.
- [ ] Only the current final form is described, with no disabled, deprecated or compatibility-only mechanisms.
- [ ] It is written for a newcomer: a term is explained in one sentence where it first appears, no steps are skipped, and nothing the reader already knows is explained again.
- [ ] Each figure, table or animation clears a stall. Would the reader miss anything if it were removed?

## 2. Screenshots (every one that selfcheck lists)

- [ ] No text sits on a line or a box edge, labels are in empty space, and nothing is clipped.
- [ ] Diagram scale is balanced — neither oversized nor undersized; ordinary text inside a figure reads at roughly the body-text size (15px).
- [ ] Colour meaning is consistent (one meaning, one colour), no text is too faint to read, and inline code is clear.
- [ ] At 380px: cards are a single column, wide figures and tables scroll inside themselves, and nothing breaks out horizontally.
- [ ] On the style-conflict host page: headings, inline code, buttons and tables have not been restyled by the host.
- [ ] Players: in every scene and every step, the picture matches the text below it, no marker from the previous step lingers, and the first and last steps have been viewed.
- [ ] Controls: the default state teaches something on its own, and the extremes of each control still draw correctly.

## 3. After you find a problem

Edit the source file in your scratch directory (not the built output), rerun `build.py`, then rerun `selfcheck.py`. Rerun even for a one-line change; do not assume it left the other steps untouched.
