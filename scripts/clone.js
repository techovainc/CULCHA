#!/usr/bin/env node
// Clone a Wix site into static HTML using Puppeteer.
// Usage: node scripts/clone.js [startUrl] [outDir]
const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const START = process.argv[2] || 'https://culchasociety.wixstudio.com/culcha2';
const OUT = path.resolve(process.argv[3] || path.join(__dirname, '..', 'site'));
const CHROME = process.env.CHROME_PATH || '/opt/pw-browsers/chromium';
const origin = new URL(START).origin;
const basePath = new URL(START).pathname.replace(/\/$/, ''); // e.g. /culcha2

// ONLY=asetan,space: clone just these pages (page slugs) into the existing site, following no links.
const ONLY = (process.env.ONLY || '').split(',').map((x) => x.trim().replace(/^\/|\/$/g, '')).filter(Boolean);
const MAX_ASSET_BYTES = Number(process.env.MAX_ASSET_MB || 25) * 1024 * 1024;
const ASSET_TYPES = new Set(['image', 'stylesheet', 'font', 'media']);
const assets = new Map(); // absolute url -> local path relative to OUT

function assetPath(url, contentType) {
  const u = new URL(url);
  let ext = path.extname(u.pathname.split('/').pop() || '').toLowerCase();
  if (!ext || ext.length > 6) {
    const map = { 'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/avif': '.avif',
      'image/svg+xml': '.svg', 'image/gif': '.gif', 'text/css': '.css', 'font/woff2': '.woff2',
      'font/woff': '.woff', 'video/mp4': '.mp4' };
    ext = map[(contentType || '').split(';')[0]] || '';
  }
  // Wix image urls encode transforms in the path (…/v1/fill/w_100,h_100/name.webp), so hash the full url.
  const hash = crypto.createHash('sha1').update(url).digest('hex').slice(0, 12);
  const name = (u.pathname.split('/').pop() || 'file').replace(/\.[^.]*$/, '').replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 40);
  return `assets/${u.hostname.replace(/[^a-z0-9.-]/gi, '_')}/${name}-${hash}${ext}`;
}

function pageFile(url) {
  const u = new URL(url);
  let p = u.pathname.replace(/\/$/, '');
  if (p.startsWith(basePath)) p = p.slice(basePath.length);
  p = p.replace(/^\//, '');
  return p ? `${p}/index.html` : 'index.html';
}

function isInternalPage(href) {
  try {
    const u = new URL(href);
    return u.origin === origin && (u.pathname === basePath || u.pathname.startsWith(basePath + '/'))
      && !/\.(png|jpe?g|gif|pdf|svg|webp|mp4|zip)$/i.test(u.pathname);
  } catch { return false; }
}

const normalize = (href) => { const u = new URL(href); u.hash = ''; u.search = ''; return u.href.replace(/\/$/, ''); };

async function autoScroll(page) {
  await page.evaluate(async () => {
    await new Promise((resolve) => {
      let y = 0;
      const step = () => {
        window.scrollBy(0, 400); y += 400;
        if (y < document.body.scrollHeight + 800) setTimeout(step, 150);
        else { window.scrollTo(0, 0); setTimeout(resolve, 500); }
      };
      step();
    });
  });
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const proxy = process.env.HTTPS_PROXY || process.env.https_proxy;
  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', ...(proxy ? [`--proxy-server=${proxy}`] : [])],
  });

  const queue = ONLY.length ? ONLY.map((slug) => normalize(`${origin}${basePath}/${slug}`)) : [normalize(START)];
  const seen = new Set(queue);
  const pages = [];

  while (queue.length) {
    const url = queue.shift();
    console.log('Page:', url);
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 900 });
    const pending = [];
    page.on('response', (res) => {
      const type = res.request().resourceType();
      const rurl = res.url();
      if (!ASSET_TYPES.has(type) || rurl.startsWith('data:') || assets.has(rurl) || res.status() !== 200) return; // 206 = partial video range
      if (Number(res.headers()['content-length'] || 0) > MAX_ASSET_BYTES) return;
      const local = assetPath(rurl, res.headers()['content-type']);
      assets.set(rurl, local);
      pending.push(res.buffer().then((buf) => {
        const file = path.join(OUT, local);
        fs.mkdirSync(path.dirname(file), { recursive: true });
        fs.writeFileSync(file, buf);
      }).catch(() => assets.delete(rurl)));
    });

    try {
      await page.goto(url, { waitUntil: 'networkidle2', timeout: 90000 });
    } catch (e) { console.warn('  goto warning:', e.message); }
    await autoScroll(page);
    await new Promise((r) => setTimeout(r, 2000));

    const { html, links, title } = await page.evaluate(() => {
      // Resolve lazy/responsive images to absolute urls so they can be rewritten.
      document.querySelectorAll('img').forEach((img) => {
        if (img.currentSrc && !img.currentSrc.startsWith('data:')) img.setAttribute('src', img.currentSrc);
        img.removeAttribute('loading');
      });
      const links = [...document.querySelectorAll('a[href]')].map((a) => a.href);
      // Wix-only chrome that does nothing without the Wix runtime: ad bar and cookie consent banner.
      document.querySelectorAll('#WIX_ADS, .consent-banner-root, #rcp-style').forEach((n) => n.remove());
      const fix = document.createElement('style');
      fix.textContent = ':root,body{--wix-ads-height:0px!important;--wix-ads-top-height:0px!important}';
      document.head.appendChild(fix);
      // Drop runtime scripts: the snapshot is the fully rendered DOM.
      document.querySelectorAll('script, link[rel=preload], link[rel=prefetch], link[rel=modulepreload], link[rel=preconnect], link[rel=dns-prefetch], iframe[src*="wix"]').forEach((n) => n.remove());
      return { html: '<!DOCTYPE html>\n' + document.documentElement.outerHTML, links, title: document.title };
    });
    await Promise.all(pending);
    await page.close();

    for (const l of links) {
      if (ONLY.length || !isInternalPage(l)) continue;
      const n = normalize(l);
      if (!seen.has(n)) { seen.add(n); queue.push(n); }
    }
    pages.push({ url, file: pageFile(url), html, title });
  }

  // Download CDN assets referenced in the HTML (e.g. @font-face for fonts not used on the first paint) but never requested.
  const cdnRe = /(?:https?:)?\/\/(?:static\.wixstatic\.com|static\.parastorage\.com|video\.wixstatic\.com)\/[^"'\s)<>\\]+/g;
  const extra = new Set();
  const addExtra = (u) => {
    u = u.replace(/&quot;.*$/, '').replace(/\*\/.*$/, '').replace(/&amp;/g, '&');
    if (u.startsWith('//')) u = 'https:' + u;
    if (/\.map$/.test(u) || assets.has(u)) return;
    extra.add(u);
  };
  for (const p of pages) for (const m of p.html.match(cdnRe) || []) addExtra(m);
  for (const [url, local] of [...assets]) {
    if (!local.endsWith('.css')) continue;
    const css = fs.readFileSync(path.join(OUT, local), 'utf8');
    for (const [, , ref] of css.matchAll(/url\((['"]?)([^'")]+)\1\)/g)) {
      if (ref.startsWith('data:') || ref.startsWith('#')) continue;
      try { const abs = new URL(ref, url.startsWith('//') ? 'https:' + url : url).href; if (/^https:/.test(abs)) addExtra(abs); } catch {}
    }
  }
  console.log(`Fetching ${extra.size} referenced-but-unloaded assets…`);
  const fetchPage = await browser.newPage();
  for (const url of extra) {
    try {
      const res = await fetchPage.evaluate(async (u, max) => {
        const r = await fetch(u).catch(() => null);
        if (!r || !r.ok) return null;
        if (Number(r.headers.get('content-length') || 0) > max) return { tooBig: true };
        const b = new Uint8Array(await r.arrayBuffer());
        let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000));
        return { ct: r.headers.get('content-type'), b64: btoa(s) };
      }, url, MAX_ASSET_BYTES);
      if (res && res.tooBig) { console.warn('  too large, left on CDN:', url.slice(0, 100)); continue; }
      let ct, buf;
      if (res) { ct = res.ct; buf = Buffer.from(res.b64, 'base64'); } else {
        const r = await fetchPage.goto(url, { timeout: 60000 }).catch(() => null);
        if (!r || !r.ok()) { console.warn('  missing', url.slice(0, 100)); continue; }
        ct = r.headers()['content-type']; buf = await r.buffer();
        await fetchPage.goto('about:blank');
      }
      const local = assetPath(url, ct);
      const file = path.join(OUT, local);
      fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, buf);
      assets.set(url, local);
    } catch (e) { console.warn('  skip', url.slice(0, 100), e.message); }
  }
  // Protocol-relative references map to the same files.
  for (const [url, local] of [...assets]) if (url.startsWith('https://')) assets.set(url.slice(6), local);

  // Rewrite urls in CSS files (fonts, background images).
  const absRe = /url\((['"]?)([^'")]+)\1\)/g;
  for (const [url, local] of [...assets]) {
    if (!local.endsWith('.css') || !/^https?:/.test(url)) continue;
    const file = path.join(OUT, local);
    let css = fs.readFileSync(file, 'utf8');
    css = css.replace(absRe, (m, q, ref) => {
      if (ref.startsWith('data:')) return m;
      let abs; try { abs = new URL(ref, url).href; } catch { return m; }
      const target = assets.get(abs);
      return target ? `url(${path.relative(path.dirname(local), target)})` : `url(${abs})`;
    });
    fs.writeFileSync(file, css);
  }

  // Rewrite pages: assets → local files, internal links → local pages.
  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const assetList = [...assets.entries()].sort((a, b) => b[0].length - a[0].length);
  const pageMap = new Map(pages.map((p) => [p.url, p.file]));
  for (const p of pages) {
    const dir = path.dirname(p.file);
    let html = p.html;
    for (const [url, local] of assetList) {
      const rel = path.relative(dir, local) || local;
      html = html.split(url).join(rel);
      const amp = url.replace(/&/g, '&amp;');
      if (amp !== url) html = html.split(amp).join(rel);
    }
    html = html.replace(/href="([^"]+)"/g, (m, href) => {
      const decoded = href.replace(/&amp;/g, '&');
      if (!isInternalPage(decoded)) return m;
      // with ONLY, links to pages not cloned this run still point at their local folder
      const target = pageMap.get(normalize(decoded)) || (ONLY.length ? pageFile(normalize(decoded)) : null);
      if (!target) return m;
      const hash = new URL(decoded).hash;
      return `href="${path.relative(dir, target) || 'index.html'}${hash}"`;
    });
    const file = path.join(OUT, p.file);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, html);
  }

  if (!ONLY.length) fs.writeFileSync(path.join(OUT, 'manifest.json'), JSON.stringify({
    source: START, clonedAt: new Date().toISOString(),
    pages: pages.map(({ url, file, title }) => ({ url, file, title })), assets: assets.size,
  }, null, 2));
  console.log(`Done: ${pages.length} pages, ${assets.size} assets → ${OUT}`);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
