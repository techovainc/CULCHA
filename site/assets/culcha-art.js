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
