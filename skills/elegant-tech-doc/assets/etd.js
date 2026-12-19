/* etd.js: drawing helpers and the player library. scripts/build.py inlines it at the start of the document's IIFE, so nothing leaks into the global scope. */
var root = (document.currentScript && document.currentScript.closest('.etd')) || document.querySelector('.etd');
  if (!root) return;
  var NS = 'http://www.w3.org/2000/svg';
  var REDUCE = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  /* ---------- Basics ---------- */
  function $(sel, ctx) { return (ctx || root).querySelector(sel); }
  function el(tag, attrs, parent, text) {
    var e = document.createElementNS(NS, tag);
    if (attrs) for (var k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function vw(t) { var w = 0; for (var i = 0; i < t.length; i++) w += t.charCodeAt(i) > 0x2e7f ? 1 : 0.55; return w; }

  /* ---------- Primitives: colour only through tone names (blue teal violet amber rose green gray), never hex ---------- */
  function node(p, x, y, w, h, title, sub, tone) {
    var g = el('g', null, p);
    el('rect', { x: x, y: y, width: w, height: h, rx: 12, class: 'n n-' + tone }, g);
    el('text', { x: x + w / 2, y: y + (sub ? h / 2 - 3 : h / 2 + 5), 'text-anchor': 'middle', class: 'tx b tx-' + tone }, g, title);
    if (sub) el('text', { x: x + w / 2, y: y + h / 2 + 16, 'text-anchor': 'middle', class: 'tx-sub' }, g, sub);
    return g;
  }
  function pill(p, cx, cy, text, tone) {
    var w = Math.max(44, vw(text) * 13 + 22), g = el('g', null, p);
    el('rect', { x: cx - w / 2, y: cy - 13, width: w, height: 26, rx: 13, class: 'n n-' + tone }, g);
    el('text', { x: cx, y: cy + 4.5, 'text-anchor': 'middle', class: 'tx tx-' + tone }, g, text);
    return g;
  }
  function link(p, d, tone, o) {
    o = o || {};
    return el('path', { d: d, class: 'ln ln-' + tone + (o.dash ? ' dash' : '') + (o.flow ? ' flow' : ''), 'marker-end': 'url(#etd-ar-' + tone + ')' }, p);
  }
  // Place a circled number on a path. Keep only ①②③ in the figure and explain them in the caption below.
  function badge(p, pathEl, frac, label, tone) {
    var pt = pathEl.getPointAtLength(pathEl.getTotalLength() * frac), g = el('g', null, p);
    el('circle', { cx: pt.x, cy: pt.y, r: 12, class: 'n n-' + tone }, g);
    el('text', { x: pt.x, y: pt.y + 5, 'text-anchor': 'middle', class: 'tx b tx-' + tone }, g, label);
  }
  // Loop a dot along several path segments. onTick(legIndex, progress, moving) can drive a linked highlight.
  // Driven by a timer, not rAF: under the browser's virtual time (headless screenshots) rAF barely advances while timers run normally.
  function travel(svg, legs, onTick) {
    var dot = el('circle', { r: 7, class: 'dot', opacity: 0 }, svg), tmp = el('path', { d: legs[0].d, fill: 'none' }, svg);
    if (REDUCE) return;
    var total = 0, vis = true, elapsed = 0;
    legs.forEach(function (l) { l.dur = l.dur || 900; l.pause = l.pause || 300; total += l.dur + l.pause; });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { vis = e[0].isIntersecting; }).observe(svg);
    (function frame() {
      if (vis) {
        var t = elapsed % total, acc = 0;
        for (var i = 0; i < legs.length; i++) {
          var L = legs[i];
          if (t < acc + L.dur) {
            if (tmp.getAttribute('d') !== L.d) tmp.setAttribute('d', L.d);
            var p = (t - acc) / L.dur, pt = tmp.getPointAtLength(tmp.getTotalLength() * p);
            dot.setAttribute('cx', pt.x); dot.setAttribute('cy', pt.y); dot.setAttribute('opacity', 1);
            if (onTick) onTick(i, p, true);
            break;
          }
          if (t < acc + L.dur + L.pause) { dot.setAttribute('opacity', 0); if (onTick) onTick(i, 1, false); break; }
          acc += L.dur + L.pause;
        }
      }
      elapsed += 33;
      setTimeout(frame, 33);
    })();
  }

  /* ---------- Interactive controls: bind inputs to one redraw ----------
     Every input/select inside box is wired; render(values) runs once at start and on each change.
     Values are keyed by the input's name; range and number arrive as numbers. An <output for="name">
     inside the box mirrors the raw value, so the reader always sees the current setting. */
  function bindInputs(box, render) {
    var els = [].slice.call(box.querySelectorAll('input,select'));
    function values() {
      var v = {};
      els.forEach(function (e) {
        v[e.name] = (e.type === 'range' || e.type === 'number') ? +e.value : e.value;
        var out = box.querySelector('output[for="' + e.name + '"]');
        if (out) out.textContent = e.value;
      });
      return v;
    }
    els.forEach(function (e) { e.addEventListener('input', function () { render(values()); }); });
    render(values());
  }

/* ---------- Step-through player (generic). The contract, step semantics and button labels are in references/components.md ---------- */
  function makePlayer(box, cfg) {
    var svg = $('svg', box), layer = el('g', null, svg), panel = el('g', null, svg);
    var update = cfg.setup(layer), keys = Object.keys(cfg.scenes);
    box.setAttribute('data-etd-idx', String(root.querySelectorAll('[data-etd-idx]').length + 1));
    box.setAttribute('data-etd-states', keys.map(function (k) { return k + ':' + cfg.scenes[k].steps.length; }).join(','));
    var cur = { k: keys[0], i: 0 }, playing = false, timer = null;
    var tabs = $('.tabs', box), list = $('.steps', box), cap = $('.pcap', box), playBtn = $('[data-act=play]', box);
    var playLabel = playBtn.textContent, pauseLabel = playBtn.getAttribute('data-pause-label') || 'Pause';
    keys.forEach(function (k) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'tab'; b.textContent = cfg.scenes[k].tab;
      b.onclick = function () { stop(); cur.k = k; cur.i = 0; render(); };
      b.setAttribute('data-k', k); tabs.appendChild(b);
    });
    function render() {
      var sc = cfg.scenes[cur.k], st = sc.init(), step = sc.steps[cur.i];
      for (var k = 0; k <= cur.i; k++) if (sc.steps[k].apply) sc.steps[k].apply(st);
      update(st);
      while (panel.firstChild) panel.removeChild(panel.firstChild);
      if (step.draw) step.draw(el('g', { class: 'fadein' }, panel), st);
      cap.innerHTML = '<b>' + (cur.i + 1) + ' / ' + sc.steps.length + '</b>&ensp;' + step.c;
      list.innerHTML = '';
      sc.steps.forEach(function (s, k) {
        var d = document.createElement('div');
        d.className = 'st' + (k < cur.i ? ' done' : k === cur.i ? ' cur' : '');
        d.innerHTML = '<i>' + (k + 1) + '</i>' + s.t;
        d.onclick = function () { stop(); cur.i = k; render(); };
        list.appendChild(d);
      });
      [].forEach.call(tabs.children, function (b) { b.classList.toggle('on', b.getAttribute('data-k') === cur.k); });
    }
    function tick() {
      var sc = cfg.scenes[cur.k];
      if (!playing) return;
      if (cur.i < sc.steps.length - 1) { cur.i++; render(); timer = setTimeout(tick, sc.steps[cur.i].ms || 3800); } else stop();
    }
    function play() {
      var sc = cfg.scenes[cur.k];
      playing = true; playBtn.textContent = pauseLabel;
      if (cur.i >= sc.steps.length - 1) { cur.i = 0; render(); }
      timer = setTimeout(tick, sc.steps[cur.i].ms || 3800);
    }
    function stop() { playing = false; clearTimeout(timer); playBtn.textContent = playLabel; }
    playBtn.onclick = function () { if (playing) stop(); else play(); };
    $('[data-act=prev]', box).onclick = function () { stop(); if (cur.i > 0) { cur.i--; render(); } };
    $('[data-act=next]', box).onclick = function () { stop(); if (cur.i < cfg.scenes[cur.k].steps.length - 1) { cur.i++; render(); } };
    var q = new URLSearchParams(location.search);
    if (cfg.scenes[q.get('etd_scene')]) cur.k = q.get('etd_scene');
    if (q.get('etd_step')) cur.i = Math.max(0, Math.min(cfg.scenes[cur.k].steps.length - 1, (parseInt(q.get('etd_step'), 10) || 1) - 1));
    render();
  }

  /* ---------- Table of contents: highlight the section currently in view ---------- */
  function initToc() {
    var toc = $('.toc'); if (!toc) return;
    var links = [].slice.call(toc.querySelectorAll('a[href^="#"]'));
    var targets = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
    if (!targets.filter(Boolean).length) return;
    var raf = 0;
    function update() {
      raf = 0;
      var sy = window.scrollY || document.documentElement.scrollTop || 0, y = sy + 120, best = 0;
      for (var k = 0; k < targets.length; k++) {
        var t = targets[k];
        if (t && t.getBoundingClientRect().top + sy <= y) best = k;
      }
      for (var j = 0; j < links.length; j++) links[j].classList.toggle('on', j === best);
    }
    function onScroll() { if (!raf) raf = requestAnimationFrame(update); }
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll);
    update();

    /* Wide containers show the sidebar tree, so the TOC is forced open; narrow containers start collapsed.
       Container width, not viewport width, decides: once embedded the host layout sets the container. */
    if (toc.tagName === 'DETAILS') {
      var WIDE = 1040, wasWide = null;
      function syncOpen() {
        /* The @container rule measures the content box; clientWidth includes the root's padding. */
        var cs = getComputedStyle(root);
        var w = root.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
        var wide = w >= WIDE;
        if (wide !== wasWide) { wasWide = wide; toc.open = wide; }
      }
      if (window.ResizeObserver) new ResizeObserver(syncOpen).observe(root);
      else addEventListener('resize', syncOpen);
      syncOpen();
      toc.addEventListener('click', function (e) {
        /* On narrow containers the list covers the text it links to, so fold it after a jump. */
        if (!wasWide && e.target.closest('a')) toc.open = false;
      });
    }
  }
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', initToc); else initToc();