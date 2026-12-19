#!/usr/bin/env python3
"""Extract a fragment that can be pasted into a host page: <style> + <div class="etd">…</div> (inline script included).

Usage:
    extract_fragment.py <doc.html> <out.html>                  extract the fragment
    extract_fragment.py <doc.html> <out.html> --hostile-host   build a host page whose own styles interfere (a 360px
                                                               narrow column plus a pile of global rules); screenshot it
                                                               with screenshot.sh to check the document is not polluted
"""
import re
import sys

HOSTILE_CSS = """
body{margin:0;padding:24px;font:14px/1.2 Georgia,serif;color:#c00;background:#fff3e0}
svg text{font-family:Georgia}
code{color:#fff;background:#222;font-size:20px}
button{background:#000;color:#0f0;border:3px solid red;padding:20px}
table{border:4px dashed red}
h1,h2,h3{color:red;font-size:40px;margin:30px 0}
p{margin:30px 0}
a{color:red}
.side{width:360px;border:2px solid #333;padding:8px;background:#fff}
.main{display:flex;gap:16px}
.col{flex:1;min-width:0;border:2px solid #333;padding:8px;background:#fff}
"""


def extract(src):
    styles = re.findall(r'<style[^>]*>.*?</style>', src, re.S | re.I)
    m = re.search(r'<div class="etd"[^>]*>', src)
    if not styles or not m:
        sys.exit('Cannot find <style> or <div class="etd">; this is not a document built from the elegant-tech-doc skeleton')
    depth, end = 0, None
    for t in re.compile(r'<(/?)div\b[^>]*>', re.I).finditer(src, m.start()):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            end = t.end()
            break
    if end is None:
        sys.exit('Unbalanced <div> tags; cannot extract')
    return '\n'.join(styles) + '\n' + src[m.start():end] + '\n'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    hostile = '--hostile-host' in sys.argv
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    frag = extract(open(args[0], encoding='utf-8').read())
    if hostile:
        frag = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>' + HOSTILE_CSS + '</style></head><body>'
                '<div class="main"><div class="side">' + frag + '</div><div class="col"><p>Host page body.</p></div></div>'
                '</body></html>')
    open(args[1], 'w', encoding='utf-8').write(frag)
    print('%s  (%d bytes)' % (args[1], len(frag.encode('utf-8'))))


if __name__ == '__main__':
    main()