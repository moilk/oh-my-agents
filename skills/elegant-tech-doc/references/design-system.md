# Design system

A light-first palette and component set. The styles live in `assets/etd.css`, which the build step inlines, so there is rarely a need to open it. What follows are defaults, chosen for calm reading; adjust them with reason and keep the whole consistent.

## Palette

Page and structure:

| Variable | Value | Use |
|---|---|---|
| `--bg` | #ffffff | Document background |
| `--card` | #ffffff | Section cards |
| `--line` | #e6eaf0 | Borders and dividers |
| `--text` | #1f2937 | Body text |
| `--muted` | #5a6575 | Secondary text |
| `--faint` | #667385 | Least prominent small text |

Semantic colours come in three tones: the base for lines, dots and borders; the dark tone for text; the light tone for fills.

| Meaning | Base | Dark (text) | Light (fill) |
|---|---|---|---|
| blue | #3b82f6 | #1d4ed8 | #eff6ff |
| teal | #14b8a6 | #0f766e | #f0fdfa |
| violet | #8b5cf6 | #6d28d9 | #f5f3ff |
| amber | #f59e0b | #b45309 | #fffbeb |
| rose | #ef4444 | #dc2626 | #fef2f2 |
| green | #16a34a | #15803d | #f0fdf4 |

Base colours used directly as text look washed out (blue about 3.7:1 against white, green about 3.3:1); text takes the dark tone.

## Using colour

- Colour carries **meaning**, and one meaning keeps one colour throughout. A common convention: blue for the main flow or current step, teal for data and metrics, violet for configuration and events, amber for degradation or caution, red for failure or exclusion, green for success or selection, grey for neutral.
- Markup uses tone classes (`n-blue`, `tx-teal`, `ln-violet`; arrows via `url(#etd-ar-blue)`) rather than hex values, so a theme change touches one place.
- Within a figure, most elements stay grey and colour marks only what matters; the page stays calmer.

## Dark theme

Documents are light, and the root carries no `data-theme` unless the user asks for a dark theme. The stylesheet has a dark palette for that case: `data-theme="dark"` forces it, `data-theme="auto"` follows the system setting. Only the variables above are redefined — surfaces, text, and the dark and light tones of each semantic colour — so anything reading a variable or a tone class follows along. Colours added by hand as variables rather than hex values follow whichever theme is on.

## Type and spacing

| Element | Default |
|---|---|
| Page title | 26px |
| Section heading | 20px, with a rounded number tile on the left |
| Body text | 15px, line height 1.75; `.lead` 14.5px; `.note` 13px |
| Inline code | Dark #0f172a on #eef2f7, monospace, 0.87em |
| Section card | White in the light theme, 1px pale border, 16px radius, barely-there shadow, about 26×30px padding |
| Text inside SVG | 14px titles, 12px annotations; smaller text becomes hard to read once scaled, so ordinary figure text sits near the 15px body size |

Fonts come from the reader's system: the root sets a plain family stack (sans for text, `ui-monospace` for code) and the browser falls back for whatever is missing. Embedded or CDN fonts break both self-containment and the reader's own type settings.

## Components

`.sec` section card · `.cards/.card` concept cards (auto-fit grid, single column on narrow screens; top-rule variants `.t-blue` `.t-teal` `.t-violet` `.t-amber`) · `.tbl > table` table · `pre` code block (long lines scroll inside the block) · `a` link · `blockquote` quotation · `.callout` one-sentence takeaway inside a section (not a document summary) · `.chip` status-code badge (variants `.c-amber` `.c-rose` `.c-violet` `.c-green`) · `.fig` with `.cap` figure and caption · `.eq` display formula with `.eq-no` number · `.player` step-through player · `.ctlset > .inputs` control bar over a live figure (range, number or select, each with an `output` showing its value).

That list is a vocabulary, not a closed set. Where a document needs something it lacks — a comparison strip, a state timeline, a diff view — a few lines of CSS in the document's own `<style>` give it a home. Drawn from the same materials (the tone variables, the same border, radius and spacing, the same caption housing) it reads as part of the page rather than an insert, and follows the dark theme for free. The embedding rules carry over unchanged: scoped under `.etd`, sized with `@container`, quiet under `prefers-reduced-motion`.

## Figures, tables, formulas

Give every diagram, table and display formula the same housing, and number them as a paper does:

```html
<div class="fig"><svg viewBox="0 0 960 240" role="img" aria-label="…what the figure shows…">…</svg></div>
<p class="cap"><b>Figure 1</b> …what to look for…</p>

<p class="cap top"><b>Table 1</b> …</p>
<div class="tbl"><table>…</table></div>

<div class="eq"><span class="eq-body">…</span><span class="eq-no">(1)</span></div>
```

- A diagram goes in `.fig`, a table in `.tbl`, a formula in `.eq`, so each gets scrolling, a caption and the shared look; a bare `<svg>` or `<table>` in the text has none of them.
- Numbers run in reading order: `Figure 1`, `Table 1`, `(1)`. Captions sit below figures and above tables (`.cap`, label in `<b>`); the formula number is right-aligned in `.eq-no`. Prose refers to them by number ("see Figure 1").
- The `aria-label` says what the figure shows; the caption says what to look for. A screen reader hears the first, a reader sees both.
- A short one-section note may drop the numbering, and with it the captions.

## Layout

- Each section opens with a `.lead` sentence stating its point, so a reader skimming still follows the argument. The order of the sections themselves is a writing question: [writing](writing.md).
- Generous whitespace beats a crowded page.
