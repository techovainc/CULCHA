/* Marks the page as scrolled so the header switches from transparent to white. */
(function () {
  var body = document.body;
  function update() { body.classList.toggle('culcha-scrolled', window.scrollY > 8); }
  update();
  window.addEventListener('scroll', update, { passive: true });
})();
