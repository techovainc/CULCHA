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

/* Artist music player (EZNIRA and Chris Ove pages): one <audio> for the album; the track list picks the track, the bar plays,
 * skips and seeks; the cover shows the playing track's art and its lyrics open under the list. */
(function () {
  [].forEach.call(document.querySelectorAll('[data-culcha-player]'), function (pl) {
    var audio = pl.querySelector('audio'), tracks = [].slice.call(pl.querySelectorAll('.cp-track'));
    var lyr = [].slice.call(pl.querySelectorAll('.cp-lyr')), lyrBox = pl.querySelector('.cp-lyrics');
    var lnk = pl.querySelectorAll('.cp-lnk'), lnkBox = pl.querySelector('.cp-links');
    var play = pl.querySelector('.cp-play'), seek = pl.querySelector('.cp-seek'), cover = pl.querySelector('.cp-cover');
    var cur = pl.querySelector('.cp-cur'), dur = pl.querySelector('.cp-dur'), title = pl.querySelector('.cp-now-title');
    var i = 0, dragging = false;
    var fmt = function (s) { s = Math.max(0, Math.floor(s || 0)); return Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); };
    function load(n, go) {
      i = (n + tracks.length) % tracks.length;
      var t = tracks[i];
      tracks.forEach(function (b) { b.removeAttribute('aria-current'); });
      t.setAttribute('aria-current', 'true');
      audio.src = t.getAttribute('data-src');
      cover.src = t.getAttribute('data-cover');
      title.textContent = t.querySelector('.cp-t').firstChild.textContent;
      dur.textContent = t.querySelector('.cp-d').textContent;
      cur.textContent = '0:00'; seek.value = 0; seek.style.setProperty('--p', '0%');
      var text = lyr[i] ? lyr[i].innerHTML.trim() : '';
      lyrBox.hidden = !text;
      lyrBox.querySelector('pre').innerHTML = text;
      if (lnk[i]) { lnkBox.querySelector('.cp-lk').innerHTML = lnk[i].innerHTML.trim(); lnkBox.hidden = !lnk[i].innerHTML.trim(); }
      if (go) audio.play();
    }
    // nothing loads until the first play: the album cover shows, track 1 is selected
    function toggle() {
      if (!audio.getAttribute('src')) load(i, false);
      if (audio.paused) audio.play(); else audio.pause();
    }
    play.addEventListener('click', toggle);
    pl.querySelector('.cp-prev').addEventListener('click', function () { load(audio.currentTime > 3 ? i : i - 1, true); });
    pl.querySelector('.cp-next').addEventListener('click', function () { load(i + 1, true); });
    tracks.forEach(function (b, n) {
      b.addEventListener('click', function () { if (n === i && audio.getAttribute('src')) toggle(); else load(n, true); });
    });
    audio.addEventListener('play', function () {
      pl.classList.add('is-playing'); play.setAttribute('aria-label', 'Pause');
      [].forEach.call(document.querySelectorAll('audio, video'), function (m) { if (m !== audio) m.pause(); });
    });
    audio.addEventListener('pause', function () { pl.classList.remove('is-playing'); play.setAttribute('aria-label', 'Play'); });
    audio.addEventListener('ended', function () { if (i < tracks.length - 1) load(i + 1, true); });
    audio.addEventListener('loadedmetadata', function () { dur.textContent = fmt(audio.duration); });
    audio.addEventListener('timeupdate', function () {
      if (dragging || !audio.duration) return;
      var p = audio.currentTime / audio.duration;
      seek.value = Math.round(p * 1000); seek.style.setProperty('--p', (p * 100).toFixed(2) + '%');
      cur.textContent = fmt(audio.currentTime);
    });
    seek.addEventListener('input', function () {
      dragging = true; seek.style.setProperty('--p', seek.value / 10 + '%');
      if (audio.duration) cur.textContent = fmt(seek.value / 1000 * audio.duration);
    });
    seek.addEventListener('change', function () {
      dragging = false;
      if (!audio.getAttribute('src')) load(i, false);
      var set = function () { audio.currentTime = seek.value / 1000 * audio.duration; };
      if (audio.duration) set(); else audio.addEventListener('loadedmetadata', set, { once: true });
    });
  });
})();

/* Artist bio dialog: the hero's Bio button opens it; close button, Esc or a click outside closes it. */
(function () {
  [].forEach.call(document.querySelectorAll('.culcha-bio'), function (box) {
    var dlg = box.querySelector('dialog'), btn = box.querySelector('.culcha-bio-btn');
    if (!dlg || !dlg.showModal) return;
    btn.addEventListener('click', function () { dlg.showModal(); });
    dlg.querySelector('.cb-close').addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('click', function (e) {
      var r = dlg.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close();
    });
    dlg.addEventListener('close', function () { btn.focus(); });
  });
})();
