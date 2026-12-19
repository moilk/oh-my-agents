#!/usr/bin/env bash
# Render an HTML file to PNG so each state can be checked for overlap, overflow and faint colours.
#
# Usage:
#   screenshot.sh <doc.html> <out.png> [--width 1160] [--height 900] [--wait 6000]
#                 [--only '#sec-id'] [--query '?etd_scene=B&etd_step=3']
#
#   --only   Show only the top-level .etd block that contains the element matched by this selector and hide the
#            rest. The selector may point at any descendant, e.g. '#sec-x' or '[data-etd-idx="2"]'; handy for
#            cutting a long document into small shots.
#   --query  Appended to the URL; with the etd_scene / etd_step parameters it jumps straight to a player step.
#   --wait   virtual-time-budget in milliseconds: let animations and scripts settle before the shot.
#
# Browser: CHROME_BIN first, then Playwright's chrome-headless-shell, then google-chrome / chromium.
# chrome-headless-shell is preferred: "google-chrome --headless=new" can crash when called in a loop (Trace/breakpoint
#       trap) and leave stray processes and core files. One process at a time, with a timeout as a backstop.

if [ $# -lt 2 ]; then sed -n '2,15p' "$0"; exit 2; fi
DOC="$1"; OUT="$2"; shift 2
W=1160; H=900; WAIT=6000; ONLY=""; QUERY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --width) W="$2"; shift 2;;
    --height) H="$2"; shift 2;;
    --wait) WAIT="$2"; shift 2;;
    --only) ONLY="$2"; shift 2;;
    --query) QUERY="$2"; shift 2;;
    *) echo "Unknown option: $1" >&2; exit 2;;
  esac
done
[ -f "$DOC" ] || { echo "File not found: $DOC" >&2; exit 2; }

pick_browser() {
  if [ -n "$CHROME_BIN" ] && [ -x "$CHROME_BIN" ]; then echo "$CHROME_BIN"; return; fi
  local hs
  hs=$(ls -d "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell 2>/dev/null | tail -n1)
  if [ -n "$hs" ]; then echo "$hs"; return; fi
  for b in google-chrome chromium chromium-browser; do
    if command -v "$b" >/dev/null 2>&1; then echo "$b"; return; fi
  done
}
BROWSER=$(pick_browser)
[ -n "$BROWSER" ] || { echo "No headless browser found (set CHROME_BIN or install chrome-headless-shell)" >&2; exit 3; }

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
SRC=$(cd "$(dirname "$DOC")" && pwd)/$(basename "$DOC")
TARGET="$SRC"
if [ -n "$ONLY" ]; then
  TARGET="$TMP/only.html"
  # Inject a script before </body>: hide the top-level blocks that do not contain the target; keep the arrow-marker defs (.defs), scripts and styles.
  python3 - "$SRC" "$TARGET" "$ONLY" <<'PYEOF' || { echo "Failed to inject --only" >&2; exit 1; }
import json, sys
src, dst, sel = sys.argv[1:4]
html = open(src, encoding='utf-8').read()
js = ("<script>(function(){var r=document.querySelector('.etd'),t=document.querySelector(" + json.dumps(sel) + ");"
      "if(!r||!t)return;[].forEach.call(r.children,function(c){"
      "if(c.contains(t)||c.classList.contains('defs')||c.tagName==='SCRIPT'||c.tagName==='STYLE')return;"
      "c.style.display='none'})})();</script>")
i = html.rfind('</body>')
html = html[:i] + js + html[i:] if i >= 0 else html + js
open(dst, 'w', encoding='utf-8').write(html)
PYEOF
fi

OUT_DIR=$(cd "$(dirname "$OUT")" && pwd)
OUT_ABS="$OUT_DIR/$(basename "$OUT")"
cd "$TMP"   # core files from a crash land in the temp dir and are removed by the trap
timeout 90 "$BROWSER" --no-sandbox --disable-gpu --hide-scrollbars \
  --window-size="$W,$H" --virtual-time-budget="$WAIT" \
  --screenshot="$OUT_ABS" "file://$TARGET$QUERY" >/dev/null 2>&1
RC=$?
if [ $RC -ne 0 ] || [ ! -s "$OUT_ABS" ]; then echo "Screenshot failed (rc=$RC)" >&2; exit 1; fi
echo "$OUT_ABS"