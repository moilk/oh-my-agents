#!/usr/bin/env python3
"""One-stop self-check: run every check a machine can make on a built document and list the screenshots a person must still look at.

Usage:
    selfcheck.py <doc.html> [--out DIR] [--chrome PATH]

What it does:
  1. lint_doc.py conformance check, including the rendered DOM (duplicate ids, missing viewBox, text contrast)
  2. Runs the page in a real browser: captures JavaScript errors, detects horizontal overflow of .etd at 380px, and
     counts SVGs and players
  3. Writes screenshots to DIR (default /tmp/etd-check; old pngs are cleared first): the whole page at wide and at
     narrow width (at the page's actual height), a host page whose styles interfere, and every step of every scene
     of every player
  4. Prints the screenshot list. A machine cannot tell whether text sits on a line or whether the palette feels
     right; open each image yourself and work through references/self-review.md.

Exit code: 1 if there is any ERROR, JavaScript error or narrow-screen overflow; 0 otherwise (screenshots still need a look).
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE_HEAD = ('<script>window.__etdErr=[];window.addEventListener("error",function(e){window.__etdErr.push(String(e.message))});'
              'window.addEventListener("unhandledrejection",function(e){window.__etdErr.push("promise: "+e.reason)});</script>')
PROBE_TAIL = ('<script>(function(){function go(){var r=document.querySelector(".etd"),h=document.documentElement;'
              'h.setAttribute("data-etd-errors",window.__etdErr.join(" | "));'
              'if(r){h.setAttribute("data-etd-overflow",String(Math.max(0,r.scrollWidth-r.clientWidth)));'
              'h.setAttribute("data-etd-svgs",String(r.querySelectorAll("svg").length));'
              'var ps=[];[].forEach.call(r.querySelectorAll("[data-etd-states]"),function(p){'
              'ps.push(p.getAttribute("data-etd-idx")+"="+p.getAttribute("data-etd-states"))});'
              'h.setAttribute("data-etd-players",ps.join(";"))}'
              'h.setAttribute("data-etd-height",String(Math.ceil(h.scrollHeight)))}'
              'if(document.readyState==="complete")setTimeout(go,300);else addEventListener("load",function(){setTimeout(go,300)})})();</script>')


def find_chrome(explicit):
    if explicit:
        return explicit
    if os.environ.get('CHROME_BIN'):
        return os.environ['CHROME_BIN']
    hs = sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell')))
    if hs:
        return hs[-1]
    for b in ('google-chrome', 'chromium', 'chromium-browser'):
        for p in os.environ.get('PATH', '').split(os.pathsep):
            if os.access(os.path.join(p, b), os.X_OK):
                return os.path.join(p, b)
    return None


def probe(chrome, doc, width):
    """Render with the probe injected and return the data-etd-* attributes set on <html>."""
    src = open(doc, encoding='utf-8').read()
    src = src.replace('<head>', '<head>' + PROBE_HEAD, 1) if '<head>' in src else PROBE_HEAD + src
    src = src.replace('</body>', PROBE_TAIL + '</body>', 1) if '</body>' in src else src + PROBE_TAIL
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'probe.html')
        open(p, 'w', encoding='utf-8').write(src)
        r = subprocess.run([chrome, '--no-sandbox', '--disable-gpu', '--window-size=%d,900' % width, '--dump-dom',
                            '--virtual-time-budget=5000', 'file://' + p],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90, cwd=td)
    dom = r.stdout.decode('utf-8', 'replace')
    m = re.search(r'<html[^>]*>', dom)
    tag = m.group(0) if m else ''
    return {k: (re.search(r'data-etd-%s="([^"]*)"' % k, tag) or [None, ''])[1] for k in ('errors', 'overflow', 'svgs', 'players', 'height')}


def shot(doc, out, width, height, query='', only=''):
    cmd = [os.path.join(HERE, 'screenshot.sh'), doc, out, '--width', str(width), '--height', str(height)]
    if query:
        cmd += ['--query', query]
    if only:
        cmd += ['--only', only]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('doc')
    ap.add_argument('--out', default='/tmp/etd-check')
    ap.add_argument('--chrome')
    a = ap.parse_args()
    doc = os.path.abspath(a.doc)
    os.makedirs(a.out, exist_ok=True)
    bad = False

    chrome = find_chrome(a.chrome)
    for old in glob.glob(os.path.join(a.out, '*.png')):   # clear old images so stale screenshots do not mix in
        os.remove(old)

    print('== 1. Conformance check ==')
    cmd = [sys.executable, os.path.join(HERE, 'lint_doc.py'), doc] + (['--chrome', chrome] if chrome else ['--no-dom'])
    r = subprocess.run(cmd, stdout=subprocess.PIPE)
    print(r.stdout.decode('utf-8', 'replace').rstrip())
    bad |= r.returncode != 0

    if not chrome:
        print('\nNo headless browser found: skipping the runtime checks and screenshots (set CHROME_BIN and retry).')
        sys.exit(1 if bad else 0)
    os.environ['CHROME_BIN'] = chrome

    print('\n== 2. Runtime checks ==')
    wide = probe(chrome, doc, 1100)
    narrow = probe(chrome, doc, 380)
    if wide['errors']:
        print('ERROR JavaScript error: ' + wide['errors'])
        bad = True
    else:
        print('OK    no JavaScript errors')
    ov = int(narrow['overflow'] or 0)
    if ov > 1:
        print('ERROR .etd overflows horizontally by %dpx at 380px: check that wide figures are in .fig, tables in .tbl, and nothing has a fixed width' % ov)
        bad = True
    else:
        print('OK    no horizontal overflow at 380px')
    print('INFO  svg count %s' % (wide['svgs'] or '?'))

    print('\n== 3. Screenshots (open each one and look) ==')
    files = []
    def page_h(probe_result):
        try:
            return max(600, min(int(probe_result['height']) + 20, 15000))
        except (TypeError, ValueError):
            return 2000
    for name, w, h, label in (('wide.png', 1100, page_h(wide), 'Whole page, wide (1100px)'),
                              ('narrow.png', 380, page_h(narrow), 'Whole page, narrow (380px)')):
        p = os.path.join(a.out, name)
        if shot(doc, p, w, h):
            files.append((p, label + ('; the part beyond 15000px was not captured' if h >= 15000 else '')))
    theme = re.search(r'<div[^>]*class="[^"]*\betd\b[^"]*"[^>]*data-theme="(dark|auto)"', open(doc, encoding='utf-8').read())
    if theme and theme.group(1) == 'auto':   # headless renders light by default: force a dark copy so the dark palette is seen too
        dk = os.path.join(a.out, 'dark.html')
        open(dk, 'w', encoding='utf-8').write(open(doc, encoding='utf-8').read().replace('data-theme="auto"', 'data-theme="dark"', 1))
        for name, w, h, label in (('wide-dark.png', 1100, page_h(wide), 'Whole page, wide, dark theme'),
                                  ('narrow-dark.png', 380, page_h(narrow), 'Whole page, narrow, dark theme')):
            if shot(dk, os.path.join(a.out, name), w, h):
                files.append((os.path.join(a.out, name), label))
    host = os.path.join(a.out, 'host.html')
    subprocess.run([sys.executable, os.path.join(HERE, 'extract_fragment.py'), doc, host, '--hostile-host'],
                   stdout=subprocess.DEVNULL)
    if os.path.exists(host) and shot(host, os.path.join(a.out, 'host.png'), 900, 2300):
        files.append((os.path.join(a.out, 'host.png'), 'Host page with interfering styles (narrow column plus global rules): is the document polluted, does it break the column?'))
    multi = wide['players'].count('=') > 1
    for item in [x for x in wide['players'].split(';') if x]:
        idx, _, states = item.partition('=')
        for sc in states.split(','):
            k, _, n = sc.partition(':')
            for i in range(1, int(n or 0) + 1):
                p = os.path.join(a.out, 'player%s_%s_%d.png' % (idx if multi else '', k, i))
                if shot(doc, p, 1100, 800, '?etd_scene=%s&etd_step=%d' % (k, i), '[data-etd-idx="%s"]' % idx):
                    files.append((p, 'Player%s, scene %s, step %d' % (' #' + idx if multi else '', k, i)))
    for p, d in files:
        print('  %s   %s' % (p, d))

    print('\n== 4. Then review by hand ==')
    print('  Walk through references/self-review.md against the screenshots above.')
    print('\nResult: ' + ('ERRORS found, fix them' if bad else 'machine checks passed (still look at every screenshot)'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()