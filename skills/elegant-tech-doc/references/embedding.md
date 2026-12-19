# Embedding guide

The document is **one self-contained HTML file**: styles, scripts and SVG are all inline, with no external dependencies. The root container is `<div class="etd">`.

## Option 1: iframe (simplest, fully isolated styles)

```html
<iframe src="doc.html" style="width:100%;border:0" id="doc"></iframe>
```

For automatic height, add a small optional snippet inside the document and listen for it in the host.

```html
<!-- inside the document, in a <script> within .etd -->
<script>
new ResizeObserver(function () {
  parent.postMessage({ type: 'etd-height', h: document.documentElement.scrollHeight }, '*');
}).observe(document.querySelector('.etd'));
</script>

<!-- in the host page -->
<script>
addEventListener('message', function (e) {
  if (e.data && e.data.type === 'etd-height') document.getElementById('doc').style.height = e.data.h + 'px';
});
</script>
```

## Option 2: inline fragment (blends into the host)

Run `scripts/extract_fragment.py doc.html out.html` to extract the `<style>` plus `<div class="etd">…</div>` (inline script included), then paste the result into the host page.

- Every selector begins with `.etd`, so the host is unaffected; animation names and marker ids carry the `etd-` prefix.
- Embedding check: `scripts/selfcheck.py` builds a host page whose styles interfere, and screenshots it.
- Several documents on one page: the arrow-marker ids `etd-ar-*` are duplicated but identical, so the browser's first definition serves all of them. If the first copy sits in a hidden container (a collapsed tab), the markers stop resolving; if the host uses the same id, change the prefix.
- The root uses `container-type: inline-size`, so layout follows the **container's width** rather than the viewport's; the document adapts inside a sidebar, a dialog or a card.

## Fitting into the host page

By default the root has a white background (`--bg`) and 16px of padding, so opened on its own it is a complete reading page. When embedding in an existing layout, append one line to the fragment's styles to make the background transparent and align it with the host:

```css
.etd{background:transparent;padding:0}
```

## Dark theme

The root is light, with no `data-theme`. When a dark theme is wanted, `<div class="etd" data-theme="dark">` forces dark and `data-theme="auto"` follows `prefers-color-scheme`; a host with its own theme switch sets the attribute from its script. The variables behind both palettes are in [design-system](design-system.md).

## Diagnosing host conflicts

| Symptom | Cause | Remedy |
|---|---|---|
| Text inside figures changes colour or font | The host styles `svg text` with `!important`, which outranks `.etd svg text{font-family:inherit}` and the class selectors | Add `!important` to the fill of `.etd .tx-*` |
| A figure stretches very tall | The host gives svg a fixed height, possibly with `!important`, which outranks the root's `svg{height:auto}` | Remove the host's height rule, or add `!important` inside `.fig` |
| Horizontal overflow on narrow screens | The host container has `min-width` without `overflow: hidden` | Give the embedding slot `min-width: 0`; figures and tables scroll internally |
| Player buttons are restyled | The host has global `button` rules that outrank `.etd .ctrl button` | Raise the specificity of the player button rules |
| The script does not run | The host inserted the fragment with `innerHTML`, which does not execute scripts | Use an iframe, or recreate the `<script>` nodes after insertion |

## What breaks an embed

The four binding rules are listed in [SKILL](../SKILL.md), and `lint_doc.py` enforces all but the last. This guide covers the other direction: what a host page can do to the document, which is what the table above diagnoses.