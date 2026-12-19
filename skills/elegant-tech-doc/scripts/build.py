#!/usr/bin/env python3
"""Assemble a content source file into one self-contained HTML document.

Usage: build.py <src.html> <out.html>

The source file (see assets/skeleton.html) holds three placeholders, each replaced verbatim at build time:
    /* @etd:css */      -> assets/etd.css   (theme styles, inside <style>)
    /* @etd:lib */      -> assets/etd.js    (drawing and player library, at the start of the content script's IIFE)
    <!-- @etd:defs -->  -> the arrow-marker definitions (exactly one copy per document)

This way you edit only a short content file; the styles and the library never need to enter your context.
"""
import os
import sys

TONES = ['gray', 'blue', 'teal', 'violet', 'amber', 'rose', 'green']


def defs_svg():
    items = []
    for t in TONES:
        cls = 'mk' if t == 'gray' else 'mk-' + t
        items.append(
            '<marker id="etd-ar-%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path class="%s" d="M0,0L10,5L0,10z"/></marker>' % (t, cls))
    return ('<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>\n'
            + '\n'.join(items) + '\n</defs></svg>')


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    here = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.join(here, '..', 'assets')
    src = open(sys.argv[1], encoding='utf-8').read()
    css = open(os.path.join(assets, 'etd.css'), encoding='utf-8').read()
    lib = open(os.path.join(assets, 'etd.js'), encoding='utf-8').read()
    missing = [m for m in ('/* @etd:css */', '/* @etd:lib */', '<!-- @etd:defs -->') if m not in src]
    if missing:
        sys.exit('Source file is missing placeholders: ' + ', '.join(missing))
    out = (src.replace('/* @etd:css */', css)
              .replace('/* @etd:lib */', lib)
              .replace('<!-- @etd:defs -->', defs_svg()))
    open(sys.argv[2], 'w', encoding='utf-8').write(out)
    print('%s  (%d bytes)' % (sys.argv[2], len(out.encode('utf-8'))))


if __name__ == '__main__':
    main()