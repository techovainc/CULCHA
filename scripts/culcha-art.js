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
