# CULCHA: static website clone

A static copy of the CULCHA Foundation site
(<https://culchasociety.wixstudio.com/culcha2>), captured with Puppeteer.

## Layout

- `site/`: the cloned website. Open it with any static file host.
  - `site/index.html` is the home page; each other page is at `site/<slug>/index.html`.
  - Links between pages point at the page folder (`../music/`, `./`), never at `index.html`; `customize.py` rewrites them.
  - `site/assets/` holds the downloaded images, fonts, CSS and videos.
- `scripts/clone.js`: the Puppeteer crawler that builds `site/`.

## Preview locally

```bash
npm run serve        # then open http://localhost:8080
```

## Deploy with Docker / Coolify

The repo includes a `Dockerfile` that serves `site/` with nginx on port **80**.

```bash
docker build -t culcha-site .
docker run -p 8080:80 culcha-site      # then open http://localhost:8080
```

In **Coolify**:

1. Add a new resource and choose this GitHub repository and branch.
2. Set **Build Pack** to **Dockerfile** (Coolify picks up the `Dockerfile` in the repo root).
3. Set **Ports Exposes** to `80`.
4. Add your domain, for example `https://culcha.org`. Coolify's proxy handles HTTPS.
5. Deploy.

The container has a built-in health check at `/healthz`, which Coolify uses to mark the deployment healthy. Clean URLs such as `/donate` work, and assets in `/assets/` are cached for 30 days.

## Re-run the clone

```bash
npm install
npm run clone        # or: node scripts/clone.js <startUrl> <outDir>
npm run customize    # re-apply CULCHA's edits (see below)
```

To re-clone only some pages into the existing site (for example after publishing a page on Wix), name them:

```bash
ONLY=asetan node scripts/clone.js && npm run customize   # Wix's page slug; customize moves it to /art
```

### Site edits on top of the clone

`scripts/customize.py` applies our changes to the cloned pages. It is safe to run more than once:

- It sets the footer copyright year (`COPYRIGHT_YEAR`).
- It rebuilds the menu tray from the `MENU` list at the top of the script: Home, MUSIC (Podcast), ART (Vision), a **CULCHA** folder (Who We Are, CULCHA Space, Contribute, Volunteer, ACADEMY) and FESTIVAL last. The tray itself is restyled in `culcha-header.css` (every page): a white panel with soft red / purple and blue / purple paint strokes in place of Wix's paint photo, the logo above the links and the dot row under them, labels in the heading font, sub-items in italic Playfair, and the page you're on in gold with a brush underline. On phones only the top stroke shows, so no paint sits behind the links.
- On the design pages (homepage, CULCHA Space, Video, Festival) every brush stroke paints itself in, from the end where the brush lands to the frayed end, the first time it scrolls into view, so the ones on screen draw as the page loads (`culcha-art.css` / `culcha-art.js`, started by a small script in `<head>`; off for people who prefer reduced motion).
- On every page, all words and headlines (headings, paragraphs, list items and button labels, in the page and the footer) fade in the first time they scroll into view: headings rise in, and paragraphs fade up slowly out of a soft blur a beat after their heading; blocks that arrive together fade in one after another, top to bottom (`FADE_HEAD` in the script starts them hidden so nothing flashes; `culcha-header.css` / `.js` do the rest). The menu, the bio dialog and the Festival timeline (which has its own animation) are left alone, and visitors who prefer reduced motion see the text straight away.
- The multicoloured dot ornament appears once per page, site-wide: as a beaded divider on the top edge of the footer (`footer[id]::after` in `culcha-header.css`, so every page has it, with or without the design files). On the design pages the dots fall in as paint drops when the footer comes into view: they fade in as they fall, splat and settle, in a random order each time (a live copy of `dots.svg` built by `culcha-art.js`). The numbered dots on the Festival timeline fall in as each event wipes in: a short, gentle fall (behind the dots above it), a soft splat with a few faint droplets, a small settle into the round dot, and then its number fades in.
- The Music page carries the same design: a brush underline under ORIJIN (the Selector/DJ section and the PLAYLIST / PODCASTS / FESTIVAL tiles are removed with `PAGE_REMOVE`, so the page ends with the vinyl records); red, purple and blue paint behind the ORIJIN text (Wix's black wave divider at its foot removed); and the footer dot divider. The artist photo strip is replaced by **vinyl records** (`VINYLS` / `vinyls_html()` in the script): each artist's face is the sleeve (square crops of the original Wix photos in `scripts/assets/vinyl-*.jpg`), their name on a stroke of paint, and a record in their colours slides out of the sleeve when it comes into view and keeps spinning there, light streaks across the grooves showing it turn (further out on hover). Each links to the artist's page. The row is centred (one centred record per row on phones), with faint red / purple / blue paint drawing in behind the records.
- **Artist players** (`PLAYERS` / `player_html()` in the script, behaviour in `culcha-header.js`): the broken Wix music widgets on the EZNIRA and Chris Ove pages are replaced by our own player for *Son of the Soil*: tracks, audio, covers and lyrics come from `scripts/assets/audio/eznira.json` and the files beside it (copied to `site/assets/audio/`). Play/pause, previous/next (centred, with the playing track and seek bar under them), seek bar, track list with Bonus badges, lyrics, Spotify/TIDAL links; both player sections fit the card (no leftover Wix widget height); on both, red and blue paint peeking out behind opposite corners; the cover shows at 500×500 on desktop, centred with the player column, the record always shows beside the cover and turns only while music plays, stopping where it is on pause (faint light streaks across the grooves make the spin visible; a little further out while playing) and it moves on to the next track automatically. Chris Ove's page gets the same player for his *OVEMIX* playlist (`ove.json`, 8 tracks), without the card: it sits straight on his black section with its text in gold (#c99813); there each track carries its own streaming links (Spotify, Apple Music, SoundCloud, TIDAL, YouTube Music, Amazon Music), which swap in as the track changes. `PLAYER_SOON` can still put a "coming soon" card on a page whose album isn't in yet.
- **ASHA page** (`make_asha()`): the original Wix site had no ASHA page, so `site/asha/` is generated on every run from the finished Chris Ove page: ASHA's name in the hero over her portrait (`scripts/assets/asha-hero.jpg`, the Music page photo with the teal widened), no social links yet, the Bio button and the player card both saying "Stay Tuned.." (`bios.json`, `PLAYER_SOON`), and the same dots and corner paint. Give her real bio text, links or an album the same way as the other two.
- **Artist bios** (`ARTIST_BIOS` / `bio_html()`, text in `scripts/assets/bios.json` from the original Wix pop-ups): the Wix "Bio" button at the bottom of the EZNIRA and Chris Ove pages (it opened a Wix pop-up the static site doesn't have) is replaced by a gold-ringed Bio button under the hero's social icons, opening the bio in a dialog (close button, Esc or a click outside closes it).
- The Podcast page opens with the podcast photo (the man at the studio microphone, `scripts/assets/podcast-radio.jpg`) beside CULCHA / PODCASTS on a brush underline, the line "Music streaming, recordings, podcast episodes, radio" and a gold "STAY Tuned..." message (`podcast_html()` in the script, styles in `culcha-art.css`); Wix's neon slideshow and the empty embed below it are removed. On phones the photo sits on top.
- The Festival page has brush underlines under M.A.C FEST, "Significance of M.A.C Fest" and PRESS, a dry-brush swash behind the promo video, and the footer dot divider; all of it paints in like the rest of the site.
- It rebuilds the footer on every page from `FOOTER`: the logo, then STAY CONNECTED (social icons), CONTACT, DONATE, HEADQUARTERS and PRESS (links to the Press section on the Festival page) side by side, stacked on phones, then the copyright. Styles are in `culcha-header.css`.
- It adds `scripts/culcha-menu.js`, which opens and closes the tray and expands the dropdown. The Wix JavaScript that used to do this is removed by the clone.

- It sets section background photos (`HEROES`, one entry per page section; image files in `scripts/assets/`). The homepage MUSIC section uses the singer silhouette from the photo pair that was above it (that pair, with the sound bowl photo, is removed). The homepage hero uses the guitar photo from the CULCHA Space page, and CULCHA Space uses the dancer photo (the homepage's former ART tile) behind the section after its hero, and the storefront photo that was the homepage's CULCHA tile, dimmed (`shade`) so the white page title stays readable. The Volunteer page hero is the photo of volunteers hanging a painting on a wooden frame, dimmed the same way under the logo and "Reach 1 Teach 1 Each 1". The Volunteer page also loads the design elements (`ART_PAGES`): the torn-paper paint edge under its hero, and the section under it rebuilt in the Who We Are style (`VOLUNTEER` / `volunteer_section()` in the script): "Volunteer" on soft paint with a brush underline, then Skill-based Volunteers as a photo + text row (a volunteer with her arms spread wide on a lawn, on a purple stroke) with the Register button to the Google form. The Eco-Volunteers card is gone from this page (its photo and words are on Who We Are). Each photo fills its section on every screen size and stays centered on its focal point (`focus`), so phones show the same subject as desktop.
- It adds `?v=<content hash>` to the site's own files (the `culcha-*` CSS/JS, the art SVGs, the hero photos). nginx lets browsers cache `/assets/` for 30 days, so without the stamp a returning visitor would keep an old copy after an edit.
- It adds the homepage design elements: `scripts/culcha-art.css` plus hand-painted SVG shapes in `scripts/art/`. Regenerate the shapes with `python3 scripts/art/generate.py`. They use the logo palette:
  - a torn-paper edge with a paint streak under the hero
  - red, purple and blue brush strokes behind "Shaping CULCHA", the first section after the hero. Its CULCHA wordmark is a clean crop of the original logo file (`scripts/assets/culcha-wordmark.png`, Wix's copy cut the letters off). The Music/ART/CULCHA photo tiles that were there, and the sound bowl/singer photo pair above MUSIC, are removed (`PAGE_REMOVE`), and the section's dark photo background is replaced by the paint (`PAGE_LAYERS`). Each colour is a patch of overlapping strokes made of individual bristle marks that land on one side and fray into dry-brush trails on the other (`paint-stroke-*-mask.svg`), with light and dark bristle streaks on top (`bristle-texture.svg`). They run side by side on desktop and stack on phones, where the frayed ends run off-screen so the paragraph stays on solid paint.
  - the face-paint dot ornament on the footer
  - a brush swash behind each photo pair (red Music, purple Art, blue Culcha, gold Video). Like every big swash on the site (homepage, Art page, Festival video), it is one straight dry-brush stroke made long enough that both tapered ends lie off screen, so it crosses from edge to edge with no start or end in view (`swash-mask.svg`, and `swash-v-mask.svg`, steeper, for phones; `swash()` in `art/generate.py`).
  - brush underlines under the section titles
- CULCHA Space has its own design elements in the same file (`ART_PAGES` loads it there): a gradient brush underline under the "CULCHA SPACE" hero title (the subtitle is nudged down to make room), a swash behind the sanctuary section's photo collage (`swash-off-mask.svg` / `swash-v-off-mask.svg` on phones, from `art/generate.py` `swash_through`: it comes in from the left edge under the text, sweeps up behind the photos and runs off the right edge, so neither end is in view), the sanctuary paragraph written like the quote above it (upright Caslon, key phrases in italic Playfair, lower case), a brush underline under "Activities", the last section, whose spa video is replaced by a photo (`HEROES`, which drops a background video box's video) and whose Consult button is removed (the Creative Awakening and 1-on-1 Coaching sections are removed via `PAGE_REMOVE`), and the dot divider on the footer. On phones the dancer photo is dimmed so the text over it stays readable.
- CULCHA Space's third section (`SPACE_INTRO` / `space_intro()` in the script) shows the gathering photo (the group around the guitarist, `scripts/assets/space-gathering.jpg`) on the gold-red swash, the sound bowl as a round accent over its corner, beside the space's description without a heading: "Culcha Space is a sanctuary for artists and creatives to immerse themselves in a transformative experience, reconnecting with their artistic essence and exploring new dimensions of creativity."
- The Festival page opens with the M.A.C FEST hero (its photo shifted up a little so more of the waving hands show), followed by an artistic timeline ("Our Journey"), then "Significance of M.A.C Fest", the promo video and Press; the video's white section runs into the Press photo through white paint brush strokes (`brush-fade-mask.svg`) and then a smooth blend. When the timeline comes into view a raw, unfinished brush line paints down the centre (`timeline-line-mask.svg`), then the places and the 12 events wipe in left to right one after another, each event with its own colour and numbered paint dot; events further down wait until they scroll into view. The entries are the `TIMELINE` list in `scripts/customize.py` (inserted with `PAGE_INSERT`); the styles are in `culcha-art.css` and the animation in `culcha-art.js` (off for visitors who prefer reduced motion).
- Videos play without Wix: each Wix video player (Festival promo, Royally Speaking) is replaced by a plain `<video>` (its controls appear once it plays) with the same local video file, its preview image as the poster (converted to a real JPEG when the downloaded file is AVIF) and a large play button in a golden ring with a pulsing glow (`native_videos` in `scripts/customize.py`, styles in `culcha-header.css`).
- Homepage photos: the first photo under MUSIC is the DJ from the MUSIC page's "Selector/dj" section (cropped to the tile, `scripts/assets/music-dj-597.jpg`), the second is the singer from the Festival page's "Significance" row (`scripts/assets/music-performer-650.jpg`; the Festival page keeps it too), under CULCHA are the festival crowd from the MUSIC page's FESTIVAL section (`scripts/assets/culcha-fest-359.jpg`) and the calabash photo that was under ART. The strip under ART, on its blue-purple brush stroke, now holds the spray painter (formerly first under MUSIC) and the carved face vase. Photo swaps are set in `PAGE_IMAGES` in `scripts/customize.py`.
- The Vision page now lives at **/video** (the Wix page was /oju; the script renames the folder, points every link at the new address, and `nginx.conf` redirects /oju to /video/). Its SEO title is "Video | CULCHA Foundation" (Oju-iTan on Wix, `PAGE_TEXT`). Its two photos are gone; it is laid out like the Royally Speaking channel page with the page's own content (`VIDEOS` / `video_html()` in the script, styles in `culcha-art.css`, player in `culcha-header.js`): a full-width hero with a silent loop from WAX Makossa behind CULCHA / VIDEO and the "Celebrating Community & Prosperity through ART!" tagline, ending in the homepage's torn-paper paint edge; the channel name (FOR THE CULCHA, with its video count) beside the round logo in a gold ring; the featured player with About (now playing, the channel description, details) beside it; then the six channel videos in a row that scrolls sideways (gold-ringed arrows on desktop), with a brush underline and faint paint behind them. Picking a video plays it in the featured player: the three YouTube videos load YouTube's player (youtube-nocookie) only then, and the three Wix-hosted videos (WAX Makossa, OG Theory, FWBK, downloaded from Wix's player into `scripts/assets/video`) play in a plain `<video>`. The hero loop pauses while a video plays, while it is scrolled away and for visitors who prefer reduced motion.
- The Who We Are page lives at **/about** (the Wix page was /weare; `PAGE_MOVES` in the script renames page folders and rewrites links, and `nginx.conf` redirects the old addresses). It is rebuilt in the site's style from the page's own words and photos (`ABOUT_*` / `about_html()` in the script, styles in `culcha-art.css`): a silent loop of the Guyana market film behind "Where It All Started" with the torn-paper paint edge; the foundation's introduction as a large statement on soft red / purple / blue paint with the logo faint behind it; Founder (SA-RA in white on a sunlit road, the arch-framed photo that was on CULCHA Space, in a round frame with a gold ring: a square crop centred on him, with the whole figure inside the circle (the road on the left is extended by mirroring a strip of the original, as he stood left of centre), the ring pulsing with a soft gold glow (not with reduced motion); with a Read More button to SA-RA's page), Mission, Vision and Programs/Projects as numbered photo + text rows that alternate sides, each photo on a stroke of paint in its own colour (sharper copies of the Wix originals in `scripts/assets/about-*.jpg`); Programs/Projects shows three portrait photos fanned out like cards (`.ab-fan`: the hand on a guitar neck from the old homepage MUSIC photo pair, waist beads being tied, and the paint cans that were the Volunteer page photo), spreading a little wider on hover; then Eco-Volunteers over the full-width photo of volunteers cleaning up a lawn (photo and paragraph from the Volunteer page; `ABOUT_PROGRAMS`). The headings' brush underlines paint in as they scroll into view.
- The Contribute page (/donate) is rebuilt the same way (`GIVE_*` / `give_html()` in the script, `.gv-*` styles in `culcha-art.css`) from its own words (lightly copy-edited) and photos (sharper copies in `scripts/assets/give-*.jpg`): "CULCHA Compassion" over the photo of three girls carrying wood, with the torn-paper paint edge; the introduction on soft paint; Planned Gifts, Charitable Bequests, Life Insurance (tagged Top Choice), Retirement Plan, Donate Auto & Goods and Other Ways to Give as numbered photo + text rows on strokes of paint (View Donation List opens the donation list PDF); then the Give panel on paint: the Cash App code, For Our Community (address, 501(c)(3) details), a Contribute button that emails Support@Culcha.org, and Employer Matching Gift.
- It makes the header transparent on every page: it floats over the top of the page with a soft shade so the menu icon stays readable, stays pinned while scrolling, and fades to white with a gold menu icon once you scroll (`scripts/culcha-header.css` and `.js`). The logo is centred in the header on every screen size, at a fixed size. The menu button is hidden at the top of the page and fades in once you start scrolling (straight away on a page too short to scroll). No page scrolls sideways: elements that reach past the right edge are clipped at it (`#SITE_CONTAINER { overflow-x: clip }`), and the Festival promo video poster is fitted to its player on smaller screens.
- It replaces the members-only ACADEMY page (`/forum`), which was Wix's "403 Forbidden" page, with a CULCHA "coming soon" page. The message is set in `PLACEHOLDER_TEXT`. (ART, `/asetan`, has since been published on Wix and is cloned.)
- **Art page** (`/art`; Wix's `/asetan`, moved with `PAGE_MOVES`, and nginx redirects the old address): the intro, titled Art (E KAABO on Wix), reads `ASETAN_INTRO` (in `PAGE_TEXT`), which also sets its SEO title and description. Links to OnlyFans are taken off its photos (`UNLINK`, every page) and the "View More" label that only led there is removed. The lower title, above the gallery (Art on Wix), reads VIRTUAL SHOWROOM on two lines (`ELEMENT_TEXT` changes text inside one element only). It carries the site theme: brush underlines under E KAABO, FASHION, ART and Nadia Balogou, and a blue / purple paint swash behind the ART photos, all painting in as they scroll into view, plus the falling footer dots. These come from `PAGE_CLASSES` (`culcha-uline`, `culcha-uline-left`, `culcha-swash`, styled in `culcha-art.css` with each title's colours set by its id), which any page can use. FASHION and the Masterpiece line keep Wix's ASETAN pattern background, which stays put as you scroll past.
- It removes Wix from the site's code:
  - Wix meta tags, build comments and links.
  - Wix's favicon, replaced with one made from the CULCHA logo.
  - The logo: the gold medallion (`scripts/assets/culcha-medallion-{320,900}.webp`, transparent) replaces every copy of the old Wix logo files (`LOGO_SWAP` / `swap_logo()` in the script): the header, the big logo on the Foundation page (shown whole, not cropped), the menu tray, the footer and the Who We Are and Video page marks. The favicon is made from it too, and is remade whenever the logo file changes.
  - The homepage opens on a loading screen (`LOADER_*` in the script): the medallion on black, gently glowing, which slides up to reveal the page once it has loaded (shown for at least 1.4 s, never more than 5 s; a fade instead for visitors who prefer reduced motion; skipped without JavaScript). The big logo that sat over the guitar photo is removed (`PAGE_REMOVE`).
  - Tablets: Wix's own 751–1000px tablet layout was never finished (overlapping text, white on white), so the phone layout now runs up to 1000px (`tablet_breakpoints`: every `max-width: 750px` media rule in the pages and CSS becomes 1000px). A portrait tablet also lays the page out 540px wide and scales it to the screen (`TABLET_HEAD`), so it looks like a large phone instead of a stretched one. Landscape tablets wider than 1000px get the desktop layout.
  - Asset folder names, which become `assets/media`, `assets/static`, `assets/site` and `assets/video`.
  - Class and variable names (`wix` becomes `cul`).
  - The canonical and share links, which now point to culcha.org.

Always run it after a fresh clone, or the edits are lost.

The festival and Royally Speaking videos were too big to clone directly. They are compressed 720p copies in `site/assets/video/<id>.mp4`, and `customize.py` points the pages at them when they are present.

The Video page's own videos are listed in `VIDEOS` in `customize.py`: YouTube ids, or files in `scripts/assets/video/` with posters in `scripts/assets/`. Underground Spiritual, This is Guyana, Chio X Century and Views come from the Wix video channel. Wix protects those files, so they were captured from its player's stream and compressed to 720p H.264 (about 700 kb/s, AAC 128k; Views stays 360p, as on Wix).

Environment variables:

- `CHROME_PATH`: the Chrome or Chromium binary to use (default `/opt/pw-browsers/chromium`).
- `MAX_ASSET_MB`: files larger than this stay on Wix's CDN instead of being downloaded (default 25).

What the crawler does:

1. Starts at the home page and follows every internal link under `/culcha2`.
2. Loads each page in headless Chromium, scrolls it so lazy images load, and saves the rendered DOM.
3. Saves every image, font, stylesheet and video the page loaded. Then it downloads assets that the HTML or CSS references but that were not loaded on first paint.
4. Rewrites asset URLs and internal links to relative local paths, so the site works from any folder.
5. Removes Wix runtime scripts, the "Built on Wix Studio" ad bar and the cookie-consent banner. None of these work without the Wix platform.

## Limitations

- **This is a static copy.** Features that ran on Wix's servers do not work: forms, the forum, the donate/PayPal widget and the cookie settings. To keep them, replace them with a third-party service, for example Formspree for forms or a PayPal/Stripe donate link. The member login was removed from the header (`REMOVE_ELEMENTS` in `scripts/customize.py`).
- Wix's CSS is generated and machine-named (for example `.comp-l5k548oy`). It is fine to host as-is, but hand edits are easier on a rebuilt site.
