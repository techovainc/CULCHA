/* Menu tray behaviour for the static CULCHA site.
 * The Wix runtime that used to open the tray and expand dropdowns was removed
 * by the clone, so this re-creates it using the same CSS classes Wix toggles. */
(function () {
  var tray = document.querySelector('div[id^="comp-"][id$="_r_comp-l5k52qk8"]');
  if (!tray) return;
  var overlay = document.getElementById('overlay-' + tray.id);
  var openBtn = document.querySelector('button[id$="_r_comp-l5k57ti5"]');
  var closeBtn = document.querySelector('button[id$="_r_comp-l5k54zpu"]');

  function setOpen(open) {
    tray.classList.toggle('Wy7QN0', open);
    tray.classList.toggle('B_nptD', open);
    document.body.classList.toggle('siteScrollingBlocked', open);
    if (overlay) {
      overlay.style.opacity = open ? '1' : '';
      overlay.style.visibility = open ? 'inherit' : '';
    }
    [openBtn, closeBtn].forEach(function (b) { if (b) b.setAttribute('aria-expanded', String(open)); });
  }

  if (openBtn) {
    openBtn.setAttribute('aria-label', 'Open menu');
    openBtn.addEventListener('click', function (e) { e.preventDefault(); setOpen(true); });
  }
  if (closeBtn) {
    closeBtn.setAttribute('aria-label', 'Close menu');
    closeBtn.addEventListener('click', function (e) { e.preventDefault(); setOpen(false); });
  }
  if (overlay) overlay.addEventListener('click', function () { setOpen(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });

  // Dropdowns: the chevron, or a folder label (data-menu-folder), expands/collapses its sub-items.
  tray.addEventListener('click', function (e) {
    var trigger = e.target.closest('[data-testid="expandablemenu-toggle"], [data-menu-folder]');
    if (!trigger) return;
    e.preventDefault();
    var li = trigger.closest('li');
    var expanded = !li.classList.contains('rErQ82');
    li.classList.toggle('rErQ82', expanded);
    var toggle = li.querySelector('[data-testid="expandablemenu-toggle"]');
    if (toggle) toggle.setAttribute('aria-expanded', String(expanded));
  });
})();
