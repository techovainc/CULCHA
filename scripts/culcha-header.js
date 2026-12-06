/* Marks the page as scrolled so the header switches from transparent to white, and shows the menu
 * button once scrolling begins (straight away on a page too short to scroll). */
(function () {
  var body = document.body, root = document.documentElement;
  function update() {
    var scrolled = window.scrollY > 8;
    body.classList.toggle('culcha-scrolled', scrolled);
    body.classList.toggle('culcha-menu-on', scrolled || root.scrollHeight <= window.innerHeight + 8);
  }
  update();
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  window.addEventListener('load', update);
})();
