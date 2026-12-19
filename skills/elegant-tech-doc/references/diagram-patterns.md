# Diagrams and animation

## Choose the form by the stall

| The reader stalls on | Form |
|---|---|
| Concepts, rules or steps that can be said plainly | Prose |
| Enumerations, mappings, comparisons (status codes, fields, settings) | Table |
| Structure, flow, hierarchy, sequence, spatial relationships that words cannot carry | Diagram (SVG) |
| Continuous directional flow, or periodic behaviour | Flowing dashes, or a dot travelling a path |
| One quantity changing over time | Timeline: a cursor over an axis, bars and readings following it |
| Many stages, many branches, state that accumulates | Step-through player: scene tabs, a step list, play / previous / next |
| A value or choice the reader would rather try than be told | Control: an input bound to a live figure, so "what if it were larger?" answers itself |

No form is privileged; prose alone, diagrams alone and a mixture all work. Animation and interactivity cost the most attention, so they earn their place where a static figure cannot carry it.

## Common diagram types

The helpers in [components](components.md) draw nodes, links, badges and moving dots; other shapes come from `el()` or plain SVG.

| To express | Diagram | Notes |
|---|---|---|
| The whole system and who talks to whom | Nodes and links | Flow left to right; mark order with circled numbers ①②③ and explain them in the caption |
| The order of events in one call | Sequence diagram | Fewer participants read better; show success and failure as separate tabs |
| Successive filtering | Numbered circles joined by arrows | The change in the numbers is the information |
| Comparing quantities or proportions | Bars or columns | Mark values past a limit in red |
| Rings, rotations and other spatial structures | A ring with a moving marker | Use ✕ and ✓ for unavailable and chosen |
| A multi-way decision | Diamonds and branches | Keep branch labels short |

## How much text belongs in a figure

No hard limit. Key information first: a few well-chosen labels usually reads better and survives narrow screens. Where a figure genuinely needs more, such as annotating each field of a protocol, include it, provided nothing overlaps a line and it stays legible once scaled. A paragraph that ends up inside a figure usually reads better beneath it.

## Building a player

- One **scene** is one complete path: the most common one first, then a few key branches.
- One new piece of information per step, explained beneath the stage in a single sentence with the key words in bold.
- State accumulates from step to step, so a later step must clear any marker that no longer holds.
- Autoplay dwells a few seconds per step, longer on heavy ones; every step stays clickable.
- The contract is in [components](components.md), and `assets/example-player.html` is a working player.

## Interactive controls

A control answers "what if this value were different?" — a queue depth, a weight, a cache size — where a table of cases would be longer and harder to compare. Each control asks the reader to do work, so a few of them read better than many; the current value belongs beside the control; and the default should already teach something, because a screenshot, a print and a reader who never touches it all see only that state. The wiring is `bindInputs(box, render)` in [components](components.md).

## A quantity changing over time

A cursor moves along a time axis while bars and readings follow it: a queue draining, a counter accumulating between refreshes. Write the state as a **pure function of time** and let one `render(t)` redraw everything, instead of animating each part on its own:

```js
function stateAt(t) { /* what is true at t: counts, flags, readings */ }
function render(t) { var s = stateAt(t); /* move the cursor, size the bars, update the readout */ }
```

Any instant can then be rendered in one plain call. That is what makes the figure meaningful when nothing moves: render a key instant under `prefers-reduced-motion`, and the screenshots in `selfcheck.py` show that state rather than an empty frame.

Drive the loop with a timer rather than `requestAnimationFrame`: under the browser's virtual time, which headless screenshots use, rAF advances a handful of frames while timers run at full speed. Let one cycle carry the whole story and then restart, so a reader who looked away can pick it up again without waiting for a reset.

## Practical drawing notes

- A viewBox 960 wide and as tall as the content needs; `svg{width:100%;height:auto}` scales it down but stops growing at 960px (`--fig-max`), so figure text stays near body size on wide pages.
- Leave room between nodes for links and numbers, and stagger lines that converge on one node.
- Labels sit in empty space, never on a curve or a box edge; confirm with a screenshot.
- Where a figure repeats a complex component (say, several clusters), draw one in full and show the others collapsed to a named box.
- Many animations running in one viewport compete for attention. Honour `prefers-reduced-motion`.
