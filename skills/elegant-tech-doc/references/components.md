# Components and script interfaces

At build time `assets/etd.js` is inlined at the start of your content script's IIFE, so the functions below are available without polluting the global scope. Open its source only if you need to.

## Drawing helpers

| Function | Purpose |
|---|---|
| `$(sel, ctx?)` | Query an element inside the root container |
| `el(tag, attrs, parent, text)` | Create an SVG element |
| `node(parent, x, y, w, h, title, sub, tone)` | Rounded node with a title and an optional subtitle |
| `pill(parent, cx, cy, text, tone)` | Capsule label |
| `link(parent, d, tone, {dash, flow})` | Arrowed connector; `dash` for dashed, `flow` for flowing dashes |
| `badge(parent, pathEl, frac, '①', tone)` | Circled number placed along a path |
| `travel(svg, legs, onTick)` | A dot looping along several path segments, with an optional highlight callback; pauses off screen and honours reduced motion |

Tone values: `blue teal violet amber rose green gray`.

Using `travel`:

```js
var hl = el('rect', { x: 757, y: 92, width: 166, height: 66, rx: 14, class: 'hl', opacity: 0 }, svg);
travel(svg, [{ d: 'M192,120 L333,120', dur: 800, pause: 200 },
             { d: 'M547,120 L758,125', dur: 1000, pause: 1400 }],
       function (i, p, moving) { hl.setAttribute('opacity', i === 1 && !moving ? 1 : 0); });
```

## Interactive controls: bindInputs(box, render)

`box` holds the controls and the figure. `render(values)` runs once at start and on every change; values are keyed by each input's `name`, and `range` / `number` arrive as numbers. An `<output for="name">` inside the box mirrors the raw value, so the reader always sees the current setting.

```html
<div class="ctlset" data-etd="cap">
  <div class="inputs">
    <label>max <input type="range" name="max" min="1" max="16" value="4"><output for="max"></output></label>
    <label>mode <select name="mode"><option>fifo</option><option>lifo</option></select></label>
  </div>
  <div class="fig"><svg viewBox="0 0 960 140" role="img" aria-label="…"></svg></div>
</div>
```

```js
var box = $('[data-etd=cap]'), svg = $('svg', box);
var bar = el('rect', { x: 40, y: 40, width: 0, height: 40, rx: 8, fill: 'var(--blue)' }, svg);
bindInputs(box, function (v) {
  bar.setAttribute('width', v.max * 50);
  bar.setAttribute('fill', v.mode === 'lifo' ? 'var(--rose)' : 'var(--blue)');
});
```

## Player: makePlayer(box, cfg)

See `assets/example-player.html` for the HTML structure. `cfg` has two parts:

- `setup(layer)` creates the persistent elements and returns `update(state)`.
- `scenes` is `{ A: { tab, init(), steps: [{ t, c, apply(state), draw(g, state), ms }] } }`
  - `t` is the step name; `c` is the explanation (HTML; mark key words with `<b>`); `apply` mutates the state; `draw` renders this step's panel; `ms` is the autoplay dwell in milliseconds.
  - The state at step i is `init()` followed by `apply` of steps 0 through i, in order.

Panel coordinates are written as `PY + offset` (PY is the top of the area below the cards), so the panel survives a change in the cards' height.

## Several players

Players are numbered in order of appearance with `data-etd-idx` (1, 2, …). The URL parameters `?etd_scene=` and `?etd_step=` apply to every player at once; the self-check script uses the number to screenshot each player.

## Table of contents

A contents list suits a document with several sections: a **sticky sidebar tree on wide containers**, and on narrow ones the same list, one entry per line, folded under a "Contents" summary, closed by default. The current section is highlighted and each entry jumps to its section. It goes inside `.cols`, beside `.content`.

```html
<div class="layout">
  <header>…</header>
  <div class="cols">
    <details class="toc" open>
      <summary>Contents</summary>
      <div class="toc-list">
        <a href="#sec-overview">1 Overview</a>
        <a href="#sec-concepts">2 Key concepts</a>
      </div>
    </details>
    <div class="content">
      <section class="sec" id="sec-overview">…</section>
      <section class="sec" id="sec-concepts">…</section>
    </div>
  </div>
</div>
```

Link every section id (`#sec-…`). The sidebar is in normal flow and becomes sticky only inside `.etd`; the build's script scroll-spies it, and the styles live in `assets/etd.css`.

**Optional: group a long document into parts.** With many sections (say more than eight) a flat list hides the structure. Inside `.toc-list`, wrap each part in a `.toc-group` with a small `.toc-part` heading; put the number in `.toc-no` so it forms its own column and wrapped lines hang under the title. A closing section or appendix can form a last group. A thin heading before each part's first section in the body echoes the contents.

```html
<div class="toc-group">
  <div class="toc-part"><span>Part I</span>Basics</div>
  <a href="#sec-1"><span class="toc-no">1</span>Objectives and metrics</a>
</div>
```

Layers differ only by type size, grey level and spacing: no background blocks or side bars, and no background on the part heading (the current section keeps `.on`). Keep part names short; the sidebar is about 200px wide, so more than five CJK characters wrap.

## Writing SVG by hand

When you prefer not to draw with JavaScript, write SVG directly and colour it with classes: `<rect class="n n-blue">`, `<text class="tx b tx-blue">`, `<path class="ln ln-teal dash" marker-end="url(#etd-ar-teal)">`.