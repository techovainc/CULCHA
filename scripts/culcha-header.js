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
 * skips and seeks; the cover shows the playing track's art, the words being sung scroll under it in time with the song
 * (synced lyrics), and its full lyrics open under the list. */
(function () {
  [].forEach.call(document.querySelectorAll('[data-culcha-player]'), function (pl) {
    var audio = pl.querySelector('audio'), tracks = [].slice.call(pl.querySelectorAll('.cp-track'));
    var lyr = [].slice.call(pl.querySelectorAll('.cp-lyr')), lyrBox = pl.querySelector('.cp-lyrics');
    var play = pl.querySelector('.cp-play'), seek = pl.querySelector('.cp-seek'), cover = pl.querySelector('.cp-cover');
    var cur = pl.querySelector('.cp-cur'), dur = pl.querySelector('.cp-dur'), title = pl.querySelector('.cp-now-title');
    var i = 0, dragging = false;
    // synced lyrics under the cover: the line being sung in the middle, the one before and after it faint
    var sync = pl.querySelector('.cp-sync'), syncIn = sync.querySelector('.cp-sync-in'), lines = [], times = [], on = -1;
    function setSync(n) {
      var data = [];
      try { data = JSON.parse(lyr[n] && lyr[n].getAttribute('data-sync') || '[]'); } catch (err) {}
      times = data.map(function (l) { return l[0]; });
      syncIn.innerHTML = '';
      lines = data.map(function (l) { var p = document.createElement('cp-l'); p.textContent = l[1]; syncIn.appendChild(p); return p; });
      on = -1; sync.hidden = !lines.length; syncIn.style.transform = '';
    }
    function showLine() {
      if (!lines.length) return;
      var t = audio.currentTime + 0.12, k = -1;
      while (k + 1 < times.length && times[k + 1] <= t) k++;
      if (k === on) return;
      if (on >= 0 && lines[on]) lines[on].classList.remove('is-on');
      on = k;
      var ref = lines[Math.max(k, 0)];
      if (k >= 0) ref.classList.add('is-on');
      syncIn.style.transform = 'translateY(' + (sync.clientHeight / 2 - ref.offsetTop - ref.offsetHeight / 2) + 'px)';
    }
    var raf = 0;
    function tick() { showLine(); raf = audio.paused ? 0 : requestAnimationFrame(tick); }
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
      setSync(i); showLine();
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
      if (!raf) raf = requestAnimationFrame(tick);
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
      audio.addEventListener('seeked', showLine, { once: true });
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
      el.setAttribute('controlsList', 'nodownload');   // no download button (see the guard at the end)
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

/* Art page, Virtual Showroom: a project cover opens its gallery portal, a full-screen slideshow over the project's
 * backdrop. The arrows, the arrow keys, a swipe or a thumbnail change the photo; it moves on by itself every 5 s
 * (not with reduced motion) until paused. Esc, the close button or the browser's Back closes it. Photos load as they
 * come up. */
[].forEach.call(document.querySelectorAll('[data-showroom]'), function (sec) {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var open = null, at = 0, timer = null, back = null;
  function parts(pt) {
    return { slides: [].slice.call(pt.querySelectorAll('.sr-slide')), thumbs: [].slice.call(pt.querySelectorAll('.sr-thumb')),
             count: pt.querySelector('.sr-count'), auto: pt.querySelector('.sr-auto') };
  }
  function load(slide) {
    var img = slide && slide.querySelector('img[data-src]');
    if (img) { img.src = img.getAttribute('data-src'); img.removeAttribute('data-src'); }
  }
  function show(i) {
    var q = parts(open), n = q.slides.length;
    at = (i + n) % n;
    q.slides.forEach(function (s, k) { if (k === at) s.setAttribute('aria-current', 'true'); else s.removeAttribute('aria-current'); });
    q.thumbs.forEach(function (t, k) { if (k === at) t.setAttribute('aria-current', 'true'); else t.removeAttribute('aria-current'); });
    load(q.slides[at]); load(q.slides[(at + 1) % n]); load(q.slides[(at - 1 + n) % n]);
    q.count.textContent = (at + 1) + ' / ' + n;
    var th = q.thumbs[at], bar = th.parentNode;
    bar.scrollTo({ left: th.offsetLeft - bar.clientWidth / 2 + th.offsetWidth / 2, behavior: reduce ? 'auto' : 'smooth' });
  }
  function play(on) {
    var a = open && parts(open).auto;
    clearInterval(timer); timer = null;
    if (!a) return;
    a.setAttribute('aria-pressed', on ? 'true' : 'false');
    a.setAttribute('aria-label', on ? 'Pause slideshow' : 'Play slideshow');
    if (on) timer = setInterval(function () { show(at + 1); }, 5000);
  }
  function step(d) { show(at + d); if (timer) play(true); }   // a manual step restarts the 5 s
  function close(fromHistory) {
    if (!open) return;
    play(false);
    [].forEach.call(open.querySelectorAll('video'), function (v) { v.pause(); });   // the S.E.X video
    open.hidden = true; open = null;
    document.documentElement.style.overflow = '';
    if (back) back.focus();
    if (!fromHistory && history.state && history.state.srPortal) history.back();
  }
  [].forEach.call(sec.querySelectorAll('.sr-cover'), function (c) {
    c.addEventListener('click', function () {
      open = document.getElementById(c.getAttribute('aria-controls'));
      back = c;
      open.hidden = false;
      open.scrollTop = 0;
      document.documentElement.style.overflow = 'hidden';
      [].forEach.call(open.querySelectorAll('.sr-bg[loading]'), function (b) { b.removeAttribute('loading'); });
      show(0);
      play(!reduce);
      open.querySelector('.sr-x').focus();
      history.pushState({ srPortal: true }, '');
    });
  });
  [].forEach.call(sec.querySelectorAll('.sr-portal'), function (pt) {
    pt.querySelector('.sr-x').addEventListener('click', function () { close(false); });
    pt.querySelector('.sr-prev').addEventListener('click', function () { step(-1); });
    pt.querySelector('.sr-next').addEventListener('click', function () { step(1); });
    pt.querySelector('.sr-auto').addEventListener('click', function () { play(this.getAttribute('aria-pressed') !== 'true'); });
    parts(pt).thumbs.forEach(function (t, k) { t.addEventListener('click', function () { show(k); if (timer) play(true); }); });
    var more = pt.querySelector('.sr-more');   // "Nadia Balogou ↓": scroll the portal down to her section
    if (more) more.addEventListener('click', function (ev) {
      ev.preventDefault();   // no #hash: it would count as a Back step and close the portal
      pt.querySelector(more.getAttribute('href')).scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
    var x0 = null, y0 = 0, stage = pt.querySelector('.sr-stage');   // swipe the slideshow, not the section below
    stage.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, { passive: true });
    stage.addEventListener('touchend', function (ev) {
      if (x0 === null) return;
      var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) step(dx < 0 ? 1 : -1);
      x0 = null;
    });
  });
  addEventListener('popstate', function () { close(true); });
  document.addEventListener('keydown', function (ev) {
    if (!open) return;
    if (ev.key !== 'Escape' && ev.key !== 'Tab' && ev.target.closest && ev.target.closest('.vp-stage')) return;   // the video's own keys
    if (ev.key === 'Escape') close(false);
    else if (ev.key === 'ArrowLeft') step(-1);
    else if (ev.key === 'ArrowRight') step(1);
    else if (ev.key === 'Tab') {   // keep focus inside the portal
      var b = [].slice.call(open.querySelectorAll('button, a[href], video')), k = b.indexOf(document.activeElement);
      ev.preventDefault();
      b[(k + (ev.shiftKey ? b.length - 1 : 1)) % b.length].focus();
    }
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

/* Photos and videos, on every page: no right-click "Save image / video", no dragging them out of the page, no long-press
 * save on phones (culcha-header.css) and no download button on video players. A deterrent only: anything shown in a
 * browser can still be captured. */
(function () {
  function guard(v) { v.setAttribute('controlsList', 'nodownload'); }
  [].forEach.call(document.querySelectorAll('video'), guard);
  document.addEventListener('play', function (ev) { if (ev.target.tagName === 'VIDEO') guard(ev.target); }, true);
  document.addEventListener('contextmenu', function (ev) {
    if (ev.target.closest && ev.target.closest('img, video, picture, canvas, svg image')) ev.preventDefault();
  });
  document.addEventListener('dragstart', function (ev) {
    if (ev.target.closest && ev.target.closest('img, video, picture')) ev.preventDefault();
  });
})();

/* Pages marked data-letter-fade (LETTER_FADE_PAGES in customize.py: the Art page with its project portals, Music, Video, Podcast, About and Festival; the Festival timeline's events fade in
 * as each one wipes in):
 * every title comes in letter by letter, and longer text word by word, as it comes into view (the look is in
 * culcha-header.css; off with reduced motion, as .cf-js is). Inside a portal it plays again each time the portal opens,
 * along with the brush strokes under its titles. */
(function () {
  var root = document.documentElement;
  if (!root.classList.contains('cf-js') || !root.hasAttribute('data-letter-fade') || !('IntersectionObserver' in window)) return;
  var sel = 'main h1, main h2, main h3, main h4, main h5, main h6, main p, .sr-cover .sr-num, .sr-cover .sr-name, .sr-open,' +
            '.sr-nd-card figcaption, .sr-more, .vinyl-name, .vinyl-from, .vp-kicker, .vp-t, .ab-btn, .culcha-timeline time,' +
            '.tl-place > span, main [class*="StylableButton"][class*="__label"]';
  // the pieces are their own elements (cs-c, cs-w, cs-i), not <span>s, so the pages' "… span" styles never reach them
  function span(cls, text, i) {
    var s = document.createElement(cls);
    s.className = cls; s.textContent = text; s.style.setProperty('--i', i);
    return s;
  }
  function words(el) {   // the text of el that screen readers get, with a space between its separate pieces
    var out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    while (walk.nextNode()) if (!walk.currentNode.parentNode.closest('[aria-hidden="true"]')) out.push(walk.currentNode.textContent);
    return out.join(' ').replace(/\s+/g, ' ').trim();
  }
  function split(el) {
    var text = el.textContent.replace(/\s+/g, ' ').trim(), n = 0, nodes = [];
    // titles letter by letter, everything else word by word
    var letters = el.matches('h1, h2, h3, h4, h5, h6, .sr-num, .sr-name, .vinyl-name') && text.length <= 50;
    if (letters) {   // the letters are hidden from screen readers: the title (or its button) carries the words
      var ctl = el.closest('button, a');
      if (ctl) { if (!ctl.hasAttribute('aria-label')) ctl.setAttribute('aria-label', words(ctl)); }
      else if (!el.hasAttribute('aria-label')) el.setAttribute('aria-label', text);
    }
    var box = getComputedStyle(el).display;
    if (!letters && /flex|grid/.test(box)) return false;   // a row of separate pieces (as a podcast's minutes and badge): keeps the plain fade
    if (/table|flex|grid/.test(box)) {   // keep a title's spaces: such boxes drop them between words
      var inner = document.createElement('cs-i');
      while (el.firstChild) inner.appendChild(el.firstChild);
      el.appendChild(inner);
    }
    var walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    while (walk.nextNode()) if (walk.currentNode.textContent.trim()) nodes.push(walk.currentNode);
    nodes.forEach(function (t) {
      var frag = document.createDocumentFragment();
      t.textContent.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        if (!letters) { frag.appendChild(span('cs-c', part, n++)); return; }
        var w = document.createElement('cs-w');   // a word's letters stay together on one line
        w.className = 'cs-w'; w.setAttribute('aria-hidden', 'true');
        Array.from(part).forEach(function (ch) { w.appendChild(span('cs-c', ch, n++)); });
        frag.appendChild(w);
      });
      t.parentNode.replaceChild(frag, t);
    });
    // the whole line takes at most ~1.1 s (letters) or ~1.8 s (words)
    el.style.setProperty('--cs-s', Math.min(letters ? 0.045 : 0.07, (letters ? 1.1 : 1.8) / Math.max(n, 1)).toFixed(3) + 's');
    el.classList.add('cs', letters ? 'cs-l' : 'cs-ww', 'cf-in');   // .cf-in: the block itself shows; its letters fade
    return true;
  }
  var strokes = function (el) {   // the brush strokes that belong with a portal title
    var list = el.matches('.culcha-uline, .vp-list-title') ? [el] : [];
    var sec = el.matches('.vp-list-title') && el.closest('.culcha-avids');
    if (sec) list = list.concat([].slice.call(sec.querySelectorAll('.culcha-paint i')));
    return list;
  };
  var io = new IntersectionObserver(function (entries) {
    var shown = entries.filter(function (e) { return e.isIntersecting; })
      .sort(function (a, b) { return a.boundingClientRect.top - b.boundingClientRect.top; });
    shown.forEach(function (e, i) {
      e.target.style.setProperty('--cs-b', (Math.min(i, 6) * 0.18).toFixed(2) + 's');   // one line after another
      e.target.classList.add('cs-in');
      if (!e.target.closest('.sr-portal')) io.unobserve(e.target);
      else strokes(e.target).forEach(function (s) { s.classList.add('cd-on'); });
    });
    entries.forEach(function (e) {   // a portal that closes (or a title scrolled away in it) plays again next time
      if (e.isIntersecting || !e.target.closest('.sr-portal')) return;
      e.target.classList.remove('cs-in');
      strokes(e.target).forEach(function (s) { s.classList.remove('cd-on'); });
    });
  }, { threshold: 0.2 });
  var timeline = [];   // the Festival timeline's events: their words wait for the event's own wipe (culcha-art.js)
  [].forEach.call(document.querySelectorAll(sel), function (el) {
    if (el.closest('nav, dialog, header, footer, .vp-stage') || el.querySelector('.cs') || el.closest('.cs')) return;
    if (!el.textContent.trim()) return;
    if (!split(el)) return;
    if (el.closest('.culcha-timeline.tl-js .tl > li')) timeline.push(el); else io.observe(el);
  });
  if (timeline.length) {
    var reveal = function () {
      timeline = timeline.filter(function (el) {
        var li = el.closest('.tl > li');
        if (!li.classList.contains('tl-in')) return true;
        var mine = [].slice.call(li.querySelectorAll('.cs'));   // date, title, then the line under it
        el.style.setProperty('--cs-b', (0.15 + mine.indexOf(el) * 0.15).toFixed(2) + 's');
        el.classList.add('cs-in');
        return false;
      });
      if (!timeline.length) mo.disconnect();
    };
    var mo = new MutationObserver(reveal);
    mo.observe(document.querySelector('.culcha-timeline'), { subtree: true, attributes: true, attributeFilter: ['class'] });
    reveal();
  }
})();

/* Events page, Our Journey: a slideshow of the past events (arrows, the date buttons, swipe, arrow keys). The viewport
 * takes the height of the slide on show; the others are inert, and a video pauses when its slide goes. */
(function () {
  [].forEach.call(document.querySelectorAll('[data-ev-show]'), function (show) {
    var view = show.querySelector('.ev-viewport'), track = show.querySelector('.ev-track');
    var slides = [].slice.call(show.querySelectorAll('.ev-slide')), n = slides.length;
    if (n < 2) return;
    var nav = show.querySelector('.ev-nav'), count = show.querySelector('.ev-count');
    var dots = [].slice.call(show.querySelectorAll('.ev-dot')), cur = 0;
    var fit = function () { view.style.height = slides[cur].offsetHeight + 'px'; };
    var go = function (i) {
      cur = (i + n) % n;
      track.style.transform = 'translateX(' + (-100 * cur) + '%)';
      slides.forEach(function (s, k) {
        var on = k === cur;
        s.inert = !on;
        if (on) s.removeAttribute('aria-hidden'); else s.setAttribute('aria-hidden', 'true');
        if (!on) [].forEach.call(s.querySelectorAll('video'), function (v) { v.pause(); });
      });
      dots.forEach(function (d, k) { if (k === cur) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
      count.textContent = (cur + 1) + ' / ' + n;
      fit();
    };
    show.classList.add('is-ready');
    nav.hidden = false; count.hidden = false;
    show.querySelector('.ev-prev').addEventListener('click', function () { go(cur - 1); });
    show.querySelector('.ev-next').addEventListener('click', function () { go(cur + 1); });
    dots.forEach(function (d, k) { d.addEventListener('click', function () { go(k); }); });
    show.addEventListener('keydown', function (e) {
      if (e.target.closest('video')) return;
      if (e.key === 'ArrowLeft') { go(cur - 1); e.preventDefault(); }
      if (e.key === 'ArrowRight') { go(cur + 1); e.preventDefault(); }
    });
    var x0 = null, y0 = 0;
    view.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    view.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      x0 = null;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) go(cur + (dx < 0 ? 1 : -1));
    }, { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(fit).observe(track); else addEventListener('resize', fit);
    go(0);
  });
})();
