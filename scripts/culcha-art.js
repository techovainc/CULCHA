/* Painted design behaviour: parallax photos (Vision page) and the festival timeline. */

/* Parallax for the photos inside the painted brush strokes (Vision page): each photo drifts more
 * slowly than the page while its stroke (the mask) scrolls normally. Sets --culcha-py on each image;
 * culcha-art.css applies it with `translate`. Off for people who prefer reduced motion. */
(function () {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var imgs = [].slice.call(document.querySelectorAll('[data-culcha-parallax] img'));
  if (!imgs.length) return;
  var SPEED = 0.2, ROOM = 0.13;   // share of the scroll the photo lags by; max shift, share of the stroke's height
  var ticking = false;
  function update() {
    ticking = false;
    var mid = window.innerHeight / 2;
    imgs.forEach(function (img) {
      var box = img.parentNode.getBoundingClientRect();
      if (box.bottom < -200 || box.top > window.innerHeight + 200) return;
      var max = box.height * ROOM;
      var y = -(box.top + box.height / 2 - mid) * SPEED;
      img.style.setProperty('--culcha-py', Math.max(-max, Math.min(max, y)).toFixed(1) + 'px');
    });
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  update();
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);
})();

/* Festival timeline: when it comes into view the brush line paints down the centre, then the places and events wipe
 * in left to right one after another; ones further down wait until they scroll into view. */
(function () {
  var tl = document.getElementById('culcha-timeline');
  if (!tl) return;
  var items = [].slice.call(tl.querySelectorAll('.tl > li'));
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) {
    tl.classList.remove('tl-js');
    return;
  }
  var seen = [], next = 0, busy = false;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { seen[items.indexOf(e.target)] = true; io.unobserve(e.target); }
    });
    run();
  }, { rootMargin: '0px 0px -8% 0px' });
  function run() {
    if (busy || next >= items.length || !seen[next]) return;
    busy = true;
    items[next++].classList.add('tl-in');
    setTimeout(function () { busy = false; run(); }, 230);
  }
  function go() {
    tl.classList.add('tl-go');
    setTimeout(function () { items.forEach(function (li) { io.observe(li); }); }, 450);
  }
  // start once the timeline (below the hero) comes into view
  var start = new IntersectionObserver(function (entries) {
    if (entries.some(function (e) { return e.isIntersecting; })) { start.disconnect(); go(); }
  }, { rootMargin: '0px 0px -15% 0px' });
  start.observe(tl.querySelector('.tl-wrap'));
})();

/* Brush strokes paint themselves in: .cd-on on each stroke (or the element carrying it) the first time it comes into
 * view; culcha-art.css does the wipe. The <head> script only adds .cd-js when motion is welcome. */
(function () {
  window.culchaDraw = true;
  var root = document.documentElement;
  if (!root.classList.contains('cd-js')) return;
  if (!('IntersectionObserver' in window)) { root.classList.remove('cd-js'); return; }
  var els = [].slice.call(document.querySelectorAll(
    '#comp-l4kh7075, #comp-lep3b53k, #comp-lep38opl, #comp-lsqkfv6i, #comp-lewgt4wd, #comp-lndgo347, #comp-lewh1mt6,' +
    '#comp-l1gyjn2k, #comp-lxn4k55r, #comp-l1gyjpl8, #comp-lf1mpnlo, #comp-lszmcmng,' +
    '.culcha-timeline h2, #comp-lgtw6txl .r72D1C, .culcha-paint i, .culcha-brush, .culcha-brush-left,' +
    '.culcha-podcast h1, .culcha-vpage h1, .vp-list-title, .culcha-about h1, .ab-text h2, .ab-programs h2, .vo-head h2, .gv-give-text h2, #comp-lszmyppq, #comp-l1gymiaq3, #comp-lxnb7sr6, #comp-lyd5nxpm, #comp-ltnfgcui, #comp-lxkxpft1, #comp-lsyair3s,' +
    '#comp-lsyaxf2q3, #comp-lsy8eftt, .culcha-vinyls h2, .vinyl, .culcha-uline, .culcha-swash'));
  // A stroke that is itself clipped (.culcha-paint i, .culcha-brush...) starts with no visible area, which some browsers
  // never report as in view, so those are watched through their parent element.
  var own = function (el) { return el.matches('.culcha-paint i, .culcha-brush, .culcha-brush-left'); };
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      (e.target._cdKids || [e.target]).forEach(function (el) { el.classList.add('cd-on'); });
    });
  }, { rootMargin: '0px 0px -12% 0px' });
  els.forEach(function (el) {
    var t = own(el) ? el.parentNode : el;
    if (t !== el) { if (!t._cdKids) { t._cdKids = []; io.observe(t); } t._cdKids.push(el); }
    else io.observe(t);
  });

  // Dot ornaments as paint drops: the same shapes as dots.svg (scripts/art/generate.py, dots()), one element per dot.
  var NS = 'http://www.w3.org/2000/svg', COLORS = ['#E8141B', '#8F1FD0', '#1A2EDC', '#F2A814'];
  function drops() {
    // the 17 dots (teardrop + 8 pairs) appear in a random order, a new one each time
    var order = [];
    for (var k = 0; k < 17; k++) order.push(k);
    for (var j = order.length - 1; j > 0; j--) { var r = Math.floor(Math.random() * (j + 1)), t = order[j]; order[j] = order[r]; order[r] = t; }
    var delay = function (k) { return 'style="--dd:' + (0.05 + order[k] * 0.09 + Math.random() * 0.05).toFixed(2) + 's" '; };
    var svg = '<svg xmlns="' + NS + '" viewBox="0 0 420 44" preserveAspectRatio="xMidYMid meet">' +
      '<filter id="cdp"><feTurbulence type="fractalNoise" baseFrequency="0.3" numOctaves="2" seed="6"/>' +
      '<feDisplacementMap in="SourceGraphic" scale="2.2"/></filter><g filter="url(#cdp)">' +
      '<path class="d" ' + delay(0) + 'd="M210,7 C219,20 218,35 210,35 C202,35 201,20 210,7Z" fill="#F2A814"/>';
    var n = 1;
    for (var i = 1; i <= 8; i++) {
      var rad = Math.max(3.2, 9.5 - i * 0.8), dx = 16 + i * 23, cy = 22 + (i % 2 ? 1.5 : -1.5);
      [-1, 1].forEach(function (sx) {
        svg += '<circle class="d" ' + delay(n++) + 'cx="' + (210 + sx * dx) + '" cy="' + cy + '" r="' + rad.toFixed(1) +
          '" fill="' + COLORS[(i - 1) % 4] + '"/>';
      });
    }
    return svg + '</g></svg>';
  }
  ['footer[id]'].forEach(function (sel) {
    var host = document.querySelector(sel);
    if (!host) return;
    var span = document.createElement('span');
    span.className = 'culcha-drops';
    span.setAttribute('aria-hidden', 'true');
    span.innerHTML = drops();
    host.appendChild(span);
    io.observe(span);
  });
})();

/* Wildlife page, Our Story: the gold brush stroke down its left edge paints down as the panel scrolls through the
 * window, from when its top passes 85% of the way down to when its bottom does (--wl-p, 0 to 1). */
(function () {
  var el = document.querySelector('.wl-story');
  if (!el) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  el.classList.add('wl-line-js');
  var ticking = false;
  function update() {
    ticking = false;
    var r = el.getBoundingClientRect(), line = window.innerHeight * 0.85;
    var p = (line - r.top) / r.height;
    el.style.setProperty('--wl-p', Math.max(0, Math.min(1, p)).toFixed(4));
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);
  update();
})();

/* Art page intro: the photo behind the title and description drifts more slowly than the page (--art-py), up to
 * 18% of the section's height either way (the photo is 40% taller than the section). */
(function () {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var boxes = [].slice.call(document.querySelectorAll('[data-culcha-bg-parallax]'));
  if (!boxes.length) return;
  var ticking = false;
  function update() {
    ticking = false;
    boxes.forEach(function (box) {
      var r = box.getBoundingClientRect(), img = box.querySelector('img');
      if (!img || r.bottom < -200 || r.top > window.innerHeight + 200) return;
      var max = r.height * 0.18, y = -(r.top + r.height / 2 - window.innerHeight / 2) * 0.3;
      img.style.setProperty('--art-py', Math.max(-max, Math.min(max, y)).toFixed(1) + 'px');
    });
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
  update();
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);
})();
