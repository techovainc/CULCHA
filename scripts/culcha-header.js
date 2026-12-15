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

/* Video page and the artist pages' Videos sections: the player plays the video picked in the row below it. A YouTube
 * video gets its player only when played (youtube-nocookie); the others play in a plain <video>. The arrows (when
 * there are any) scroll the row a page at a time. */
[].forEach.call(document.querySelectorAll('[data-vpage]'), function (page) {
  var stage = page.querySelector('[data-vp-stage]');
  var poster = stage.querySelector('img');
  var play = stage.querySelector('.culcha-video-play');
  var now = page.querySelector('.vp-now'), nowD = page.querySelector('.vp-now-d');
  var items = [].slice.call(page.querySelectorAll('.vp-item'));
  var list = page.querySelector('.vp-list');
  var prev = page.querySelector('.vp-prev'), next = page.querySelector('.vp-next');
  var hero = page.querySelector('.vp-hero-bg');
  var current = items[0];

  function stop() {
    var old = stage.querySelector('iframe, video');
    if (old) { if (old.pause) old.pause(); old.remove(); }
    stage.classList.remove('is-playing');
  }
  function start(item) {
    stop();
    var src = item.dataset.src, el;
    if (src.indexOf('yt:') === 0) {
      el = document.createElement('iframe');
      el.src = 'https://www.youtube-nocookie.com/embed/' + src.slice(3) + '?autoplay=1&rel=0&playsinline=1';
      el.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      el.allowFullscreen = true;
    } else {
      el = document.createElement('video');
      el.src = src; el.controls = true; el.playsInline = true; el.poster = item.dataset.poster;
    }
    el.title = item.dataset.title;
    stage.appendChild(el);
    stage.classList.add('is-playing');
    if (el.play) { var p = el.play(); if (p && p.catch) p.catch(function () {}); }
    if (hero) hero.pause();  // one thing moving at a time
  }
  function pick(item, andPlay) {
    if (current) current.removeAttribute('aria-current');
    current = item;
    item.setAttribute('aria-current', 'true');
    stop();
    poster.src = item.dataset.poster;
    if (now) now.textContent = item.dataset.title;
    if (nowD) nowD.textContent = item.dataset.d;
    play.setAttribute('aria-label', 'Play ' + item.dataset.title);
    if (andPlay) start(item);
  }
  play.addEventListener('click', function () { start(current); });
  items.forEach(function (item) {
    item.addEventListener('click', function () {
      pick(item, true);
      var r = stage.getBoundingClientRect();
      if (r.top < 70 || r.bottom > window.innerHeight) {
        window.scrollTo({ top: window.pageYOffset + r.top - Math.max(80, (window.innerHeight - r.height) / 2), behavior: 'smooth' });
      }
    });
  });

  if (prev && next) {
    var arrows = function () {
      prev.disabled = list.scrollLeft < 8;
      next.disabled = list.scrollLeft + list.clientWidth > list.scrollWidth - 8;
    };
    var scrollRow = function (dir) { list.scrollBy({ left: dir * list.clientWidth, behavior: 'smooth' }); };
    prev.addEventListener('click', function () { scrollRow(-1); });
    next.addEventListener('click', function () { scrollRow(1); });
    list.addEventListener('scroll', arrows, { passive: true });
    window.addEventListener('resize', arrows);
    arrows();
  }

  // the hero loop: still for visitors who prefer less motion, and paused while scrolled away
  if (hero) {
    if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { hero.removeAttribute('autoplay'); hero.pause(); }
    else if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          if (e.isIntersecting && !stage.classList.contains('is-playing')) { var p = hero.play(); if (p && p.catch) p.catch(function () {}); }
          else if (!e.isIntersecting) hero.pause();
        });
      }).observe(hero);
    }
  }
});

/* Art page, Virtual Showroom: a project cover opens its gallery under the covers (one at a time; again closes it), and
 * a photo there opens full size: arrows or the keyboard step through that gallery, Esc / the close button / a click
 * on the backdrop close it, and a swipe steps on phones. */
[].forEach.call(document.querySelectorAll('[data-showroom]'), function (sec) {
  var covers = [].slice.call(sec.querySelectorAll('.sr-cover'));
  var lb = sec.querySelector('.sr-lb'), lbImg = lb.querySelector('img'), lbCap = lb.querySelector('figcaption');
  var list = [], at = 0, back = null;
  covers.forEach(function (c) {
    c.addEventListener('click', function () {
      var open = c.getAttribute('aria-expanded') !== 'true';
      covers.forEach(function (o) {
        o.setAttribute('aria-expanded', 'false');
        document.getElementById(o.getAttribute('aria-controls')).hidden = true;
      });
      if (!open) return;
      var panel = document.getElementById(c.getAttribute('aria-controls'));
      c.setAttribute('aria-expanded', 'true');
      panel.hidden = false;
      [].forEach.call(panel.querySelectorAll('.culcha-uline'), function (u) { u.classList.add('cd-on'); });
      var top = panel.getBoundingClientRect().top;
      if (top > innerHeight * .8) panel.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    });
  });
  function show(i) {
    at = (i + list.length) % list.length;
    var a = list[at], img = a.querySelector('img'), cap = a.parentNode.querySelector('figcaption');
    lbImg.src = a.getAttribute('href');
    lbImg.alt = img.alt;
    lbCap.textContent = cap ? cap.textContent : '';
    lbCap.hidden = !cap;
  }
  function close() {
    lb.hidden = true;
    document.documentElement.style.overflow = '';
    if (back) back.focus();
  }
  sec.addEventListener('click', function (ev) {
    var a = ev.target.closest('[data-sr-full]');
    if (!a) return;
    ev.preventDefault();
    list = [].slice.call(a.closest('.sr-panel').querySelectorAll('[data-sr-full]'));
    back = a;
    show(list.indexOf(a));
    lb.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    lb.querySelector('.sr-lb-x').focus();
  });
  lb.querySelector('.sr-lb-x').addEventListener('click', close);
  lb.querySelector('.sr-lb-prev').addEventListener('click', function () { show(at - 1); });
  lb.querySelector('.sr-lb-next').addEventListener('click', function () { show(at + 1); });
  lb.addEventListener('click', function (ev) { if (ev.target === lb || ev.target.tagName === 'FIGURE') close(); });
  document.addEventListener('keydown', function (ev) {
    if (lb.hidden) return;
    if (ev.key === 'Escape') close();
    else if (ev.key === 'ArrowLeft') show(at - 1);
    else if (ev.key === 'ArrowRight') show(at + 1);
    else if (ev.key === 'Tab') {   // keep focus inside the view
      var b = [].slice.call(lb.querySelectorAll('button')), k = b.indexOf(document.activeElement);
      ev.preventDefault();
      b[(k + (ev.shiftKey ? b.length - 1 : 1)) % b.length].focus();
    }
  });
  var x0 = null;
  lb.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; }, { passive: true });
  lb.addEventListener('touchend', function (ev) {
    if (x0 === null) return;
    var dx = ev.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 40) show(at + (dx < 0 ? 1 : -1));
    x0 = null;
  });
});

/* Podcast page: the ORIJIN episodes. Clicking a cover plays that episode (streamed from SoundCloud) in one shared
 * <audio>, or pauses it; the playing row shows a seek bar with the time. */
[].forEach.call(document.querySelectorAll('[data-episodes]'), function (sec) {
  var audio = sec.querySelector('.pe-audio'), cur = null;
  function fmt(t) {
    t = Math.max(0, Math.floor(t || 0));
    var h = Math.floor(t / 3600), m = Math.floor(t / 60) % 60, s = t % 60;
    return (h ? h + ':' + (m < 10 ? '0' : '') : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }
  function label(ep, playing) {
    var b = ep.querySelector('.pe-play');
    b.setAttribute('aria-label', b.getAttribute('aria-label').replace(/^(Play|Pause) /, playing ? 'Pause ' : 'Play '));
  }
  function paint() {
    if (!cur) return;
    var seek = cur.querySelector('.pe-seek'), d = audio.duration || +cur.dataset.dur;
    if (!seek.matches(':active')) seek.value = audio.currentTime;
    seek.max = Math.floor(d);
    seek.style.setProperty('--p', (d ? audio.currentTime / d * 100 : 0) + '%');
    cur.querySelector('.pe-cur').textContent = fmt(audio.currentTime);
    cur.querySelector('.pe-tot').textContent = fmt(d);
  }
  [].forEach.call(sec.querySelectorAll('.pe-ep'), function (ep) {
    ep.querySelector('.pe-play').addEventListener('click', function () {
      if (cur === ep) { if (audio.paused) audio.play(); else audio.pause(); return; }
      if (cur) { cur.classList.remove('is-current', 'is-playing', 'is-loading'); cur.querySelector('.pe-bar').hidden = true; label(cur, false); }
      cur = ep;
      ep.classList.add('is-current', 'is-loading');
      ep.querySelector('.pe-bar').hidden = false;
      audio.src = ep.dataset.src;
      audio.play().catch(function () { ep.classList.remove('is-loading'); });
      paint();
    });
    ep.querySelector('.pe-seek').addEventListener('input', function () {
      if (cur === ep) { audio.currentTime = +this.value; paint(); }
    });
  });
  audio.addEventListener('playing', function () { if (cur) { cur.classList.remove('is-loading'); cur.classList.add('is-playing'); label(cur, true); } });
  audio.addEventListener('pause', function () { if (cur) { cur.classList.remove('is-playing'); label(cur, false); } });
  audio.addEventListener('waiting', function () { if (cur) cur.classList.add('is-loading'); });
  audio.addEventListener('timeupdate', paint);
  audio.addEventListener('loadedmetadata', paint);
  audio.addEventListener('ended', function () {
    var next = cur && cur.nextElementSibling;
    if (next) next.querySelector('.pe-play').click();
  });
});

/* Who We Are page: the hero's silent film loop stays still for visitors who prefer less motion, and pauses while scrolled away. */
(function () {
  var v = document.querySelector('video.ab-hero-bg');
  if (!v) return;  // Contribute's hero is a photo
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { v.removeAttribute('autoplay'); v.pause(); return; }
  if (!('IntersectionObserver' in window)) return;
  new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); } else v.pause();
    });
  }).observe(v);
})();

/* Words, paragraphs and headlines fade in as they come into view (the look is in culcha-header.css). Blocks that come
 * into view together fade in one after another, top to bottom. */
(function () {
  window.culchaFade = true;
  var root = document.documentElement;
  if (!root.classList.contains('cf-js')) return;
  if (!('IntersectionObserver' in window)) { root.classList.remove('cf-js'); return; }
  var sel = 'main h1, main h2, main h3, main h4, main h5, main h6, main p, main li, main blockquote, main figcaption,' +
            'footer h1, footer h2, footer h3, footer h4, footer h5, footer h6, footer p, footer li, footer blockquote,' +
            'main .ab-btn, main [class*="StylableButton"][class*="__label"]';
  var io = new IntersectionObserver(function (entries) {
    var shown = entries.filter(function (e) { return e.isIntersecting; })
      .sort(function (a, b) { return a.boundingClientRect.top - b.boundingClientRect.top; });
    shown.forEach(function (e, i) {
      // one after another, top to bottom; running text a beat after the heading above it
      var text = /^(P|LI|BLOCKQUOTE|FIGCAPTION)$/.test(e.target.tagName);
      e.target.style.setProperty('--cf-d', (Math.min(i, 8) * 0.12 + (text ? 0.15 : 0)).toFixed(2) + 's');
      e.target.classList.add('cf-in');
      io.unobserve(e.target);
    });
  }, { threshold: 0.1 });
  [].forEach.call(document.querySelectorAll(sel), function (el) {
    if (el.closest('nav, dialog, .culcha-timeline')) return;
    io.observe(el);
  });
})();
