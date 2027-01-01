#!/usr/bin/env python3
"""Apply CULCHA's edits on top of a fresh clone in site/. Safe to run repeatedly.

  python3 scripts/customize.py [site_dir]

1. Footer copyright year -> COPYRIGHT_YEAR.
2. Menu tray built from MENU (CULCHA folder after ART).
3. Adds assets/culcha-menu.js so the tray and dropdown work without Wix.
4. Replaces Wix's "403 Forbidden" pages (PLACEHOLDERS) with a CULCHA "coming soon" page.
5. Hero backgrounds (HEROES: homepage, CULCHA Space, Volunteer) -> local photos, framed on their focal point on every screen size.
6. Design elements on ART_PAGES (homepage, CULCHA Space): assets/culcha-art.css + painted SVGs in assets/art.
7. Header on every page: transparent at the top, pinned and white once scrolled (culcha-header.css/.js).
8. Removes REMOVE_ELEMENTS (Wix-only widgets such as the member login) from every page, and
   PAGE_REMOVE from single pages; PAGE_LAYERS adds layers behind sections (homepage "Shaping CULCHA"
   brush strokes, Vision hero photo).
9. Removes Wix branding from the code: meta tags, comments, favicon, links, asset folder
   names, class/variable names, and the last files still loaded from Wix's servers.
"""
import hashlib
import html
import os
import re
import shutil
import sys

import json
import bs4
from PIL import Image

SITE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site'))
COPYRIGHT_YEAR = '2027'
# Menu tray, top to bottom: (page folder, label, sub-items or None).
# '' is the home page. A page folder of None makes a folder: its label only opens the dropdown
# (with JavaScript off it links to its first sub-item).
MENU = [
    ('', 'Home', None),
    ('music', 'MUSIC', [('podcast', 'Podcast')]),
    ('art', 'ART', [('video', 'Vision')]),
    (None, 'CULCHA', [
        ('about', 'Who We Are'),
        ('space', 'CULCHA Space'),
        ('events', 'Events'),
        ('donate', 'Contribute'),
        ('volunteer', 'Volunteer'),
        ('wildlife', 'Wildlife'),
    ]),
    ('festival', 'FESTIVAL', None),
    ('academy', 'ACADEMY', None),
]

# Pages served at a new address: Wix folder -> our folder. The script renames the folder and rewrites links;
# nginx.conf redirects the old address.
PAGE_MOVES = {'oju': 'video', 'weare': 'about', 'asetan': 'art', 'forum': 'academy'}

# Footer on every page: logo, then these columns left to right (stacked on phones), then the copyright.
# Each column: (heading, link target or None, lines). A link target is a page folder plus optional #anchor,
# or a full URL / mailto:. 'social' as lines means the social-media icons.
FOOTER_LOGO = 'assets/media/culcha-medallion-320.webp'
# The site logo: the gold medallion (scripts/assets/culcha-medallion-<width>.webp) replaces every copy of the
# old Wix logo files, M_A_C_20Logo-<hash>.png -> the size that suits where it is shown.
LOGO_SWAP = {
    'M_A_C_20Logo-1d910918e797.png': 'culcha-medallion-900.webp',  # the big logo on the homepage and Foundation
    'M_A_C_20Logo-353a1f3e3879.png': 'culcha-medallion-320.webp',
    'M_A_C_20Logo-c15b838906dd.png': 'culcha-medallion-320.webp',  # header
}
FOOTER_SOCIAL = [
    ('Instagram', 'https://www.instagram.com/culchasociety', 'assets/media/01c3aff52f2a4dffa526d7a9843d46ea-cfd68bd491ef.png'),
    ('Facebook', 'https://www.facebook.com/share/1HnvgZaJAB/', 'assets/media/0fdef751204647a3bbd7eaa2827ed4f9-ca8873cfe0cb.png'),
    ('YouTube', 'https://www.youtube.com/channel/UC52e51IASxOsP_65sdxVNJw?view_as=subscriber', 'assets/media/78aa2057f0cb42fbbaffcbc36280a64a-12e81c8d9269.png'),
]
FOOTER = [
    ('STAY CONNECTED', None, 'social'),
    ('CONTACT', None, [('Info@Culcha.org', 'mailto:Info@Culcha.org?subject=Hail Tribe!')]),
    ('DONATE', 'donate', [('Contribute', 'donate')]),
    ('HEADQUARTERS', None, [('16192 Coastal HWY', None), ('Lewes, DE', None)]),
    ('PRESS', 'festival#comp-lszmcmng', [('In the news', 'festival#comp-lszmcmng')]),
]

SITE_URL = 'https://culcha.org'
# Pages that are Wix's "403 Forbidden" page on the live site -> label for the placeholder.
PLACEHOLDERS = {'academy': 'ACADEMY'}
PLACEHOLDER_TEMPLATE = 'space'  # page whose header, menu and footer the placeholder reuses
PLACEHOLDER_TEXT = 'This page is coming soon. Please check back later.'
FAVICON_SOURCE = 'culcha-medallion'  # start of the logo image's file name in assets/media

# Section background photos, by page folder ('' = homepage): each page's hero, plus the homepage MUSIC section.
# Sized copies live in scripts/assets/<image>-<width>.jpg. focus is the point kept in view on every
# screen size (x% y%); focus_phone (optional) replaces it on phones and tablets (culcha-header.css).
# The guitar photo's focal point in Wix was 57% 41%. CULCHA Space uses a
# photo of an evening there: guests gathered by the stage. shade (optional) dims the photo so the
# white page title stays readable over busy or light backgrounds (1 = unchanged).
HEROES = [
    {'page': '', 'section': 'comp-l4ihbx4f', 'image': 'home-hero', 'widths': (800, 1400, 2000), 'focus': '57% 41%',
     'alt': 'Hands with silver rings resting on an acoustic guitar'},
    # MUSIC section background: the singer silhouette from the (removed) photo pair above it.
    {'page': '', 'section': 'comp-ldiopi02', 'image': 'music-bg', 'widths': (720, 1080), 'focus': '50% 15%',
     'alt': 'Silhouette of a singer with a microphone against a starry sky'},
    {'page': 'space', 'section': 'comp-l1gyjn0u', 'image': 'space-hero', 'widths': (800, 1400, 2000), 'focus': '40% 45%', 'focus_phone': '22% 45%', 'shade': 0.55,
     'alt': 'Guests gather beside a velvet rope at the edge of a low stage set with a drum kit and a saxophone, under pink light'},
    # CULCHA Space, section after the hero ("where creativity is the rights of passage"): the dancer
    # photo on black that was the homepage's ART tile.
    {'page': 'space', 'section': 'comp-leku7vvo', 'image': 'space-art', 'widths': (800, 1400, 1805), 'focus': '50% 45%',
     'alt': 'Black and white photo of a dancer arching backwards on a black background'},
    # Volunteer page hero: volunteers hanging a painting on a wooden frame outdoors (under the logo and Reach 1 Teach 1 Each 1)
    {'page': 'volunteer', 'section': 'comp-l1gyip9x', 'image': 'volunteer-hero', 'widths': (800, 1366), 'focus': '50% 30%', 'shade': 0.6,
     'alt': 'Volunteers hanging a large black and white painting on a wooden frame outdoors, one standing on a table'},
    # CULCHA Space, last section (now "Activities"): two women in white embracing on a lawn, in place of the spa video
    {'page': 'space', 'section': 'comp-l1gyjpky', 'image': 'space-activities', 'widths': (800, 1400, 2000), 'focus': '42% 40%',
     'lazy': True, 'alt': 'Two women dressed in white embracing on a sunlit lawn in front of trees'},
]

# Elements removed from every page, by the end of their id (the start differs per page).
REMOVE_ELEMENTS = {
    '_r_comp-leyvrxw7': 'member login in the header (Wix members only; does nothing on a static site)',
}

# Elements removed from single pages, by page folder ('' = homepage) and exact id.
PAGE_REMOVE = {
    '': {
        'comp-lsq2kstn': 'three photo tiles after the hero (their painted blocks moved to "Shaping CULCHA")',
        'comp-l4ih0vn7': 'sound bowl + singer photos above MUSIC (the singer is now the MUSIC background)',
        'comp-l1gyl2fq3': 'arrow under "Shaping CULCHA" (the dot ornament sits there now, see culcha-art.css)',
        'comp-ldip2x7n': 'the big logo over the guitar photo (the medallion shows on the loading screen instead, see LOADER_*)',
        'comp-ldhif2d7': 'the VIDEO section (its camera gear photo is now the Photo & Video photo on the ACADEMY page)',
    },
    'art': {
        'comp-lxq3c1cv': 'gold "A" badge at the top left of the hero',
        'comp-l5pojv9q': "the intro's three photos (they lead the Virtual Showroom's galleries now, see SHOWROOM)",
        # the rest of the page is now the Virtual Showroom (SHOWROOM / showroom_html()): its two project galleries hold
        # these sections' photos
        'comp-lilps3sd': 'FASHION and its three photos (Project 01 : Fashion gallery)',
        'comp-lxq4h0t8': 'Masterpiece: its photo is in the Fashion gallery; the other four were Wix stock mock-ups',
        'comp-lg05v35x': 'the old Virtual Showroom title and its three photos (Project 02 : S.E.X gallery)',
        'comp-lxq416n1': 'S.E.X text and "Project 01-05": the text and the first photo are in the S.E.X gallery; the rest were Wix stock',
        'comp-l5r3qx3b': 'dark figure study background (its photo was already off)',
        'comp-lilkswub': 'Nadia Balogou (her bio and three photos close the S.E.X gallery)',
        'comp-lilkp2fj': 'spa scene background (the photo is now the S.E.X cover)',
        'culcha-avids': 'our own Video section with Wellness Massage, added by earlier runs: the video is in the S.E.X portal now',
    },
    'ove': {'comp-l1gylzd3': 'section holding only the Wix "Bio" button (now in the hero, see ARTIST_BIOS)'},
    'eznira': {'comp-lxlsmp8p': 'section holding only the Wix "Bio" button (now in the hero, see ARTIST_BIOS)'},
    'podcast': {
        'comp-l1gyh7d1': 'neon ring slideshow (replaced by the podcast photo and the ORIJIN™ episodes, see PAGE_INSERT)',
        'comp-ltne1ziq': 'Wix Music "Mor Sound Vybz" playlist (its embed never loaded here)',
    },
    'music': {
        'comp-lsy8efrc': 'PLAYLIST / PODCASTS / FESTIVAL tiles section',
        'comp-lpasp2bd': 'Selector/DJ section',
        'comp-lswx44eu': 'artist photo strip (EZNIRA, ASHA, Chris Ove): now vinyl records, see VINYLS',
    },
    'space': {
        'comp-linn2gjs': 'Creative Awakening section',
        'comp-linms1ac': '1-on-1 Coaching section',
        'comp-l6fhms7x': 'Consult button (last section)',
    },
    'donate': {   # rebuilt in GIVE_*, see give_html
        'comp-l6bdrdsw': 'CULCHA CARE / Planned Gifts / Charitable Bequests',
        'comp-l6beve5f': 'Donate Auto & Goods / Employer Matching Gift / Life Insurance',
        'comp-l6bfg2kx': 'For Our Community / Retirement Plan / Other Ways to Give',
        'comp-lgzdieap': 'Cash App QR code',
    },
    'about': {
        'comp-l1gymvff': 'hero ("Where It All Started" on the market video): rebuilt in ABOUT, see about_html',
        'comp-lya5yyhx': 'intro (Music Art & Culture Foundation...): rebuilt in ABOUT',
        'comp-lyagd8yh': 'Founder: rebuilt in ABOUT',
        'comp-lyaegvl3': 'Mission: rebuilt in ABOUT',
        'comp-lyanjo6n': 'Vision: rebuilt in ABOUT',
        'comp-lyanrdf0': 'Activities: rebuilt in ABOUT',
        'comp-lyapiiep': 'Programs/Projects: rebuilt in ABOUT',
        'comp-l1gyn7gi': 'empty section',
    },
    'video': {
        'comp-l1gyisec': 'Vision hero (space video, later the woman being filmed): the page is a video channel now',
        'comp-lf1m9vn2': 'EORAURA tagline over the camera operator photo (the tagline moved into the video hero)',
        'comp-lgtw6txl': 'Wix Video "FOR THE CULCHA™" channel widget (rebuilt without Wix, see VIDEOS)',
    },
}

# Photos swapped into image elements, by page folder and element id: (file under assets/, alt text).
# Our own photos come from scripts/assets (copied to assets/media); others are already in assets/media.
PAGE_IMAGES = {
    # ASHA page hero: her portrait (from the Music page's artist photo strip) on the right, teal widened to the left
    'asha': {'comp-l1gylxjn4': ('media/asha-hero.jpg', 'ASHA in a bronze head wrap against a teal wall')},
    '': {
        # "Shaping CULCHA": the CULCHA wordmark, uncropped (Wix's copy cut off the letters' edges), shown whole
        'comp-l35354on': ('media/culcha-wordmark.png', 'CULCHA', 'contain'),
        # MUSIC, first of the two photos under it: the DJ from the MUSIC page's "Selector/dj" section
        'comp-ldgjlcvc': ('media/music-dj-597.jpg', 'DJ in a patterned cap pressing headphones on, in blue light'),
        # ...and the second: the singer from the Festival page (below the timeline, left of "Significance")
        'comp-ldgjlcw2': ('media/music-performer-650.jpg', 'Singer on stage with a fist raised and a microphone, fireworks behind'),
        # CULCHA, the two photos under it: the two that were first under ART (face paint, calabash)
        # (first under CULCHA: the festival crowd photo from the MUSIC page's FESTIVAL section)
        'comp-ldhiuk7w': ('media/culcha-fest-359.jpg', 'Festival crowd in the street, one person holding a phone up to film'),
        'comp-ldhiuk90': ('media/Sistars-a08a18699e5b.jpg', 'Water poured from a calabash into cupped hands'),
        # ART, the two photos under it: the spray painter (formerly first under MUSIC) and the carved face vase
        'comp-ldgtc65f': ('media/10648321_757011637707999_399968584672250-f22e736f2d6b.jpg',
                          'Hand spraying pastel paint onto a wooden wall'),
        'comp-ldgtc65u': ('media/20180818145714_IMG_4682-a94ebb51fcba.jpg', 'Carved wooden vase shaped like a face'),
    },
}

# Festival page: artistic timeline, shown below the hero (placed by culcha-art.css). Places, then their
# events: (date shown, ISO date, title, note). Each event gets its own colour (culcha-art.css).
TIMELINE_TITLE = 'Our Journey'
TIMELINE = [
    ('Brooklyn, NY, USA', [
        ('August 16th, 2014', '2014-08-16', '1st Annual BRF', 'Founding Organizer'),
        ('August 15th, 2015', '2015-08-15', '2nd Annual BRF', ''),
        ('December 2015', '2015-12', 'Music Art & Culture Foundation established', ''),
    ]),
    ('Georgetown, Guyana, South America', [
        ('April 26th, 2018', '2018-04-26', 'Established M.A.C Foundation in Guyana', ''),
        ('August 11, 2018', '2018-08-11', 'M.A.C Fest Press Conference', ''),
        ('August 18th, 2018', '2018-08-18', 'M.A.C Fest', ''),
        ('August 24th, 2018', '2018-08-24', 'M.A.C Fest Re-Camp(us)',
         'Sponsored by the University of Guyana and hosted on campus.'),
        ('October 13th, 2018', '2018-10-13', 'P.O.E.T.S fundraiser for University of Guyana student complex building', ''),
    ]),
    ('Brooklyn, NY', [
        ('October 5, 2019', '2019-10-05', 'CULCHA DAY', ''),
        ('January 31st, 2020', '2020-01-31', 'Underground Spiritual II', 'Sound Production'),
    ]),
    ('Atlanta, GA', [
        ('November 11th, 2020', '2020-11-11', 'Grand Opening of CULCHA SPACE', ''),
    ]),
    ('Brooklyn, NY', [
        ('November 3rd, 2024', '2024-11-03', 'Kréol Fest', 'Fashion Curator'),
    ]),
]


def timeline_html():
    e = html.escape
    rows, n = [], 0
    for place, events in TIMELINE:
        rows.append(f'<li class="tl-place" style="z-index:50"><span>{e(place)}</span></li>')
        for shown, iso, title, note in events:
            n += 1
            rows.append(
                f'<li class="tl-item tl-{"lr"[(n - 1) % 2]} tl-c{n}" style="z-index:{40 - n}"><span class="tl-dot" aria-hidden="true"><b class="tl-num">{n}</b></span>'
                f'<div class="tl-card"><time datetime="{iso}">{e(shown)}</time><h3>{e(title)}</h3>'
                + (f'<p>{e(note)}</p>' if note else '') + '</div></li>')
    return ('<section id="culcha-timeline" class="culcha-timeline" aria-labelledby="culcha-tl-title">'
            # mark it for the load animation before it is first painted (culcha-art.js runs it)
            '<script>document.getElementById("culcha-timeline").classList.add("tl-js")</script>'
            f'<h2 id="culcha-tl-title">{e(TIMELINE_TITLE)}</h2>'
            '<div class="tl-wrap"><div class="tl-line" aria-hidden="true"></div>'
            f'<ol class="tl">{"".join(rows)}</ol></div></section>')


# ORIJIN artists on the Music page, as vinyl records: (name, home country, link: page folder or URL, square cover
# photo in scripts/assets, the record label's two colours). The covers are square crops of the original Wix photos.
VINYLS = [
    ('EZNIRA', 'Nigeria', 'eznira', 'vinyl-eznira.jpg', '#E8141B', '#F2A814'),
    ('ASHA', 'Trinidad', 'asha', 'vinyl-asha.jpg', '#0E9AA7', '#F2A814'),
    ('Chris Ove', 'Guyana', 'ove', 'vinyl-ove.jpg', '#1A2EDC', '#8F1FD0'),
]
VINYL_TITLE = 'Artists'


def vinyls_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    items = []
    for name, home, link, cover, c1, c2 in VINYLS:
        ext = bool(re.match(r'https?:', link))
        href = link if ext else page_href(page_dir, link)
        target = ' target="_blank" rel="noopener"' if ext else ''
        e = html.escape
        items.append(
            f'<li><a class="vinyl" href="{e(href)}"{target} style="--v1:{c1};--v2:{c2}">'
            f'<span class="vinyl-disc" aria-hidden="true"><span class="vinyl-spin"><span class="vinyl-label">'
            f'<b>{e(name)}</b><small>ORIJIN</small></span></span></span>'
            f'<span class="vinyl-sleeve"><img src="{base}assets/media/{cover}" alt="" loading="lazy" width="900" height="900">'
            f'<span class="vinyl-name">{e(name)}</span><span class="vinyl-from">{e(home)}</span></span></a></li>')
    return ('<section id="culcha-vinyls" class="culcha-vinyls" aria-labelledby="culcha-vinyl-title">'
            '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
            f'<h2 id="culcha-vinyl-title">{html.escape(VINYL_TITLE)}</h2>'
            f'<ul class="vinyl-row">{"".join(items)}</ul></section>')


# Music players on the artist pages, in the empty block where Wix's music widget was (it ran on Wix's servers):
# page folder -> (that block's id, album data in scripts/assets/audio/<file>, or None for a "coming soon" card).
# The album files (audio, covers, lyrics) are copied from the original Wix player into scripts/assets/audio.
PLAYERS = {
    'eznira': ('comp-lhjg58qk', 'eznira.json'),
    'ove': ('comp-l1gyly2f', 'ove.json'),
    'asha': ('comp-l1gyly2f', None),   # built from the Chris Ove page, see make_asha()
}
# page folder -> (name, cover, note) for a page whose album is not in yet (data file None above).
PLAYER_SOON = {'asha': ('ASHA', 'media/vinyl-asha.jpg', 'Stay Tuned..')}

PLAY_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="i-play" d="M8 5.5v13l11-6.5z"/><path class="i-pause" d="M7 5h3.6v14H7zM13.4 5H17v14h-3.6z"/></svg>'
PREV_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6h2.4v12H6zM9.6 12 19 18V6z"/></svg>'
NEXT_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15.6 6H18v12h-2.4zM5 6v12l9.4-6z"/></svg>'


def player_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    e = html.escape
    _, data_file = PLAYERS[page_dir]
    if not data_file:
        name, cover, note = PLAYER_SOON[page_dir]
        return (f'<div class="culcha-player cp-soon" data-artist="{page_dir}"><div class="cp-art"><span class="cp-disc" aria-hidden="true"><span class="cp-disc-label"></span></span>'
                f'<img class="cp-cover" src="{base}assets/{cover}" alt="{e(name)}" loading="lazy"></div>'
                f'<div class="cp-main"><h2 class="cp-title">{e(name)}</h2><p class="cp-artist">{e(note)}</p></div></div>')
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'audio', data_file), encoding='utf-8'))
    a = lambda f: f'{base}assets/audio/{f}'
    mmss = lambda t: t.lstrip('0') if not t.startswith('00') else t[1:]
    rows, lyrics = [], []
    for i, t in enumerate(d['tracks']):
        cur = ' aria-current="true"' if i == 0 else ''
        bonus = '<em class="cp-bonus">Bonus</em>' if t['bonus'] else ''
        rows.append(f'<li><button type="button" class="cp-track" data-src="{a(t["audio"])}" data-cover="{a(t["cover"])}"{cur}>'
                    f'<span class="cp-n"><b>{i + 1}</b><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i></span>'
                    f'<span class="cp-t">{e(t["title"])}{bonus}</span><span class="cp-d">{mmss(t["duration"])}</span></button></li>')
        # synced lyrics (the line on show under the cover, culcha-header.js): [[start in seconds, line], ...]
        sync = json.dumps(t.get('synced') or [], ensure_ascii=False, separators=(',', ':'))
        lyrics.append(f'<template class="cp-lyr" data-sync="{e(sync)}">{e(t["lyrics"])}</template>')
    first = d['tracks'][0]
    return (
        f'<div class="culcha-player" data-culcha-player data-artist="{page_dir}">'
        f'<div class="cp-left"><div class="cp-art"><span class="cp-disc" aria-hidden="true"><span class="cp-disc-label"></span></span>'
        f'<img class="cp-cover" src="{a(d["cover"])}" data-album="{a(d["cover"])}" alt="{e(d["album"])} cover" loading="lazy"></div>'
        '<div class="cp-sync" aria-hidden="true" hidden><div class="cp-sync-in"></div></div></div>'
        f'<div class="cp-main">'
        f'<p class="cp-kicker">{e(d["details"].replace(" from " + d["artist"], ""))}</p>'
        f'<h2 class="cp-title">{e(d["album"])}</h2>'
        f'<p class="cp-artist">{e(d["artist"])}</p>'
        f'<div class="cp-bar"><button type="button" class="cp-prev" aria-label="Previous track">{PREV_SVG}</button>'
        f'<button type="button" class="cp-play" aria-label="Play">{PLAY_SVG}</button>'
        f'<button type="button" class="cp-next" aria-label="Next track">{NEXT_SVG}</button>'
        f'<div class="cp-now"><span class="cp-now-title">{e(first["title"])}</span>'
        f'<div class="cp-progress"><span class="cp-cur">0:00</span>'
        f'<input class="cp-seek" type="range" min="0" max="1000" value="0" step="1" aria-label="Seek">'
        f'<span class="cp-dur">{mmss(first["duration"])}</span></div></div></div>'
        f'<ol class="cp-tracks">{"".join(rows)}</ol>'
        f'<details class="cp-lyrics"{"" if first["lyrics"] else " hidden"}><summary>Lyrics</summary><pre>{e(first["lyrics"])}</pre></details>'
        f'{"".join(lyrics)}'
        f'<audio preload="none"></audio></div></div>')


def insert_player(doc, page_dir):
    """Fill the empty Wix music-widget block with our player (replacing an earlier run's)."""
    if page_dir not in PLAYERS:
        return doc
    cid = PLAYERS[page_dir][0]
    m = re.search(r'<div id="' + re.escape(cid) + r'"[^>]*>', doc)
    if not m:
        return doc
    depth, pos = 1, m.end()
    pat = re.compile(r'<(/?)div\b[^>]*>')
    while depth:
        t = pat.search(doc, pos)
        depth += -1 if t.group(1) else 1
        pos = t.end()
    end = pos - len('</div>')
    return doc[:m.end()] + player_html(page_dir) + doc[end:]


# Artist bios (text from the original Wix pop-ups, in scripts/assets/bios.json): a "Bio" button under
# the hero's social icons opens it in a dialog. page folder -> the hero's social bar id.
ARTIST_BIOS = {'ove': 'comp-l1gylxk14', 'eznira': 'comp-lh9d1fut', 'asha': 'comp-l1gylxk14'}


def bio_html(page_dir):
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'bios.json'), encoding='utf-8'))[page_dir]
    e = html.escape
    paras = ''.join(f'<p>{e(t)}</p>' for t in d['paragraphs'])
    return (f'<div class="culcha-bio"><button type="button" class="culcha-bio-btn" aria-haspopup="dialog">Bio</button>'
            f'<dialog class="culcha-bio-dlg" aria-labelledby="culcha-bio-title">'
            f'<button type="button" class="cb-close" aria-label="Close">&times;</button>'
            f'<p class="cb-kicker">Biography</p><h2 id="culcha-bio-title">{e(d["name"])}</h2>{paras}</dialog></div>')


def insert_bio(doc, page_dir):
    """Put the Bio button + dialog inside the hero's social bar (replacing an earlier run's)."""
    doc = re.sub(r'<div class="culcha-bio">.*?</dialog></div>', '', doc, flags=re.S)
    if page_dir not in ARTIST_BIOS:
        return doc
    m = re.search(r'<div id="' + re.escape(ARTIST_BIOS[page_dir]) + r'"[^>]*>', doc)
    return doc[:m.end()] + bio_html(page_dir) + doc[m.end():] if m else doc


# New sections inserted into a page before an existing section: page folder -> [(section id, builder(page_dir))].
# 'after:<id>' inserts after that section instead.
# A section added by an earlier run (same id) is replaced.
PAGE_INSERT = {
    'art': [('after:comp-l5pojuu0', lambda page_dir: showroom_html(page_dir))],   # after the intro
    'festival': [('comp-l1gymia0', lambda page_dir: timeline_html())],
    'music': [('after:comp-lpasxmfo', vinyls_html)],   # after ORIJIN, where the artist photo strip was (see PAGE_REMOVE)
    'podcast': [(':start', lambda page_dir: podcast_html(page_dir)),   # ':start' = first section of the page
                ('after:culcha-podcast', lambda page_dir: episodes_html(page_dir))],
    'video': [(':start', lambda page_dir: video_html(page_dir))],
    'about': [(':start', lambda page_dir: about_html(page_dir))],
    'donate': [(':start', lambda page_dir: give_html(page_dir))],
    'events': [(':start', lambda page_dir: events_html(page_dir))],
    'wildlife': [(':start', lambda page_dir: wildlife_html(page_dir))],
    'academy': [(':start', lambda page_dir: academy_html(page_dir))],
    'ove': [('after:comp-l1gylxoo', lambda page_dir: artist_videos_html(page_dir))],     # after the music player
    'eznira': [('after:comp-lh9d1fv3', lambda page_dir: artist_videos_html(page_dir))],
}


def podcast_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    return ('<section id="culcha-podcast" class="culcha-podcast" aria-labelledby="culcha-podcast-title">'
            f'<div class="pc-photo"><img src="{base}assets/media/podcast-radio.jpg" alt="Man in headphones and an embroidered '
            'cap speaking into a studio microphone, in purple light" width="720" height="1082"></div>'
            '<div class="pc-text"><p class="pc-kicker">CULCHA</p><h1 id="culcha-podcast-title">Podcasts</h1>'
            '<p class="pc-sub">Music streaming, recordings, podcast episodes, radio</p></div></section>')


# The episodes of the Wix Podcast player on the Wix Podcast page: the ORIJIN™ podcast, whose feed is SoundCloud's
# (feeds.soundcloud.com/users/soundcloud:users:17342188/sounds.rss). The audio streams from SoundCloud, as on Wix (the
# files are 110-300 MB each); covers saved in scripts/assets. Newest first: (title, description, length, cover,
# audio, SoundCloud page). Player in culcha-header.js.
PODCAST_SHOW = ('ORIJIN', 'podcast-orijin.jpg')
PODCAST_EPISODES = [
    ('Royally Speaking : Ep. 3 \u201cBoss Talk\u201d', 'Royally Speaking w/ SA-RA<br>\u201cBoss Talk\u201d', '1:59:01',
     'podcast-ep3-boss-talk.jpg', 'https://feeds.soundcloud.com/stream/739522291-orijinsound-bosstalk.mp3',
     'https://soundcloud.com/orijinsound/bosstalk'),
    ('Royally Speaking : Ep. 2 \u201cMOR WAX\u201d',
     'Royally Speaking w/ SA-RA<br>1st Interview of 2019 elaborating on the \u201cMOR WAX\u201d partnership', '2:00:32',
     'podcast-ep2-mor-wax.jpg', 'https://feeds.soundcloud.com/stream/736516075-orijinsound-ep2.m4a',
     'https://soundcloud.com/orijinsound/ep2'),
    ('Royally Speaking : Ep. 1 \u201cDe Healer\u201d',
     'The first installation of \u201cRoyally Speaking\u201d w/ SA-RA on Nigerian WAX Radio show \u201cWeekend Wave\u201d',
     '1:50:47', 'podcast-ep1-de-healer.jpg', 'https://feeds.soundcloud.com/stream/725855479-orijinsound-healer.m4a',
     'https://soundcloud.com/orijinsound/healer'),
    ('Weekend Wave | Guest Host SA-RA | Nigerian WAX Radio',
     'SA-RA returns to NYC and pull UP on Nigerian WAX Radio for an exclusive interview.<br>8/9/19', '2:07:42',
     'podcast-weekend-wave.jpg', 'https://feeds.soundcloud.com/stream/671463635-orijinsound-weekendwave.mp3',
     'https://soundcloud.com/orijinsound/weekendwave'),
]


def episodes_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    show, logo = PODCAST_SHOW
    items = []
    for n, (title, desc, length, cover, audio, link) in enumerate(PODCAST_EPISODES):
        h, m, sec = (int(x) for x in length.split(':'))
        secs = h * 3600 + m * 60 + sec
        plain = re.sub(r'<[^>]+>', ' ', title)
        latest = '<span class="pe-latest">Latest Episode</span>' if n == 0 else ''
        items.append(
            f'<li class="pe-ep" data-src="{audio}" data-dur="{secs}">'
            f'<button class="pe-play" type="button" aria-label="Play {html.escape(plain, quote=True)}">'
            f'<img src="{base}assets/media/{cover}" alt="" loading="lazy" width="800" height="800">'
            '<span class="pe-ico" aria-hidden="true"></span></button>'
            f'<div class="pe-body"><h3>{title}</h3>'
            f'<p class="pe-meta"><span>{-(-secs // 60)} min</span>{latest}</p>'
            f'<p class="pe-desc">{desc}</p>'
            '<div class="pe-bar" hidden><span class="pe-cur">0:00</span>'
            f'<input class="pe-seek" type="range" min="0" max="{secs}" step="1" value="0" aria-label="Position in {html.escape(plain, quote=True)}">'
            f'<span class="pe-tot">{length}</span></div>'
            f'<a class="pe-sc" href="{link}" target="_blank" rel="noopener">Listen on SoundCloud</a></div></li>')
    return ('<section id="culcha-episodes" class="culcha-episodes" aria-labelledby="pe-title" data-episodes>'
            '<div class="pe-ring" aria-hidden="true"></div><div class="pe-inner">'
            f'<img class="pe-logo" src="{base}assets/media/{logo}" alt="" width="800" height="800">'
            f'<h2 id="pe-title" class="culcha-uline">{show}<sup>\u2122</sup></h2>'
            '<p class="pe-kicker">Podcast Episodes</p>'
            f'<ol class="pe-list">{"".join(items)}</ol><audio class="pe-audio" preload="none"></audio></div></section>')

# Art page: the Virtual Showroom, after the intro. Two project covers; each opens its gallery portal, a full-screen
# slideshow over the project's backdrop (culcha-header.js: arrows, keyboard, swipe, thumbnails, autoplay with pause).
# Photos are Wix's originals at 1600 px, or the owner's own (scripts/assets/showroom-<key>.jpg, with an 800 px copy,
# -800.jpg, for the covers and thumbnails). A cover shows only on its button, not again in the slideshow.
# (key, kicker, name, cover (key, alt), backdrop photo or None, text, [(key, alt text, caption)])
SHOWROOM = [
    ('fashion', 'Project 01', 'Fashion',
     ('wrap', 'A woman in a wrap dress of bold blue, orange and pink African print, with beaded necklaces and bracelets'),
     None, 'A masterpiece exquisitely crafted by traditional artisans exclusively in Guyana and West Africa.', [
        ('choker', 'A wide beaded collar in turquoise, red, orange, white, yellow and purple, a turquoise stone at its centre, above a print dress', ''),
        ('print', 'A woman in a blue and orange print dress with pink and blue tie-dye sleeves swirls her skirt among tropical leaves, beaded collar and bracelets on', ''),
        ('barefoot', 'Bare feet in beaded blue anklets on grass and fallen leaves, under the hem of a bold print dress', ''),
        ('garden', 'A woman from behind in a low-backed pink and blue print dress, looking out over a green pond framed by leaves', ''),
        ('corset', 'A woman in an orange draped dress with a beaded green collar and a black corset beaded with a face and red flowers, a bronze shawl over one shoulder', ''),
        ('goddess', 'A woman in an orange dress and beaded collar seated on grass, a patterned shawl over one shoulder', ''),
        ('redanklet', 'A red, white and green beaded anklet on a bare ankle among blades of grass, the hem of a red dress above', ''),
        ('ear', 'A woman in a patterned head wrap among green leaves, an ear cuff at her ear', ''),
        ('profile', 'A woman in profile in a tall red and brown print head wrap, beaded collar and bronze shawl, chin on her hand by a river', ''),
        ('master', 'Hands with gold rings holding a mudcloth wrap, a green stone necklace above', ''),
        ('waist', 'Strands of gold and white waist beads tied over a white gathered skirt', ''),
        ('rings', 'A hand wearing a large red-stone ring, a carved brass ring and a beaded bracelet resting on wet green leaves', ''),
        ('august', 'A figure in a striped kaftan against trees and evening light', ''),
        ('anklets', 'Beaded anklets in bold colours above patterned blue slip-on shoes on red earth', ''),
        ('headwrap', 'Hands tying a black-and-white zigzag head wrap on a woman with closed eyes, a beaded collar at her neck', ''),
        ('zigzag', 'A woman with closed eyes and her face lifted to the sun, in a black-and-white zigzag head wrap, a cowrie shell earring and a white beaded collar, against green leaves', ''),
        ('greenwrap', 'A woman seen from behind in sunlight, a long yellow, green and blue head wrap falling down her bare back, among dark green leaves', ''),
    ]),
    ('sex', 'Project 02', 'S.E.X',
     ('spa', 'A painterly spa scene: women in head wraps lounging by a pool, one having her foot massaged'),
     # the backdrop: the full-width dark figure study that sat above Nadia Balogou on Wix
     'showroom-sex-bg.jpg',
     'S.E.X, or Sacred Energy Xchange*, was developed as a photo series and an intimate safe space where the Divine '
     'Feminine is honored, in her wholeness.', [
        ('figure', 'Black-and-white study of a nude woman from behind, hands clasped at her back, lit against black', ''),
        ('vs2', 'A woman lying on an orange sofa, her face hidden by her hair', ''),
        ('body1', 'Hands resting on bare skin in warm, low light', ''),
        ('vs1', 'A woman in silhouette by a sunlit window', ''),
        ('lace', 'A hand lifting the black lace edge of underwear over a hip, in warm light', ''),
    ]),
]
# Nadia Balogou: her section sits below the S.E.X slideshow in its portal (scroll down, or "Nadia Balogou ↓"), as on Wix
SHOWROOM_NADIA = ('Nadia Balogou',
                  'Born on the shores of Togo, West Africa and nurtured in the suburbs of Connecticut, USA. Nadia has paved '
                  'her way as a multi-disciplinary creative and strategist with an incessant passion and vision for the arts.',
                  [('nadia', '01. Visionary'), ('nadia1', '02. Creator'), ('nadia2', '03. Strategist')])


def showroom_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    m = lambda k, small=False: f'{base}assets/media/showroom-{k}{"-800" if small else ""}.jpg'
    e = lambda t: html.escape(t, quote=True)
    covers, portals = [], []
    for key, num, name, (ck, calt), bg, text, photos in SHOWROOM:
        slides = [(k, alt, cap, '') for k, alt, cap in photos]
        extra = ''
        if key == 'sex':  # Nadia Balogou: below the slideshow, laid out as on Wix (bio left, three cards stepping up)
            nname, bio, nphotos = SHOWROOM_NADIA
            cards = ''.join(
                f'<figure class="sr-nd-card"><img src="{m(k, True)}" alt="{e(nname)}, {e(lab[4:])}: a figure posed '
                f'on a sky-blue ground" loading="lazy"><figcaption>{lab[:3]}&nbsp; {lab[4:]}</figcaption></figure>'
                for k, lab in nphotos)
            # then the Body Wellness video (ARTIST_VIDEOS['art'], the artist pages' player), with its own ids and
            # as a div, so PAGE_REMOVE's culcha-avids and the page build's </section> search leave it alone
            video = (artist_videos_html(page_dir).replace('<section id="culcha-avids"', '<div id="sr-video"', 1)
                     .replace('culcha-avids-title', 'sr-video-title'))
            assert video.endswith('</section>')
            video = video[:-len('</section>')] + '</div>'
            extra = (f'<div class="sr-nadia" id="sr-nadia" role="region" aria-labelledby="sr-nd-name"><div class="sr-nd-text">'
                     f'<h4 id="sr-nd-name" class="culcha-uline culcha-uline-left">{e(nname)}</h4><p>{e(bio)}</p></div>'
                     f'<div class="sr-nd-cards">{cards}</div></div>' + video)  # a div: a </section> here would end the showroom early
        covers.append(
            f'<button type="button" class="sr-cover sr-{key}" aria-haspopup="dialog" aria-controls="sr-{key}">'
            f'<span class="sr-cover-img"><img src="{m(ck, True)}" alt="{e(calt)}"></span>'
            f'<span class="sr-cover-text"><span class="sr-num">{num}</span><span class="sr-name">{name}</span>'
            '<span class="sr-open">View gallery</span></span></button>')
        back = (f'<img class="sr-bg" src="{base}assets/media/{bg}" alt="" loading="lazy">' if bg else
                f'<img class="sr-bg sr-bg-blur" src="{m(ck, True)}" alt="" loading="lazy">')
        slide_html = ''.join(
            f'<figure class="sr-slide" data-i="{n}"' + (' aria-current="true"' if n == 0 else '') + '>'
            f'<img data-src="{m(k)}" alt="{e(alt)}">'
            + (f'<figcaption>{e(cap)}' + (f'<small>{e(note)}</small>' if note else '') + '</figcaption>' if cap else '')
            + '</figure>' for n, (k, alt, cap, note) in enumerate(slides))
        thumbs = ''.join(
            f'<button type="button" class="sr-thumb" data-i="{n}" aria-label="Photo {n + 1} of {len(slides)}"'
            + (' aria-current="true"' if n == 0 else '') + f'><img src="{m(k, True)}" alt="" loading="lazy"></button>'
            for n, (k, *_r) in enumerate(slides))
        portals.append(
            f'<div class="sr-portal sr-portal-{key}" id="sr-{key}" role="dialog" aria-modal="true" '
            f'aria-label="{e(num)} : {e(name)} gallery" hidden>{back}<div class="sr-veil"></div><div class="sr-stage">'
            f'<div class="sr-pt-head"><p class="sr-num">{num}</p><h3>{name}</h3>'
            + (f'<p class="sr-text">{e(text)}</p>' if text else '') + '</div>'
            f'<div class="sr-show" aria-roledescription="carousel">{slide_html}'
            '<button type="button" class="sr-prev" aria-label="Previous photo">&#8249;</button>'
            '<button type="button" class="sr-next" aria-label="Next photo">&#8250;</button></div>'
            f'<div class="sr-bar"><span class="sr-count" aria-live="polite">1 / {len(slides)}</span>'
            f'<div class="sr-thumbs">{thumbs}</div>'
            '<button type="button" class="sr-auto" aria-pressed="true" aria-label="Pause slideshow"></button></div>'
            + (f'<a class="sr-more" href="#sr-nadia">{e(SHOWROOM_NADIA[0])} <span aria-hidden="true">&#8595;</span></a>'
               if extra else '') + f'</div>{extra}'
            '<button type="button" class="sr-x" aria-label="Close gallery">&times;</button></div>')
    return ('<section id="culcha-showroom" class="culcha-showroom" aria-labelledby="sr-title" data-showroom>'
            '<div class="sr-inner"><h2 id="sr-title" class="culcha-uline">Virtual Showroom</h2>'
            f'<div class="sr-covers culcha-swash">{"".join(covers)}</div></div>{"".join(portals)}</section>')

# Video page (/video; the Wix page was /oju, "Oju-iTan"): laid out like the Royally Speaking channel page, with this
# page's own content. A silent loop from WAX Makossa in the hero, the channel beside its round logo, the featured
# player with About / Channel Description / Details, then the channel's videos in a row (player in culcha-header.js).
# The videos of the Wix "FOR THE CULCHA™" channel, in its order: (title, source, duration, poster in assets/media).
# Source 'yt:<id>' is a YouTube video (its player loads only when played); anything else is a file in assets/video
# (scripts/assets/video: Wix's own copies, downloaded from its video player).
VIDEO_TITLE = 'Video'
VIDEO_CHANNEL = 'FOR THE CULCHA'
VIDEO_LIST_TITLE = 'FOR THE CULCHA™'
VIDEO_ABOUT = 'A media production project telling stories of the PAST, documenting the PRESENT, while curating the CULCHA!'
VIDEO_TAGLINE = 'Celebrating Community &amp; Prosperity through <span>ART!</span>'
VIDEO_CONTACT = 'Info@Culcha.org'
VIDEO_HERO = ('video-hero-loop.mp4', 'video-hero.jpg')
VIDEOS = [
    ('Dapo DaVinci : The Weekend Wave Interview | Nigerian WAX Radio', 'yt:Om1iQbP_VMU', '01:16', 'video-dapo.jpg'),
    ('Watching You', 'yt:lcK3VdXglFw', '00:49', 'video-watching.jpg'),
    ('WAX Makossa', 'video-wax-makossa.mp4', '00:46', 'video-wax-makossa.jpg'),
    ('OG Theory Annual Derby Party : Gents Of NY Edition', 'video-og-theory.mp4', '01:52', 'video-og-theory.jpg'),
    ('FWBK', 'video-fwbk.mp4', '00:55', 'video-fwbk.jpg'),
    # from the Wix video channel (compressed 720p copies; Views was 360p on Wix)
    ('Underground Spiritual', 'video-underground-spiritual.mp4', '01:48', 'video-underground-spiritual.jpg'),
    ('This is Guyana', 'video-this-is-guyana.mp4', '03:11', 'video-this-is-guyana.jpg'),
    ('Chio X Century', 'video-chio-x-century.mp4', '01:11', 'video-chio-x-century.jpg'),
    ('Views', 'video-views.mp4', '01:07', 'video-views.jpg'),
    ('Mawuko', 'video-mawuko.mp4', '01:05', 'video-mawuko.jpg'),
]
ARROW_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15.4 4.6 8 12l7.4 7.4 1.6-1.6L11.2 12l5.8-5.8z"/></svg>'
NEXT_STYLE = '<svg style="transform:scaleX(-1)" '  # the same arrow, pointing right


def vp_items(videos, base):
    """The row of videos (thumbnail buttons) under a player: the Video page and the artist pages."""
    esc = lambda t: html.escape(t, quote=True)
    src = lambda v: v if v.startswith('yt:') else f'{base}assets/video/{v}'
    return ''.join(
        f'<li><button type="button" class="vp-item" data-src="{esc(src(v))}" data-title="{esc(t)}" data-d="{d}" '
        f'data-poster="{base}assets/media/{p}"' + (' aria-current="true"' if i == 0 else '') + '>'
        f'<span class="vp-thumb"><img src="{base}assets/media/{p}" alt="" width="1280" height="720" loading="lazy">'
        f'<span class="vp-ico"></span><span class="vp-d">{d}</span><span class="vp-on">Now playing</span></span>'
        f'<span class="vp-t">{esc(t)}</span></button></li>'
        for i, (t, v, d, p) in enumerate(videos))


# Artist pages: their own music videos (YouTube, from the Wix video channel), in a Videos section after the music
# player: a large player, the title playing, and the videos in a row (same player as the Video page). Not on the
# Video page. (title, source, duration, poster in scripts/assets), as in VIDEOS.
ARTIST_VIDEOS = {
    'ove': [
        ('Chris OVE - No Where (Official Lyric Video)', 'yt:ZzmuENhyBrY', '03:06', 'video-ove-no-where.jpg'),
        ('Chris OVE - Another Lover', 'yt:nodjZ6VjYOo', '02:33', 'video-ove-another-lover.jpg'),
        ('Chris OVE - 4BLOCK Freestyle', 'yt:BfUE8H0M6Cg', '02:57', 'video-ove-4block.jpg'),
    ],
    'eznira': [
        ('Eznira - Makoo', 'yt:bdnOiTBMWzM', '03:38', 'video-eznira-makoo.jpg'),
        ('EZNIRA - IYE', 'yt:0kNRiD8VA6g', '03:04', 'video-iye.jpg'),
    ],
    # Art page: after the Virtual Showroom (from the Wix video channel; a single video, so no row under it)
    'art': [('Body Wellness', 'video-wellness-massage.mp4', '01:03', 'video-wellness-massage.jpg')],   # in the S.E.X portal
}


def artist_videos_html(page_dir):
    videos = ARTIST_VIDEOS[page_dir]
    base = '../' * len(page_dir.split('/'))
    esc = lambda t: html.escape(t, quote=True)
    t, _, d, p = videos[0]
    arrows = len(videos) > 3
    single = len(videos) == 1   # one video: no row of thumbnails (it stays in the page, hidden, for the player)
    return (
        f'<section id="culcha-avids" class="culcha-vpage culcha-avids av-{page_dir}" aria-labelledby="culcha-avids-title" data-vpage>'
        '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div><div class="av-inner">'
        f'<h2 id="culcha-avids-title" class="vp-list-title">{"Video" if single else "Videos"}</h2>'
        f'<div class="vp-stage" data-vp-stage><img src="{base}assets/media/{p}" alt="" width="1280" height="720" loading="lazy">'
        f'<button type="button" class="culcha-video-play" aria-label="Play {esc(t)}"></button></div>'
        f'<p class="av-now">{"" if single else "<span class=\"av-label\">Now playing</span> "}<span class="vp-now">{esc(t)}</span> '
        f'<span class="vp-now-d">{d}</span></p>'
        + ('<div class="vp-rail" hidden>' if single else '<div class="vp-rail">')
        + (f'<button type="button" class="vp-arrow vp-prev" aria-label="Previous videos" disabled>{ARROW_SVG}</button>' if arrows else '')
        + f'<ul class="vp-list" aria-label="Videos">{vp_items(videos, base)}</ul>'
        + (f'<button type="button" class="vp-arrow vp-next" aria-label="More videos">{ARROW_SVG.replace("<svg ", NEXT_STYLE)}</button>' if arrows else '')
        + '</div></div></section>')


def video_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    esc = lambda t: html.escape(t, quote=True)
    src = lambda v: v if v.startswith('yt:') else f'{base}assets/video/{v}'
    first = VIDEOS[0]
    items = vp_items(VIDEOS, base)
    loop, poster = VIDEO_HERO
    return (
        f'<section id="culcha-video" class="culcha-vpage" aria-labelledby="culcha-video-title" data-vpage>'
        f'<div class="vp-hero"><video class="vp-hero-bg" src="{base}assets/video/{loop}" poster="{base}assets/media/{poster}" '
        'autoplay muted loop playsinline preload="auto" aria-hidden="true" tabindex="-1"></video>'
        f'<div class="vp-hero-text"><p class="vp-kicker">CULCHA</p><h1 id="culcha-video-title">{VIDEO_TITLE}</h1>'
        f'<p class="vp-tag">{VIDEO_TAGLINE}</p></div><span class="vp-edge" aria-hidden="true"></span></div>'
        f'<div class="vp-channel"><img class="vp-logo" src="{base}{FOOTER_LOGO}" alt="" width="92" height="92">'
        f'<div><h2>{VIDEO_CHANNEL}</h2><p>{len(VIDEOS)} videos</p></div></div>'
        '<div class="vp-main"><div class="vp-stage" data-vp-stage>'
        f'<img src="{base}assets/media/{first[3]}" alt="" width="1280" height="720">'
        f'<button type="button" class="culcha-video-play" aria-label="Play {esc(first[0])}"></button></div>'
        '<div class="vp-about"><h3>About</h3>'
        f'<h4>Now Playing</h4><p class="vp-now">{esc(first[0])}</p><p class="vp-now-d">{first[2]}</p>'
        f'<h4>Channel Description</h4><p>{VIDEO_ABOUT}</p>'
        f'<h4>Details</h4><p>Videos : {len(VIDEOS)}</p>'
        f'<p>Contact : <a href="mailto:{VIDEO_CONTACT}">{VIDEO_CONTACT}</a></p></div></div>'
        '<div class="vp-list-wrap"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        f'<h2 class="vp-list-title">{VIDEO_LIST_TITLE}</h2><div class="vp-rail">'
        f'<button type="button" class="vp-arrow vp-prev" aria-label="Previous videos" disabled>{ARROW_SVG}</button>'
        f'<ul class="vp-list" aria-label="{VIDEO_LIST_TITLE} videos">{items}</ul>'
        f'<button type="button" class="vp-arrow vp-next" aria-label="More videos">'
        f'{ARROW_SVG.replace("<svg ", NEXT_STYLE)}</button></div></div></section>')


# Who We Are page (/about; the Wix page was /weare): the page's own words and photos, rebuilt in the site's style.
# A silent loop of the Guyana market film behind "Where It All Started", the foundation's introduction on soft paint,
# then Founder, Mission, Vision and Activities as photo + text rows (each photo on a stroke of paint in its own
# colour, the rows alternating sides), and Programs/Projects over a full-width photo.
# Photos: scripts/assets/about-*.jpg (from the Wix originals); rows: (key, heading, paragraphs, photo, alt, link).
ABOUT_HERO = ('about-hero-loop.mp4', 'about-hero.jpg')
ABOUT_INTRO = ('<strong>Music Art &amp; Culture Foundation</strong>, fondly known as <strong>CULCHA Foundation</strong>, '
               'is a creative and cultural incubator designed to leverage the influence and resources of artists to drive '
               'meaningful philanthropic contributions and inspire a culture of giving within the <em>culcha</em>*.')
ABOUT_ROWS = [
    ('founder', 'Founder &amp; Cultural Ambassador', [
        'Starting from a young age, I learned the importance of giving back from my mother, who ensured that my birthdays '
        'became more than just a celebration for me; they became an opportunity to share joy by giving gifts and providing '
        'meals for the children in the community and at the local orphanage.',
        'Rather than shying away from or stigmatizing integral practices of my <em>culcha</em>*, I embrace and enrich them.'],
     'about-founder.jpg', 'SA-RA in white robes, a white head wrap and a beaded necklace, standing on a sunlit road',  # square crop, shown round
     None),   # (its Read More button to the SA-RA page was taken off)
    ('mission', 'Mission', [
        "Inspired to create a culture of giving within the community, CULCHA Foundation's mission is to harness the power "
        'of creativity as a catalyst for positive social change. By dedicating just 1% of business to philanthropic causes, '
        'artists have the power to lift millions out of extreme situations worldwide.',
        'By providing a platform for artists to be seen and engage with their communities, CULCHA Foundation seeks to foster '
        'a sense of conscious capitalism. We aim to inspire creatives to set a new benchmark for meaningful social impact '
        'and empathy.'],
     'about-mission.jpg', 'Hands adorned with rings holding an embroidered jewel box', None),
    ('vision', 'Vision', [
        'At the heart of CULCHA Foundation’s vision is a world where creativity and compassion intersect to create a lasting '
        'impact.',
        'Through innovative projects, collaborative partnerships, and grassroots initiatives, CULCHA Foundation envisions a '
        'future where art and culture are celebrated as essential pillars of a thriving and equitable society.'],
     'about-vision.jpg', 'Smiling woman being filmed outdoors, a camera in the foreground', None),
    # (key 'activities' keeps the row's styling; the row is now Programs/Projects)
    ('activities', 'Programs/<wbr>Projects', [
        'Supported by thousands of volunteers worldwide, CULCHA Foundation runs impactful projects, programs and events '
        'every quarter: <a href="../music/">Music</a>, <a href="../art/">Art &amp; Social Outreach Initiative</a>, and our '
        'annual <a href="../festival/">CULCHA Fest</a>.',
        'These activities embrace ethical creativity and democratize access to cultural richness, using technology to '
        'preserve and promote traditional practices in all their depth and glory.',
        'At the core of everything CULCHA Foundation does is expert leadership, guided by core values that reflect our '
        'commitment to social reform, inclusivity and transcending human experience.'],
     # three photos fanned out (culcha-art.css .ab-fan): the hand on a guitar neck from the old homepage MUSIC photo pair, waist beads being
     # tied, the paint cans (once the Volunteer page's photo)
     ('about-fan-guitar.jpg', 'about-fan-beads.jpg', 'about-fan-paint.jpg'),
     ('A hand in gold rings and bracelets on the neck of an electric guitar',
      'Hands tying strands of black and gold waist beads above a patterned white wrap',
      'Open cans of yellow and pink paint splattered with colour, seen from above'), None),
]
# A line under a row's heading: key -> text (the founder's name).
ABOUT_SUBTITLES = {'founder': 'SA-RA YAWOADA ODUYEFO I'}
# The full-width photo section at the end: the Eco-Volunteers photo and paragraph from the Volunteer page
ABOUT_PROGRAMS = ('Eco-Volunteers',
                  'Imagine, for a change, a community that is truly ECO-Conscious and not just commercially "green." Our '
                  'concern about the environment overrides obsessing over monetary gains. All year round we encourage '
                  'interested youths to contribute their service, passion and talents to our environmental (i.e. farming, '
                  'cleanup etc.) initiatives in exchange for full access to our resources and apprenticeship opportunities '
                  'with any of our projects. We are 100% all about the green!',
                  'about-eco.jpg', 'Volunteers collecting litter in white bags across a wide green lawn in town')


def about_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    media = lambda n: f'{base}assets/media/{n}'
    sizes = lambda n: Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', n)).size
    rows = ''
    for i, (key, head, paras, photo, alt, link) in enumerate(ABOUT_ROWS):
        if isinstance(photo, tuple):  # a fan of photos
            imgs = ''.join(f'<img src="{media(ph)}" alt="{html.escape(al)}" width="{sizes(ph)[0]}" height="{sizes(ph)[1]}" '
                           'loading="lazy">' for ph, al in zip(photo, alt))
            fig = f'<figure class="ab-photo ab-fan"><div class="culcha-paint" aria-hidden="true"><i></i></div>{imgs}</figure>'
        else:
            w, h = sizes(photo)
            fig = (f'<figure class="ab-photo"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
                   f'<img src="{media(photo)}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy"></figure>')
        rows += (f'<article class="ab-row ab-{key}' + (' ab-flip' if i % 2 == 0 else '') + f'" aria-labelledby="ab-{key}">'
                 + fig +
                 f'<div class="ab-text"><p class="ab-num">{i + 1:02d}</p><h2 id="ab-{key}">{head}</h2>'
                 + (f'<p class="ab-name">{ABOUT_SUBTITLES[key]}</p>' if key in ABOUT_SUBTITLES else '')
                 + ''.join(f'<p>{p}</p>' for p in paras)
                 + (f'<a class="ab-btn" href="{page_href(page_dir, link[0])}">{link[1]}</a>' if link else '')
                 + '</div></article>')
    loop, poster = ABOUT_HERO
    ph, ptext, pphoto, palt = ABOUT_PROGRAMS
    pw, ph_ = sizes(pphoto)
    return (
        '<section id="culcha-about" class="culcha-about" aria-labelledby="culcha-about-title">'
        f'<div class="ab-hero"><video class="ab-hero-bg" src="{base}assets/video/{loop}" poster="{media(poster)}" '
        'autoplay muted loop playsinline preload="auto" aria-hidden="true" tabindex="-1"></video>'
        '<div class="ab-hero-text"><p class="ab-kicker">Who We Are</p><h1 id="culcha-about-title">Where It All Started</h1></div>'
        '<span class="ab-edge" aria-hidden="true"></span></div>'
        '<div class="ab-intro"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        f'<img class="ab-mark" src="{base}{FOOTER_LOGO}" alt="" width="200" height="200">'
        f'<p class="ab-kicker2">Transcending Human Experience</p><p class="ab-lead">{ABOUT_INTRO}</p></div>'
        f'<div class="ab-rows">{rows}</div>'
        f'<div class="ab-programs"><img src="{media(pphoto)}" alt="{html.escape(palt)}" width="{pw}" height="{ph_}" loading="lazy">'
        f'<div class="ab-programs-text"><h2>{ph}</h2><p>{ptext}</p></div></div></section>')


# Contribute page (/donate): rebuilt in the Who We Are style (.culcha-about / .ab-* in culcha-art.css, plus .gv-*) from
# the page's own words and photos (sharper copies of the Wix originals in scripts/assets/give-*.jpg). Light grammar fixes.
GIVE_MAIL = 'mailto:Support@Culcha.org?subject=A%20Gift%20of%20Giving'
GIVE_LIST = 'https://d72a4ea2-b888-4adb-b2a9-f8b9878f7f87.filesusr.com/ugd/118bc9_d68972d289eb4441b5fb994245e2cf2e.pdf'
GIVE_HERO = ('give-hero.jpg', 'Three girls walking together, one carrying a bundle of wood on her shoulder')
GIVE_INTRO = ('Whether it is through monetary contributions or donations in kind, time or expertise, <strong>CULCHA '
              'Foundation</strong> offers a variety of opportunities for you to extend your support. Contributions can be '
              'made directly to specific CULCHA projects of your choice or to the general fund of the Foundation that '
              'supports a host of activities.')
GIVE_INTRO2 = ('<em>As we receive, we share. Compassion guides our spirit.</em> Annually, through our giving initiative, '
               '<strong>CULCHA CARE</strong>, individuals commencing projects that are impactful to the community and '
               'transcend the human experience of others receive a grant from donations or proceeds raised by CULCHA '
               'Foundation for that fiscal year.')
GIVE_ROWS = [
    ('planned', 'Planned Gifts', None, [
        'Often contributors don’t realize all the benefits that planned giving can bring to an individual and the foundation '
        'they support. You can leave a legacy by ensuring that CULCHA’s mission to transcend human experience through our '
        'rites of passage continues beyond your lifetime.',
        'Planned giving involves providing for a future gift to foundations through your financial and estate plans, while '
        'gaining several tax benefits. Options include contributing through your will, a charitable trust, an insurance '
        'policy or a retirement plan. You should always consult your financial, tax and legal professionals for guidance '
        'on your individual financial situation before making such a contribution.'],
     'give-planned.jpg', 'A woman in a long purple dress walking hand in hand with a girl in white down a street'),
    ('bequests', 'Charitable Bequests', None, [
        'A charitable bequest is a gift of property or a sum of money given through your will. Charitable gifts made '
        'through your will are 100 percent deductible for estate tax purposes. Bequests may be written as a percentage, '
        'residual, or specific monetary amount.'],
     'give-bequests.jpg', 'A woman in red smiling beside a carved clay vase with a face on it'),
    ('insurance', 'Life Insurance', 'Top Choice', [
        'Gifts of life insurance are an excellent way to support CULCHA. You may name CULCHA as the owner and beneficiary '
        'of an existing life insurance policy that may no longer be needed for its intended purpose.',
        'You can take an immediate federal tax deduction for the approximate cash value of the donated policy. CULCHA will '
        'immediately begin to receive the dividends from the policy, and will ultimately receive the insurance proceeds '
        'as well.'],
     'give-insurance.jpg', 'Carved wooden figures in warm light'),
    ('retirement', 'Retirement Plan', None, [
        'You may name CULCHA Foundation as beneficiary of all, or a portion, of your retirement account assets, such as '
        'your IRA, 401(k), 403(b), Keogh, or other qualified plan.'],
     'give-retirement.jpg', 'A small carved figure resting on rows of colourful beadwork'),
    ('auto', 'Donate Auto &amp; Goods', None, [
        'You can donate an automobile, gadgets or any refurbished goods in good condition that you no longer need. They '
        'gain a new life and are of great benefit to CULCHA Foundation, and you can enjoy the tax benefits.'],
     'give-auto.jpg', 'A silver SUV plugged into a wall charger'),
    ('other', 'Other Ways to Give', None, [
        'Your continued support is the pathway to realize harmony through individual transformation. We would like to make '
        'it easy for you to contribute in whatever way is most convenient for you.',
        'Email: send us a detailed email with your desired donation, being sure to include check or credit card '
        'information. Our system is secured and authorized to manage all donation processes.',
        f'For all donation related questions, please email <a href="{GIVE_MAIL}">Support@Culcha.org</a>.'],
     'give-other.jpg', 'Cowrie shells woven together on black cord'),
]
GIVE_MATCH = ('Employer Matching Gift', 'Many companies offer matching gift programs that will double, even triple, a '
              'donation’s value. Check with your company to see if they will match your donation to CULCHA Foundation.')
GIVE_COMMUNITY = ('For Our Community',
                  'Music Art &amp; Culture Foundation<br>16192 Coastal Highway<br>Lewes, DE 19975<br>USA',
                  'CULCHA Foundation is a 501(c)(3) tax-exempt (not-for-profit), volunteer-based organization. CULCHA '
                  'Foundation’s tax identification number is 47-5468779. If you are interested in making a planned gift or '
                  f'would like to discuss it further, please contact <a href="{GIVE_MAIL}">Support@Culcha.org</a>.')


def give_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    media = lambda n: f'{base}assets/media/{n}'
    sizes = lambda n: Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', n)).size
    rows = ''
    for i, (key, head, tag, paras, photo, alt) in enumerate(GIVE_ROWS):
        w, h = sizes(photo)
        links = ''
        if key in ('auto', 'other'):
            links = f'<a class="ab-btn" href="{GIVE_LIST}" target="_blank" rel="noopener">View Donation List</a>'
        rows += (f'<article class="ab-row gv-{key}' + (' ab-flip' if i % 2 == 0 else '') + f'" aria-labelledby="gv-{key}">'
                 f'<figure class="ab-photo"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
                 f'<img src="{media(photo)}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy">'
                 + (f'<figcaption class="gv-tag">{tag}</figcaption>' if tag else '') + '</figure>'
                 f'<div class="ab-text"><p class="ab-num">{i + 1:02d}</p><h2 id="gv-{key}">{head}</h2>'
                 + ''.join(f'<p>{p}</p>' for p in paras) + links + '</div></article>')
    hero, halt = GIVE_HERO
    mh, mtext = GIVE_MATCH
    ch, caddr, ctext = GIVE_COMMUNITY
    qw, qh = sizes('give-cashapp.jpg')
    return (
        '<section id="culcha-give" class="culcha-about culcha-give" aria-labelledby="culcha-give-title">'
        f'<div class="ab-hero"><img class="ab-hero-bg" src="{media(hero)}" alt="{html.escape(halt)}" fetchpriority="high">'
        '<div class="ab-hero-text"><p class="ab-kicker">Contribute</p><h1 id="culcha-give-title">CULCHA CARE</h1></div>'
        '<span class="ab-edge" aria-hidden="true"></span></div>'
        '<div class="ab-intro"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        f'<img class="ab-mark" src="{base}{FOOTER_LOGO}" alt="" width="200" height="200">'
        f'<p class="ab-kicker2">Ways to Give</p><p class="ab-lead">{GIVE_INTRO}</p><p class="gv-lead2">{GIVE_INTRO2}</p>'
        f'<a class="ab-btn gv-apply" href="{ACADEMY_GRANT_MAIL}">Apply for Grant</a></div>'
        f'<div class="ab-rows">{rows}</div>'
        '<div class="gv-give"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        '<div class="gv-give-in">'
        f'<figure class="gv-cash"><img src="{media("give-cashapp.jpg")}" alt="Cash App QR code: scan to pay $CulchaCash, '
        f'CULCHA Foundation" width="{qw}" height="{qh}" loading="lazy"></figure>'
        f'<div class="gv-give-text"><h2>{ch}</h2><p class="gv-addr">{caddr}</p><p>{ctext}</p>'
        f'<a class="ab-btn" href="{GIVE_MAIL}">Contribute</a>'
        f'<div class="gv-match"><h3>{mh}</h3><p>{mtext}</p></div></div>'
        '</div></div></section>')


# Events page (/events): no Wix original; made from the finished ACADEMY page (make_events) with its message taken
# out, then built in the Who We Are style (.culcha-about / .ab-* in culcha-art.css, plus .ev-*). The hero is a
# photo of a CULCHA gathering (EVENTS_HERO). EVENTS are the upcoming ones, JOURNEY the past ones (newest first), shown
# under an "Our Journey" heading: (key, flyer in scripts/assets, flyer alt text, kicker, title, subtitle, lead,
# details [(label, value)], contact line or '').
EVENTS_TITLE = 'Events'
EVENTS_DESCRIPTION = 'Upcoming CULCHA events: music, art and cultural affairs'
# The hero photo (scripts/assets): a CULCHA gathering, a speaker at the microphone among the circle.
EVENTS_HERO = ('events-hero.jpg', 'A speaker in striped trousers talks into a microphone, seated in a circle with others '
               'under pink and purple light, drums and cymbals behind them')
EVENTS = [
    ('rich-6ixx', 'event-rich-6ixx-vol2.jpg',
     'Flyer: 6ixx Ent presents Rich 6ixx Vol. 2, Aries Edition. Travis &amp; 6ixx Boss’ official birthday celebration, '
     'April 10th. Music by NYC top DJs. Doors open at 10 PM. Location to be announced. Sponsored by CULCHA Foundation.',
     'Upcoming', 'Rich 6ixx Vol. 2', 'Aries Edition',
     '6ixx Ent presents <strong>Travis &amp; 6ixx Boss</strong>’ official birthday celebration, with music by NYC’s top DJs.',
     [('Date', 'Saturday, April 10, 2027'), ('Doors', '10 PM'), ('Music', 'NYC Top DJs'), ('Location', 'To be announced')],
     'For more info call <a href="tel:+19294202746">929-420-2746</a> or <a href="tel:+16466064077">646-606-4077</a>'),
]
# An event's video, shown under its details: key -> (file in scripts/assets/video, poster in scripts/assets, label).
EVENT_VIDEOS = {
    'all-black-affair': ('event-all-black-affair.mp4', 'event-all-black-affair-poster.jpg', '4th Annual All Black Affair video'),
    'mute': ('event-mute.mp4', 'event-mute-poster.jpg', 'Mute Black and Darkkk video'),
}
JOURNEY_TITLE = 'Our Journey'
JOURNEY = [
    ('all-black-affair', 'event-all-black-affair.jpg',
     'Flyer: 6ixx Family Ent presents the 4th Annual All Black Affair, a sold-out success, Nov. 21st, at 178 Newport St. '
     'Music by NYC top DJs. Admission $30 at the door.',
     'November 21, 2026', '4th Annual All Black Affair', 'Sold Out Success',
     '6ixx Family Ent’s 4th Annual All Black Affair: a sold-out night with music by NYC’s top DJs.',
     [('Date', 'Saturday, November 21, 2026'), ('Location', '178 Newport St'), ('Music', 'NYC Top DJs'),
      ('Admission', '$30 at the door')],
     ''),
    ('mute', 'event-mute.jpg',
     'Flyer: 6ixxBoss presents Mute Black and Darkkk, a sold-out success, Saturday Nov 22. Food and hookah will be on sale. '
     'Admission $20, '
     'more at the door. Doors open 10 PM to 4 AM. Brooklyn, New York.',
     'November 22, 2025', 'Mute Black and Darkkk', 'Sold Out Success',
     '6ixxBoss presents Mute Black and Darkkk: a sold-out night in Brooklyn, with food and hookah.',
     [('Date', 'Saturday, November 22, 2025'), ('Location', 'Brooklyn, New York'), ('Doors', '10 PM – 4 AM'),
      ('Admission', '$20, more at the door')],
     ''),
]


def events_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    media = lambda n: f'{base}assets/media/{n}'
    sizes = lambda n: Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', n)).size
    def row(i, ev, past):
        key, flyer, alt, kicker, title, sub, lead, details, contact = ev
        w, h = sizes(flyer)
        return (f'<article class="ab-row ev-row ev-{key}' + (' ev-past' if past else '') + (' ab-flip' if i % 2 else '')
                + (' ev-tall' if h > w * 1.2 else '') + f'" aria-labelledby="ev-{key}">'
                f'<figure class="ab-photo ev-flyer"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
                f'<img src="{media(flyer)}" alt="{alt}" width="{w}" height="{h}"' + (' loading="lazy"' if i or past else '') + '>'
                + '</figure>'
                f'<div class="ab-text"><p class="ab-num">{kicker}</p><h2 id="ev-{key}">{title}</h2>'
                f'<p class="ev-sub">{sub}</p><p>{lead}</p>'
                '<dl class="ev-facts">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in details) + '</dl>'
                + (f'<p class="ev-contact">{contact}</p>' if contact else '') + video(key) + '</div></article>')

    def video(key):
        if key not in EVENT_VIDEOS:
            return ''
        f, poster, label = EVENT_VIDEOS[key]
        # the site's video button (culcha-header.css): a play button in a pulsing gold ring; the browser's controls
        # appear once it plays
        return (f'<figure class="ev-video"><video class="culcha-video" src="{base}assets/video/{f}" poster="{media(poster)}" '
                f'controlsList="nodownload" playsinline preload="none" aria-label="{html.escape(label)}" '
                'onplay="this.classList.add(\'is-playing\');this.controls=true"></video>'
                f'<button type="button" class="culcha-video-play" aria-label="Play {html.escape(label)}" '
                'onclick="this.previousElementSibling.play()"></button></figure>')
    def slide(i, ev):
        # Our Journey: one slide per past event: its flyer with its own details under it, its video beside them
        key, flyer, alt, kicker, title, sub, lead, details, contact = ev
        w, h = sizes(flyer)
        return (f'<article class="ev-slide ev-past ev-{key}" role="group" aria-roledescription="slide" '
                f'aria-label="{i + 1} of {len(JOURNEY)}: {html.escape(re.sub("<[^>]+>", "", title))}">'
                '<div class="ev-slide-main">'
                f'<figure class="ab-photo ev-flyer"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
                f'<img src="{media(flyer)}" alt="{alt}" width="{w}" height="{h}" loading="lazy">'
                + '</figure>'
                f'<div class="ab-text"><p class="ab-num">{kicker}</p><h2 id="ev-{key}">{title}</h2>'
                f'<p class="ev-sub">{sub}</p><p>{lead}</p>'
                '<dl class="ev-facts">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in details) + '</dl>'
                + (f'<p class="ev-contact">{contact}</p>' if contact else '') + '</div></div>'
                + video(key) + '</article>')

    rows = ''.join(row(i, ev, False) for i, ev in enumerate(EVENTS))
    if JOURNEY:
        # a slideshow (culcha-header.js: arrows, the dates, swipe, arrow keys); without JavaScript the slides stack
        dots = ''.join(f'<button type="button" class="ev-dot" data-i="{i}" aria-label="{html.escape(re.sub("<[^>]+>", "", ev[4]))}, '
                       f'{ev[3]}"' + (' aria-current="true"' if i == 0 else '') + f'>{re.sub(r"^(\w{3})\w*", r"\1", ev[3])}</button>'
                       for i, ev in enumerate(JOURNEY))
        rows += (f'<div class="ev-head ab-text"><p class="ab-num">Past Events</p><h2 id="ev-journey">{JOURNEY_TITLE}</h2></div>'
                 '<div class="ev-show" data-ev-show role="region" aria-roledescription="carousel" aria-labelledby="ev-journey">'
                 '<div class="ev-nav" hidden><button type="button" class="ev-arrow ev-prev" aria-label="Previous event"></button>'
                 f'<div class="ev-dots">{dots}</div>'
                 '<button type="button" class="ev-arrow ev-next" aria-label="Next event"></button></div>'
                 '<div class="ev-viewport"><div class="ev-track">'
                 + ''.join(slide(i, ev) for i, ev in enumerate(JOURNEY)) + '</div></div>'
                 '<p class="ev-count" aria-live="polite" hidden></p></div>')
    hero, halt = EVENTS_HERO
    return (
        '<section id="culcha-events" class="culcha-about culcha-events" aria-labelledby="culcha-events-title">'
        f'<div class="ab-hero"><img class="ab-hero-bg" src="{media(hero)}" alt="{html.escape(halt)}" fetchpriority="high">'
        f'<div class="ab-hero-text"><p class="ab-kicker">CULCHA</p><h1 id="culcha-events-title">{EVENTS_TITLE}</h1></div>'
        '<span class="ab-edge" aria-hidden="true"></span></div>'
        f'<div class="ab-rows">{rows}</div></section>')


# M.A.C.A, the Music Art Culture Academy (/academy, menu ACADEMY): once Wix's members-only page (/forum, a "403
# Forbidden" page, turned into a placeholder by make_placeholder); make_academy takes the placeholder's message out and
# academy_html fills it in the Who We Are style (.culcha-about / .ab-* in culcha-art.css, plus .ac-*): a guide for
# musicians, visual artists and photographers / videographers, then real funding programs (each checked on its official
# site; no deadlines or amounts, which change every cycle) and grant-writing tips.
ACADEMY_TITLE = 'M.A.C.A'
ACADEMY_NAME = 'Music Art Culture Academy'
ACADEMY_DESCRIPTION = ('M.A.C.A, the Music Art Culture Academy: in-depth guides for musicians, visual artists, '
                       'photographers, videographers and cultural ambassadors, plus funding and grant opportunities.')
ACADEMY_HERO = ('space-gathering.jpg', 'Seen from above, a musician in white plays an acoustic guitar for friends in a bright studio')
ACADEMY_MAIL = 'mailto:Info@Culcha.org?subject=M.A.C.A'
ACADEMY_GRANT_MAIL = 'mailto:Info@Culcha.org?subject=Grant%20Application'  # CULCHA CARE card: Apply for Grant
ACADEMY_INTRO = ('<strong>M.A.C.A</strong>, the <strong>Music Art Culture Academy</strong>, is where musicians, painters, '
                 'graphic artists, photographers, videographers and cultural ambassadors come to go deeper: '
                 'in-depth guides to the craft '
                 '<em>and</em> the business of your art, and real funding and grant opportunities to help you make the work.')
# Tracks: (anchor, css key, heading, who it is for, intro, photo, photo alt, [(module heading, [points])]).
ACADEMY_TRACKS = [
    ('musicians', 'music', 'Musicians', 'Songwriters · Producers · Performers · DJs',
     'A career in music runs on two engines: the craft and the business. These guides cover both, from the first demo '
     'to getting paid every time your music is played.',
     'academy-musicians.jpg', 'A singer in a shimmering gold gown and head scarf sings beside a violinist, on a stage '
     'washed in purple light', [
         ('Songwriting &amp; Composition', [
             'Write often and finish songs, even imperfect ones: finishing is a skill of its own.',
             'Study the songs you love. Map their structure (verse, pre-chorus, chorus, bridge), chords, melody and rhyme.',
             'Build each hook around one clear idea; the title usually lives in the chorus.',
             'Co-write to widen your range and your circle, and agree on the splits in writing, on a split sheet, before '
             'the session ends.']),
         ('Production &amp; Recording', [
             'Learn one DAW deeply (Ableton Live, FL Studio, Logic Pro or Pro Tools) rather than several on the surface.',
             'Treat your room before you buy gear: acoustic panels and good headphones beat an expensive microphone in a bad room.',
             'Record with headroom, peaks around −10 to −6 dBFS, so nothing clips.',
             'Compare your mix with professional tracks in your genre, at the same loudness, on several speakers.',
             'Mixing and mastering are crafts of their own: when a release matters, work with an engineer.']),
         ('Performance &amp; Live Shows', [
             'Rehearse the full set, transitions included, until you can play it without thinking.',
             'Shape the set like a story: open strong, move the energy in the middle, close with your best-known song.',
             'Send the venue a stage plot and an input list before the show.',
             'DJs: sort your library by key, BPM and energy, and read the room before you play your plan.']),
         ('Rights, Royalties &amp; Registration', [
             'Every release holds two copyrights: the composition (the song) and the sound recording (the master).',
             'Join a performing rights organization (ASCAP, BMI or SESAC) as a writer and register every song: they '
             'collect your public performance royalties.',
             'Register with The MLC for U.S. streaming mechanical royalties, and with SoundExchange for the digital '
             'performance royalties your recordings earn.',
             'Give every recording an ISRC (your distributor can issue them) and keep writers, splits and credits the same everywhere.']),
         ('Release &amp; Promotion', [
             'A distributor puts your music on the streaming services: compare fees and terms before you choose one.',
             'Plan each release four to six weeks ahead: artwork, credits, short video clips, and a pitch to editorial '
             'playlists through Spotify for Artists at least a week before release day.',
             'Build your own list: fans on your email or text list can be reached without an algorithm.',
             'Keep an electronic press kit (EPK) ready: a short bio, good photos, your best songs and videos, press and contact.']),
         ('Protect Your Work &amp; Career', [
             'Read every contract before you sign it, and have a music lawyer review anything long-term: management, '
             'label or publishing deals.',
             'Keep session files, stems and lyric drafts dated and backed up in two places.',
             'Register your important songs with the U.S. Copyright Office for the strongest legal protection.',
             'Your hearing is your career: wear musicians’ earplugs at loud shows and rehearsals.']),
     ]),
    ('visual-artists', 'visual', 'Visual Artists', 'Painters · Illustrators · Graphic Artists',
     'The fundamentals that make the work stronger, and the professional habits that get it seen, sold and protected.',
     'about-fan-paint.jpg', 'Open cans of yellow and pink paint splattered with colour, seen from above', [
         ('Fundamentals &amp; Practice', [
             'Draw from life every week: people, objects, places. Observation sharpens every other skill.',
             'Study value, light to dark, before colour: a strong picture still reads in black and white.',
             'Keep a sketchbook for ideas, studies and failures; it becomes the record of your growth.',
             'Copy works by artists you admire to learn their decisions, then make your own.']),
         ('Painting: Materials &amp; Technique', [
             'Learn your medium’s rules: oils dry slowly and are layered “fat over lean”, acrylics dry fast, and '
             'watercolour works from light to dark.',
             'Buy a few colours of artist-grade paint rather than many of student grade: a limited palette teaches mixing.',
             'Prime and prepare your surfaces properly so the work lasts.',
             'Ventilate your studio, and handle solvents and pigments safely.']),
         ('Graphic Design &amp; Digital Art', [
             'Master the basics: typography, grids, hierarchy, contrast and colour.',
             'Know your files: vector for logos, type and anything that scales; raster for photos and painting. CMYK for '
             'print, RGB for screens, and 300 dpi at the final size for print.',
             'Work in the industry tools (Adobe Illustrator, Photoshop, InDesign) or free ones such as Inkscape, Krita and GIMP.',
             'Before you sketch, ask the client who the audience is, where the design will live and what it must do.']),
         ('Portfolio &amp; Presentation', [
             'Show 10 to 20 of your strongest, most consistent pieces, and edit hard.',
             'Photograph work straight on, in even, diffused light, colour-corrected and cropped clean.',
             'Write your artist statement in plain language: what you make, how, and why.',
             'Keep a CV of exhibitions, commissions, awards and press, and update it after every show.']),
         ('Selling, Pricing &amp; Commissions', [
             'Price consistently, for example by size plus materials, and keep your online prices in line with your gallery’s.',
             'Put every commission in writing: scope, rounds of changes, a deposit (often half up front), the deadline '
             'and how the work may be used.',
             'Galleries usually take a commission, often around half of the sale: read the consignment agreement for '
             'pricing, insurance and when you get paid.',
             'Prints reach more buyers: edition them honestly and number them.']),
         ('Copyright &amp; Licensing', [
             'In the U.S. you own the copyright in your work from the moment it is created; selling a painting does not '
             'sell its copyright.',
             'License each use (a book cover, a brand, merchandise) for a fee, a term and a territory, in writing.',
             'Register key works with the U.S. Copyright Office: in the U.S. you need registration to sue, and timely '
             'registration to claim statutory damages.',
             'Post web-sized images online, and keep your originals and dated process files.']),
     ]),
    ('photo-video', 'lens', 'Photo &amp; Video', 'Photographers · Videographers · Filmmakers',
     'How to see, light, shoot, edit and deliver, and how to run the business behind the lens.',
     # the camera gear photo from the homepage's old VIDEO section
     'academy-gear.jpg', 'Camera gear laid out on concrete: cameras, lenses, a slider, a clapperboard, microphones and cables', [
         ('Camera Fundamentals', [
             'Learn the exposure triangle: aperture (depth of field), shutter speed (motion) and ISO (sensitivity). '
             'Shoot in manual until it is second nature.',
             'Shoot photos in RAW for the most room when editing.',
             'For video, set the shutter to about double the frame rate (1/50 at 24 or 25 fps) for natural motion blur.',
             'Know your lenses: wide for context, standard for honesty, telephoto for portraits and compression.']),
         ('Light &amp; Composition', [
             'Light is the subject: study its direction, its quality (hard or soft) and its colour.',
             'The golden hour gives warm, soft light; on harsh days, find open shade.',
             'Start with three-point lighting (key, fill and back light), then learn when to break it.',
             'Compose with thirds, leading lines and frames, and decide what to leave out.']),
         ('Sound for Video', [
             'Audiences forgive a soft image before bad sound: put a dedicated microphone (lavalier or shotgun) close to the speaker.',
             'Monitor on headphones, and record 30 seconds of room tone at every location.',
             'Set levels so dialogue peaks around −12 dBFS, with room for loud moments.']),
         ('Editing &amp; Post-production', [
             'Organize before you edit, and back up every card before you format it: three copies, on two kinds of '
             'storage, one of them off-site.',
             'Photo: Lightroom or Capture One. Video: DaVinci Resolve (free version), Premiere Pro or Final Cut Pro.',
             'Cut for story and rhythm first, then colour, then the sound mix.',
             'Calibrate your monitor, and correct colour before you grade it.']),
         ('Storytelling &amp; Documentary', [
             'Know your story in one sentence before you shoot.',
             'Capture establishing shots, details, reactions and B-roll: the edit needs choices.',
             'Earn trust: explain your project to the people in it and get their informed consent.',
             'For music videos and short films, plan with a shot list and storyboard, and schedule around the light.']),
         ('Business, Releases &amp; Rights', [
             'Get signed model releases (and property releases where needed) when work is used commercially.',
             'Contracts should cover deliverables, deadlines, revisions, usage, a kill fee and payment terms.',
             'You own the copyright in your images unless you sign it away: license their use rather than selling it outright.',
             'Check permit rules before filming in public: in New York City, permits come from the Mayor’s Office of Media '
             'and Entertainment. Flying a drone for work in the U.S. needs an FAA Part 107 certificate.']),
     ]),
    ('cultural-ambassadors', 'culture', 'Cultural Ambassadors', 'Culture Bearers · Artists · Community Leaders',
     'Cultural ambassadors help people of one culture understand another, person to person. Here is what the role '
     'asks, where it is practiced, and why cultural capital makes the work matter.',
     'academy-ambassadors.jpg', 'Ten people in tailored suits, head wraps, African prints and hats pose across the green '
     'seats of an empty grandstand', [
         ('Embodied Cultural Capital', [
             'Lasting habits of mind and body: knowledge, skills, language, manners and taste.',
             'It is gained over time, through upbringing, practice and education, and cannot be handed to someone else.',
             'For an ambassador it is your mother tongue, your traditions, your craft and the way you carry them.']),
         ('Objectified Cultural Capital', [
             'Cultural goods: artworks, instruments, textiles, books, recordings and sacred objects.',
             'They can be owned, given or sold, but understanding their meaning takes embodied capital.',
             'Care for, document and credit the objects of your culture: they hold its stories.']),
         ('Institutionalized Cultural Capital', [
             'Recognition from institutions: degrees, certifications, awards and fellowships.',
             'Credentials turn knowledge into standing that others can see and trust.',
             'Seek the residencies, honors and programs listed under Funding &amp; Grants below.']),
         ('Being a Cultural Ambassador', [
             'Know your tradition deeply: its history, its meanings and its elders.',
             'Ask permission before sharing sacred or community-held knowledge, and credit the people and places it comes from.',
             'Tell the story behind the work: context turns art into understanding.',
             'Listen as much as you share: exchange runs both ways.']),
         ('Building Your Cultural Capital', [
             'Keep learning: languages, history, craft and the arts of other cultures.',
             'Document your practice with recordings, photos and writing, and keep an archive.',
             'Build relationships with mentors, institutions and peers across communities.',
             'Turn recognition into opportunity: list your honors, residencies and press in your bio and CV.']),
         ('Cultural Exchange &amp; Travel', [
             'Plan international work early: visas, work permits and taxes take time.',
             'Partner with a host organization abroad; many exchange grants ask for one.',
             'Instruments or artworks made with protected materials (some ivory, tortoiseshell or rosewood) may need '
             'CITES permits to cross borders.',
             'An ATA Carnet lets you take professional equipment abroad temporarily without paying import duties.']),
     ]),
]
# Short essays under a track's photo row, in order: css key -> [(heading, paragraphs, tiles)]. Tiles (optional) are
# (heading, line) pairs shown as a grid under the paragraphs.
ACADEMY_ESSAYS = {
    'culture': [
        ('The Role of a Cultural Ambassador', [
            'A <strong>cultural ambassador</strong> is a person, or a group, trusted to help the people of one culture '
            'understand another. Ambassadors stand for the ideas, values and traditions of their culture and bring out its '
            'finer details through personal encounters and organized activities, building respect between peoples.',
            'This is not the work of a political diplomat. There are no treaties or state negotiations: the work is person '
            'to person, built on relationships, conversation and shared experience.',
            'Much of the role is translation in the widest sense: making social ideas, history and a sense of beauty clear '
            'to people who did not grow up with them. By showing a true and human picture of their society, ambassadors '
            'break down stereotypes and assumptions, bring the unfamiliar within reach, and open a conversation grounded '
            'in what all people have in common.'], None),
        ('Where Cultural Ambassadors Operate', [
            'Wherever cultures meet, there is room for an ambassador: on a festival stage abroad or at a neighborhood '
            'block party.'], [
            ('Stages &amp; Festivals', 'Performances, exhibitions and festivals, at home and abroad, where the art speaks first.'),
            ('Exchange Programs', 'Residencies, fellowships, tours and study abroad that place artists inside another community.'),
            ('Embassies &amp; Cultural Institutes', 'Governments and national cultural institutes host artists and events '
             'to share their culture abroad.'),
            ('Schools &amp; Universities', 'Workshops, talks and classroom visits that bring living culture to students.'),
            ('Museums &amp; Cultural Centers', 'As guides, curators, teaching artists and keepers of collections.'),
            ('Diaspora Communities', 'Keeping traditions alive far from home, and sharing them with new neighbors.'),
            ('Online', 'Social media, podcasts and video carry a culture to audiences everywhere.'),
            ('Everyday Life', 'Travel, food, fashion and language: every encounter is a chance to represent.'),
        ]),
        ('What Is Cultural Capital?', [
            '<strong>Cultural capital</strong> refers to the social assets of an individual, such as education, knowledge, '
            'style of speech, aesthetic preferences and credentials, that can promote social mobility within a stratified '
            'society. It functions as a relational resource within systems of exchange and social recognition, encompassing '
            'both material and symbolic goods that are considered valuable in a given social context. It has contributed to '
            'the accumulation of social status and power, and plays a central role in processes of social evaluation and '
            'legitimacy.',
            'Pierre Bourdieu and Jean-Claude Passeron introduced the concept in the 1970s to explain persistent inequalities '
            'in educational achievement. Bourdieu later elaborated the theory in <em>The Forms of Capital</em>, distinguishing '
            'three forms: <strong>embodied</strong>, <strong>objectified</strong> and <strong>institutionalized</strong> '
            'cultural capital.'], None),
    ],
}
# Funding programs: (group heading, [(name, what it funds and who for, official page)]).
ACADEMY_FUNDING_NOTE = ('Each link goes to the program’s official site. Deadlines, amounts and eligibility change every '
                        'cycle, so always read the current guidelines before you apply. CULCHA Foundation is not '
                        'affiliated with these organizations.')
ACADEMY_COMPASSION = ('CULCHA CARE',
                      'Our own giving initiative. As we receive, we share: each year, individuals commencing projects that '
                      'are impactful to the community and transcend the human experience of others receive a grant from '
                      'donations or proceeds raised by CULCHA Foundation for that fiscal year.')
ACADEMY_FUNDING = [
    ('For Musicians', [
        ('New Music USA', 'The Creator Fund gives project grants to individual music creators across the U.S., for new '
         'and existing work and collaborations.', 'https://newmusicusa.org/'),
        ('BMI Foundation', 'Yearly songwriting and composition awards and scholarships, such as the John Lennon Award for '
         'young songwriters.', 'https://bmifoundation.org/programs'),
        ('The ASCAP Foundation', 'Scholarships, awards and workshops for songwriters and composers.',
         'https://www.ascapfoundation.org/programs-and-grants'),
        ('Jazz Road (South Arts)', 'Touring and creative residency grants for U.S.-based jazz musicians, from emerging to '
         'established.', 'https://www.southarts.org/programs/jazz-road'),
        ('MusiCares', 'Help for people who work in music: basic living costs, health care, mental health, addiction '
         'recovery and disaster relief.', 'https://musicares.org/get-help/'),
    ]),
    ('For Visual Artists', [
        ('Pollock-Krasner Foundation', 'Grants for painters, sculptors, printmakers and artists who work on paper, based '
         'on artistic merit and financial need. Applications are open all year.', 'https://pkf.org/how-to-apply/'),
        ('Adolph &amp; Esther Gottlieb Foundation', 'Individual Support Grants for painters, sculptors and printmakers '
         'with a long career in mature work, and Emergency Grants after a fire, flood or medical emergency.',
         'https://www.gottliebfoundation.org/'),
        ('Foundation for Contemporary Arts', 'Emergency Grants: urgent, last-minute funding for a project with an '
         'imminent opportunity, for visual and performing artists and poets.',
         'https://www.foundationforcontemporaryarts.org/grants/emergency-grants'),
        ('Creative Capital', 'Unrestricted awards for artists in the visual and performing arts, film, literature and '
         'technology, through an open call.', 'https://creative-capital.org/'),
    ]),
    ('For Photographers &amp; Filmmakers', [
        ('Sundance Institute Documentary Fund', 'Grants for feature-length documentaries, including hybrid, animated and '
         'experimental work.', 'https://www.sundance.org/documentary-fund/'),
        ('Firelight Media Documentary Lab', 'A fellowship with a project grant and mentorship for U.S. filmmakers of '
         'color directing a first or second feature documentary.', 'https://www.firelightmedia.tv/programs/documentary-lab'),
        ('Catapult Film Fund', 'Early-stage research and development grants for documentary films, with editorial '
         'feedback and mentorship.', 'https://www.catapultfilmfund.org/'),
        ('Magnum Foundation', 'Grants and fellowships for documentary photographers working on social justice and human '
         'rights.', 'https://www.magnumfoundation.org/programs'),
        ('En Foco', 'A yearly fellowship for photographers and lens-based artists of color, with a group show and a '
         'feature in its journal, Nueva Luz.', 'https://enfoco.org/artist-fellowship/'),
    ]),
    ('For Cultural Ambassadors', [
        ('USArtists International', 'Grants for U.S. performing artists and ensembles invited to international festivals '
         'and arts marketplaces abroad, run by Mid Atlantic Arts with the National Endowment for the Arts.',
         'https://www.midatlanticarts.org/'),
        ('Fulbright U.S. Student Program', 'Grants to study, research or create abroad for a year, open to projects in '
         'the creative and performing arts.', 'https://us.fulbrightonline.org/'),
        ('Trust for Mutual Understanding', 'Grants to American nonprofits for direct exchange with artists abroad, '
         'mainly in the visual and performing arts.', 'https://tmuny.org/'),
        ('First Peoples Fund', 'The Cultural Capital Fellowship supports Native artists and culture bearers who pass on '
         'ancestral knowledge and cultural practices in their communities.', 'https://www.firstpeoplesfund.org/fellowships'),
        ('NEA National Heritage Fellowships', 'The nation’s highest honor in the folk and traditional arts, for master '
         'artists; anyone may nominate.', 'https://www.arts.gov/honors/heritage'),
        ('New York Folklore', 'Helps New York State folk and traditional artists find state funding, including '
         'apprenticeship grants that pass a tradition from master to learner.', 'https://nyfolklore.org/'),
        ('On the Move', 'A free guide to funding for artists traveling to and from the United States.',
         'https://on-the-move.org/resources/funding/mobility-funding-guide-united-states-america'),
    ]),
    ('In New York', [
        ('New York Foundation for the Arts', 'Artist Fellowships for New York State artists across many disciplines, '
         'and a national directory of grants and opportunities.', 'https://www.nyfa.org/'),
        ('Rauschenberg Medical Emergency Grants', 'One-time help with recent, unexpected medical, dental and mental health '
         'emergencies for artists in financial need, run by NYFA.', 'https://nyfa.org/awards-grants/rauschenberg-emergency-grants/'),
        ('Brooklyn Arts Council', 'The Brooklyn Arts Fund supports Brooklyn-based artists and organizations making arts '
         'projects for the public.', 'https://brooklynartscouncil.org/what-we-do/grants/brooklyn-arts-fund'),
    ]),
    ('In the DMV', [
        ('DC Commission on the Arts and Humanities', 'The Arts and Humanities Fellowship Program gives yearly fellowships '
         'to DC-resident artists across disciplines, Go-Go music included.', 'https://dcarts.dc.gov/'),
        ('Maryland State Arts Council', 'Grants for Artists help Maryland artists with working and living expenses; MSAC '
         'also offers Creativity and Professional Development grants.', 'https://msac.org/programs/grants-artists'),
        ('Virginia Commission for the Arts', 'Artist Fellowships for professional artists living in Virginia, in disciplines '
         'that change each year, and Artist Catalyst Grants.', 'https://vca.virginia.gov/'),
    ]),
    ('In Atlanta', [
        ('City of Atlanta Office of Cultural Affairs', 'Grants to Artist Projects and the Emerging Artist Award, for '
         'professional artists who live and work in the city.', 'https://ocaatlanta.com/'),
        ('Idea Capital', 'An artist-run collective giving yearly grants to metro Atlanta artists for bold, experimental '
         'projects, including the Artist as Activist Grant.', 'https://www.ideacapitalatlanta.org/'),
    ]),
    ('In Miami', [
        ('Miami-Dade County Department of Cultural Affairs', 'The Miami Individual Artists (MIA) Grants Program gives '
         'merit-based awards to artists in all disciplines rooted in Miami’s cultural life.', 'https://miamidadearts.org/'),
        ('Oolite Arts: The Ellies', 'Miami’s visual arts awards: Creator Awards fund significant projects by South '
         'Florida visual artists.', 'https://oolitearts.org/ellies/'),
    ]),
    ('In Orlando', [
        ('United Arts of Central Florida', 'Individual Artist grants for public-benefit projects by artists in Orange, '
         'Osceola, Seminole and Lake counties, plus calls for artists.',
         'https://unitedartscfl.org/initiatives/individual-artist-grant-projects/'),
    ]),
]
ACADEMY_TIPS = [
    ('Read the guidelines twice', 'Apply only where you clearly fit what the funder supports.'),
    ('Start early', 'Gather work samples, a budget and your bio weeks before the deadline.'),
    ('Lead with the project', 'Say what it is, why now, who it serves and what success looks like.'),
    ('Budget honestly', 'Make the numbers match your story, and include a fee for yourself.'),
    ('Show your best work', 'Choose strong, recent samples, clearly labelled.'),
    ('Get a fresh reader', 'If someone outside your field understands your draft, a panel will too.'),
    ('Find a fiscal sponsor', 'Many funders give only to nonprofits; a fiscal sponsor lets individual artists apply through one.'),
    ('Keep going', 'Track deadlines, save your answers to reuse, and if you are turned down, ask for feedback and apply again.'),
]
ACADEMY_CLOSE = ('Grow With Us',
                 'M.A.C.A is growing. Questions about your craft, a grant application or creating with CULCHA? '
                 'Write to us at <a href="mailto:Info@Culcha.org?subject=M.A.C.A">Info@Culcha.org</a>.')


def essay_html(key):
    out = ''
    for n, (eh, paras, tiles) in enumerate(ACADEMY_ESSAYS.get(key, [])):
        out += (f'<div class="ac-essay"><div class="ab-text"><h2 id="ac-{key}-essay{n + 1}">{eh}</h2></div>'
                + ''.join(f'<p>{p}</p>' for p in paras)
                + ('<div class="ac-where">' + ''.join(f'<div><h4>{t}</h4><p>{d}</p></div>' for t, d in tiles) + '</div>'
                   if tiles else '') + '</div>')
    return out


def academy_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    media = lambda n: f'{base}assets/media/{n}'
    sizes = lambda n: Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', n)).size
    jump = ''.join(f'<a href="#{a}">{h}</a>' for a, _, h, *_ in ACADEMY_TRACKS) + '<a href="#funding">Funding &amp; Grants</a>'
    tracks = ''
    for i, (anchor, key, head, who, intro, photo, alt, mods) in enumerate(ACADEMY_TRACKS):
        w, h = sizes(photo)
        guide = ''.join(f'<div class="ac-mod"><h3>{mh}</h3><ul>' + ''.join(f'<li>{p}</li>' for p in pts) + '</ul></div>'
                        for mh, pts in mods)
        tracks += (f'<div class="ac-track ac-{key}" id="{anchor}">'
                   f'<article class="ab-row' + (' ab-flip' if i % 2 else '') + f'" aria-labelledby="ac-{key}">'
                   f'<figure class="ab-photo"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
                   f'<img src="{media(photo)}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy"></figure>'
                   f'<div class="ab-text"><p class="ab-num">{i + 1:02d}</p><h2 id="ac-{key}">{head}</h2>'
                   f'<p class="ac-who">{who}</p><p>{intro}</p></div></article>'
                   + essay_html(key) +
                   f'<div class="ac-guide">{guide}</div></div>')
    groups = ''
    for gh, items in ACADEMY_FUNDING:
        cards = ''.join(f'<div class="ac-card"><h4>{n}</h4><p>{t}</p>'
                        f'<a href="{u}" target="_blank" rel="noopener">Official site<span class="ac-visually-hidden">: '
                        f'{n}</span></a></div>' for n, t, u in items)
        groups += f'<h3 class="ac-group">{gh}</h3><div class="ac-fund">{cards}</div>'
    ch, ctext = ACADEMY_COMPASSION
    tips = ''.join(f'<li><h4>{t}</h4><p>{p}</p></li>' for t, p in ACADEMY_TIPS)
    hero, halt = ACADEMY_HERO
    n = len(ACADEMY_TRACKS) + 1
    clh, cltext = ACADEMY_CLOSE
    return (
        '<section id="culcha-academy" class="culcha-about culcha-academy" aria-labelledby="culcha-academy-title">'
        f'<div class="ab-hero"><img class="ab-hero-bg" src="{media(hero)}" alt="{html.escape(halt)}" fetchpriority="high">'
        f'<div class="ab-hero-text"><p class="ab-kicker">{ACADEMY_NAME}</p><h1 id="culcha-academy-title">{ACADEMY_TITLE}</h1></div>'
        '<span class="ab-edge" aria-hidden="true"></span></div>'
        '<div class="ab-intro"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        f'<img class="ab-mark" src="{base}{FOOTER_LOGO}" alt="" width="200" height="200">'
        f'<p class="ab-kicker2">Learn the Craft · Fund the Work</p><p class="ab-lead">{ACADEMY_INTRO}</p>'
        f'<nav class="ac-jump" aria-label="On this page">{jump}</nav></div>'
        f'<div class="ab-rows">{tracks}'
        '<div class="ac-funding" id="funding">'
        f'<div class="ac-head ab-text"><p class="ab-num">{n:02d}</p><h2 id="ac-funding">Funding &amp; Grants</h2>'
        f'<p>{ACADEMY_FUNDING_NOTE}</p></div>'
        f'<div class="ac-feature"><p class="ac-feature-kicker">From CULCHA Foundation</p><h3>{ch}</h3><p>{ctext}</p>'
        f'<a class="ab-btn" href="{page_href(page_dir, "donate")}">About CULCHA CARE</a>'
        f'<a class="ab-btn ac-btn2" href="{ACADEMY_MAIL}">Ask Us</a>'
        f'<a class="ab-btn ac-apply" href="{ACADEMY_GRANT_MAIL}">Apply for Grant</a></div>'
        f'{groups}'
        '<h3 class="ac-group">Grant-Writing Tips</h3>'
        f'<ol class="ac-tips">{tips}</ol></div></div>'
        '<div class="ab-intro ac-close"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
        f'<div class="ab-text"><h2 id="ac-close">{clh}</h2><p>{cltext}</p></div>'
        f'<a class="ab-btn" href="{ACADEMY_MAIL}">Email</a></div>'
        '</section>')


def make_academy(doc):
    """The ACADEMY page (M.A.C.A): the placeholder made from Wix's 403 page, with its "coming soon" message taken out and
    its own name, description and share image; academy_html fills it (PAGE_INSERT)."""
    doc = re.sub(r'<section data-culcha-placeholder.*?</section>', '', doc, count=1, flags=re.S)
    doc = re.sub(r'<meta (?:name|property)="(?:description|og:description|twitter:description)"[^>]*>', '', doc)
    d = html.escape(ACADEMY_DESCRIPTION)
    doc = doc.replace('<meta property="og:title"', f'<meta name="description" content="{d}"><meta property="og:description" '
                      f'content="{d}"><meta name="twitter:description" content="{d}"><meta property="og:title"', 1)
    img = f'https://culcha.org/assets/media/{ACADEMY_HERO[0]}'
    doc = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")[^"]*(")', lambda m: m.group(1) + img + m.group(2), doc)
    w, h = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', ACADEMY_HERO[0])).size
    doc = re.sub(r'<meta property="og:image:(width|height)" content="\d+">',
                 lambda m: f'<meta property="og:image:{m.group(1)}" content="{w if m.group(1) == "width" else h}">', doc)
    return seo_title(doc, ACADEMY_TITLE)


# Every page's title (the browser tab and search results; also og:title and twitter:title for shared links) ends with
# " | CULCHA Foundation": the page's own name, then the site's. og:site_name says the same.
SEO_SITE = 'CULCHA Foundation'


def seo_title(doc, name=None):
    """Give the page's <title>, og:title and twitter:title the form "<name> | CULCHA Foundation" (name: the page's own
    name, by default its current title without any " | CULCHA" / " | Culcha Foundation" ending)."""
    m = re.search(r'<title>(.*?)</title>', doc, re.S)
    if not m:
        return doc
    if name is None:
        name = re.sub(r'\s*\|\s*culcha(?:\s+foundation)?\s*$', '', html.unescape(m.group(1)).strip(), flags=re.I)
    full = f'{name} | {SEO_SITE}'
    doc = doc[:m.start()] + f'<title>{html.escape(full, quote=False)}</title>' + doc[m.end():]
    doc = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*(")',
                 lambda x: x.group(1) + html.escape(full) + x.group(2), doc)
    return re.sub(r'(<meta property="og:site_name" content=")[^"]*(")', lambda x: x.group(1) + SEO_SITE + x.group(2), doc)


def make_events(academy_doc):
    """The Events page has no Wix original: it is the (processed) ACADEMY page, with its title, addresses and
    description changed and its own content taken out; events_html fills it (PAGE_INSERT)."""
    doc = seo_title(academy_doc, EVENTS_TITLE).replace('https://culcha.org/academy/', 'https://culcha.org/events/')
    doc = re.sub(r'<section id="culcha-academy".*?</section>', '', doc, count=1, flags=re.S)
    doc = re.sub(r'<meta (?:name|property)="(?:description|og:description|twitter:description)"[^>]*>', '', doc)
    doc = re.sub(r'<section data-culcha-placeholder.*?</section>', '', doc, count=1, flags=re.S)
    d = html.escape(EVENTS_DESCRIPTION)
    doc = doc.replace('<meta property="og:title"', f'<meta name="description" content="{d}"><meta property="og:description" '
                      f'content="{d}"><meta name="twitter:description" content="{d}"><meta property="og:title"', 1)
    img = f'https://culcha.org/assets/media/{EVENTS[0][1]}'
    doc = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")[^"]*(")', lambda m: m.group(1) + img + m.group(2), doc)
    doc = re.sub(r'<meta property="og:image:(width|height)" content="\d+">', lambda m: f'<meta property="og:image:{m.group(1)}" content="1254">', doc)
    return doc



# Wildlife page (/wildlife): Culcha Wildlife, the foundation's home for rescued wildlife. No Wix original: made like
# Events from the finished ACADEMY page (make_wildlife), filled by wildlife_html. For now its only photo is the
# Facebook page's profile picture (a squirrel monkey upside down, 720px square) as the hero, and the monkey video
# in the row below it beside the words and the Facebook button.
WILDLIFE_TITLE = 'Wildlife'
WILDLIFE_NAME = 'Meet Makoo'  # the intro row's heading, over his story
WILDLIFE_DESCRIPTION = 'Culcha Wildlife: providing a home and safe haven for rescued wildlife'
WILDLIFE_PHOTO = ('wildlife-monkey.jpg', 'A squirrel monkey hangs upside down among banana leaves, looking at the camera')
WILDLIFE_TEXT = 'Providing a home &amp; safe haven for rescued animals.'  # under the hero title
WILDLIFE_FB = 'https://www.facebook.com/CulchaWildlife'
WILDLIFE_IG = 'https://www.instagram.com/culchawildlife'
# Beside the video, under the CULCHA Wildlife heading (under the video on phones): Makoo, the monkey in the video.
WILDLIFE_MAKOO = [
    '“It’s not the size of the animal in the fight, it’s the size of the fight in the animal.” For one small monkey, '
    'that fight is what kept him alive. Captured from his natural habitat, he was being shopped around for sale, and '
    'SA-RA watched him being teased and beaten just so potential customers could be entertained by his reactions.',
    'He was just eight months old, with an open wound on his chin that bled heavily. SA-RA bargained for him and brought '
    'him home. With the right care he was nursed and nourished back to full health, and treated like royalty. SA-RA named '
    'him <strong>Makoo</strong> and adorned him with a beaded necklace made by hand.',
    'For weeks Makoo was aggressive every day, but he was never mistreated, and in time he began to interact with us. '
    'Within a few months his confidence had visibly grown, and so had his trust in people.',
    'We have since released him, and to our surprise he still visits the sanctuary, to sleep or just to spend a little '
    'time with us. Today Makoo lives in nature, and whenever he chooses to visit, his favorite treats are waiting.',
]
# Under the intro row: the story (in the M.A.C.A essay panel style), then the animal sections, then last the privacy
# note (in the dark CULCHA CARE card style) with the Follow on Facebook and Instagram buttons, one under the other.
WILDLIFE_STORY = ('Our Story', [
    'CULCHA Wildlife’s journey began not as a grand vision, but as a sacred sanctuary for SA-RA and his beloved '
    'sakiwinki monkey. The turning point came unexpectedly, when a local Guyanese poacher who ships animals to the US '
    'approached him offering to sell a collection of exotic Amazonian animals: a jaguar cub, toucans, rabbits, macaws, '
    'parrots, monkeys and ball pythons.',
    'That single moment sparked a profound realization: exotic animals deserve more than survival. They deserve '
    'sanctuary, respect and a life of dignity. What began with one sakiwinki monkey evolved into a commitment to '
    'conservation and care.',
    'Over the years, as the law permits, SA-RA has transformed his private spaces in Guyana and the USA into a sanctuary '
    'that puts the rescue and welfare of poached animals above all else. Each habitat is meticulously designed, every '
    'animal receives professional care, and the philosophy remains unchanged: <em>true luxury lies in love, care and responsibility</em>.',
    'CULCHA Wildlife stands as a testament to how personal passion, guided by ethics and purpose, can create something '
    'truly extraordinary.',
])
WILDLIFE_PRIVATE = ('Invitation Only', 'A Sacred Sanctuary',
    'Because of how these animals were rescued, and the traumatizing conditions they were kept in, CULCHA Wildlife is '
    'not open to the public. We are an exclusive, invitation-only sanctuary, hosting a carefully selected group of '
    'dignitaries, VIPs and global celebrities. This privacy frees us from the pressures of mass tourism, so we can keep '
    'the highest standards of animal welfare and create truly meaningful experiences for our guests.')
# Sections under the intro row, one per kind of animal: (anchor, kicker, heading, photos). Photos are
# (file in scripts/assets, alt text, focus for the 4:3 crop). The first photo is the big one: 4 columns on
# laptops (it takes 2x2, the rest fill the other 2x2), 2 on tablets (it spans both), 1 on phones. A section of
# four photos is an even 2x2 grid instead (wl-n4); a single photo is shown whole, wide (wl-n1).
# Videos in the Events page's video frame (gold ring, the site's play button): 'intro' is the one beside the intro
# words (where a photo would be); a section anchor puts one centred under that section's photos.
# anchor -> (file in scripts/assets/video, poster in scripts/assets, label).
WILDLIFE_VIDEOS = {
    'intro': ('wildlife-monkey.mp4', 'wildlife-monkey-video-poster.jpg', 'Squirrel monkey eating sweets video'),
}
WILDLIFE_SECTIONS = [
    ('monkeys', 'Monkeys', 'Sakiwinki Monkeys', [
        ('wildlife-monkey-shoulder.jpg', 'A squirrel monkey perches on the shoulder of someone in a white head wrap, white '
         'T-shirt and long beaded necklaces, who looks down beside it', '50% 38%'),
        ('wildlife-monkey-lookout.jpg', 'A squirrel monkey lies across the top of someone’s locs, looking out', '30% 40%'),
        ('wildlife-monkey-nap.jpg', 'A squirrel monkey curled up asleep on top of someone’s locs, its tail looped over its back', '50% 50%'),
        ('wildlife-monkey-curious.jpg', 'A squirrel monkey on top of someone’s locs looks straight at the camera, its tail curled round', '50% 40%'),
        ('wildlife-monkey-banana.jpg', 'A squirrel monkey eats a piece of banana among broad green leaves, its tongue out', '50% 62%'),
    ]),
    ('birds', 'Birds', 'Amazonian Macaw &amp; Parrots', [
        ('wildlife-bird-arm.jpg', 'A blue-and-gold macaw perched on the raised hand of someone in a red embroidered cap and a '
         'striped wrap, who smiles up at it among sunlit leaves', '56% 50%'),
        ('wildlife-bird-feathers.jpg', 'A ringed hand strokes the head of a blue-and-gold macaw, its blue back feathers lit by the sun', '70% 50%'),
        ('wildlife-bird-wings.jpg', 'A blue-and-gold macaw spreads its wings on the arm of someone in a red embroidered cap, '
         'beaded necklace and striped wrap, against a wall of ivy', '62% 40%'),
        ('wildlife-bird-fence.jpg', 'A blue-and-gold macaw on a wooden fence looks back over its shoulder, its long tail hanging down', '25% 40%'),
        ('wildlife-bird-hand.jpg', 'Someone in a patterned cap and striped sweater reaches over a wooden fence to a blue-and-gold '
         'macaw stepping onto their hand, trees in the sun behind', '100% 50%'),
        ('wildlife-bird-fruit.jpg', 'Two green parrots eat orange fruit on a perch, beside coconut shells of cherries and star fruit', '50% 50%'),
    ]),
    ('reptiles', 'Reptiles', 'Ball Python', [
        ('wildlife-boa-prayer.jpg', 'A snake coiled around the wrist of someone in a white head wrap and white jacket, hands '
         'pressed together in prayer, eyes closed, by a lake among autumn trees', '50% 50%'),
        ('wildlife-boa-hold.jpg', 'Someone in a white head wrap and white hooded jacket, eyes closed, holding a ball python '
         'up by their face, a gold ring on their finger, against autumn trees', '50% 50%'),
    ]),
]


def wildlife_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    photo, alt = WILDLIFE_PHOTO
    src = f'{base}assets/media/{photo}'
    w, h = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', photo)).size

    def wl_video(anchor):
        if anchor not in WILDLIFE_VIDEOS:
            return ''
        f, poster, label = WILDLIFE_VIDEOS[anchor]
        return (f'<figure class="ev-video wl-video"><video class="culcha-video" src="{base}assets/video/{f}" '
                f'poster="{base}assets/media/{poster}" controlsList="nodownload" playsinline preload="none" '
                f'aria-label="{html.escape(label)}" onplay="this.classList.add(\'is-playing\');this.controls=true"></video>'
                f'<button type="button" class="culcha-video-play" aria-label="Play {html.escape(label)}" '
                'onclick="this.previousElementSibling.play()"></button></figure>')
    return (
        '<section id="culcha-wildlife" class="culcha-about culcha-events culcha-wildlife" aria-labelledby="culcha-wildlife-title">'
        f'<div class="ab-hero"><img class="ab-hero-bg" src="{src}" alt="{html.escape(alt)}" fetchpriority="high">'
        f'<div class="ab-hero-text"><p class="ab-kicker">CULCHA</p><h1 id="culcha-wildlife-title">{WILDLIFE_TITLE}</h1>'
        f'<p class="wl-tagline">{WILDLIFE_TEXT}</p></div>'
        '<span class="ab-edge" aria-hidden="true"></span></div>'
        '<div class="ab-rows"><article class="ab-row wl-row" aria-labelledby="wl-name">'
        '<div class="ab-photo wl-intro-video"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
        + wl_video('intro') + '</div>'
        f'<div class="ab-text"><p class="ab-num">Rescue &amp; Sanctuary</p><h2 id="wl-name">{WILDLIFE_NAME}</h2>'
        + ''.join(f'<p>{t}</p>' for t in WILDLIFE_MAKOO) + '</div>'
        '</article>'
        + f'<div class="ac-essay wl-story"><div class="ab-text"><h2 id="wl-story">{WILDLIFE_STORY[0]}</h2></div>'
        + ''.join(f'<p>{t}</p>' for t in WILDLIFE_STORY[1]) + '</div>'
        + ''.join(
            f'<div class="ev-head ab-text wl-head" id="{anchor}"><p class="ab-num">{kicker}</p><h2 id="wl-{anchor}">{head}</h2></div>'
            f'<div class="wl-grid wl-n{len(photos)}" role="group" aria-labelledby="wl-{anchor}">' + ''.join(
                f'<figure class="wl-tile"><img src="{base}assets/media/{f}" alt="{html.escape(a)}" style="object-position:{pos}" '
                f'width="{Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", f)).size[0]}" '
                f'height="{Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", f)).size[1]}" '
                'loading="lazy"></figure>' for f, a, pos in photos) + '</div>' + wl_video(anchor)
            for anchor, kicker, head, photos in WILDLIFE_SECTIONS)
        + f'<div class="ac-feature wl-private"><p class="ac-feature-kicker">{WILDLIFE_PRIVATE[0]}</p>'
          f'<h3>{WILDLIFE_PRIVATE[1]}</h3><p>{WILDLIFE_PRIVATE[2]}</p>'
          f'<div class="wl-follow"><a class="ab-btn" href="{WILDLIFE_FB}" target="_blank" rel="noopener">Follow on Facebook</a>'
          f'<a class="ab-btn" href="{WILDLIFE_IG}" target="_blank" rel="noopener">Follow on Instagram</a></div></div>'
        + '</div></section>')


def make_wildlife(academy_doc):
    """Made like make_events: the processed ACADEMY page with its title, address, description and share image
    changed and its own content taken out; wildlife_html fills it (PAGE_INSERT)."""
    doc = seo_title(academy_doc, WILDLIFE_TITLE).replace('https://culcha.org/academy/', 'https://culcha.org/wildlife/')
    doc = re.sub(r'<section id="culcha-academy".*?</section>', '', doc, count=1, flags=re.S)
    doc = re.sub(r'<meta (?:name|property)="(?:description|og:description|twitter:description)"[^>]*>', '', doc)
    doc = re.sub(r'<section data-culcha-placeholder.*?</section>', '', doc, count=1, flags=re.S)
    d = html.escape(WILDLIFE_DESCRIPTION)
    doc = doc.replace('<meta property="og:title"', f'<meta name="description" content="{d}"><meta property="og:description" '
                      f'content="{d}"><meta name="twitter:description" content="{d}"><meta property="og:title"', 1)
    img = f'https://culcha.org/assets/media/{WILDLIFE_PHOTO[0]}'
    doc = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")[^"]*(")', lambda m: m.group(1) + img + m.group(2), doc)
    doc = re.sub(r'<meta property="og:image:(width|height)" content="\d+">', lambda m: f'<meta property="og:image:{m.group(1)}" content="720">', doc)
    return doc


# CULCHA Space, third section: the panel talk (space-panel.jpg; the guitarist photo is the M.A.C.A hero) beside the space's description, no
# heading; the sound bowl as a small round accent. Replaces the Wix collage inside the section (the section itself
# keeps its place and its gold-red swash, culcha-art.css). The collage's arch-framed SA-RA photo is now the Founder
# photo on Who We Are (scripts/assets/about-founder.jpg).
# Written like the quote above it (lower case, no full stop, the key phrases in italics: culcha-art.css)
SPACE_INTRO = ('comp-lxn4k55r', 'a sanctuary for artists and creatives to <em>immerse themselves</em> in a transformative '
               'experience, <em>reconnecting with their artistic essence</em> and <em>exploring new dimensions of '
               'creativity</em>')


def space_intro(doc, page_dir):
    if page_dir != 'space':
        return doc
    sid, text = SPACE_INTRO
    k = doc.find(f'<section id="{sid}"')
    if k < 0:
        return doc
    end = doc.find('</section>', k)
    a = min(i for i in (doc.find('<div data-testid="responsive-container-content"', k, end),
                        doc.find('<div class="sp-gather"', k, end)) if i >= 0)
    w, h = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'space-panel.jpg')).size
    new = ('<div class="sp-gather"><div class="sp-text"><p>' + text + '</p></div>'
           '<figure class="sp-photos"><img class="sp-main" src="../assets/media/space-panel.jpg" '
           f'alt="A panel of six artists seated before a drum kit and plants in pink and purple light, one speaking into a microphone, as guests gather around to listen" '
           f'width="{w}" height="{h}" loading="lazy">'
           '<img class="sp-bowl" src="../assets/media/Sound_20Bowl_JPG-33d9b8f7cfa6.jpg" alt="A singing bowl on a garden bench" '
           'width="446" height="262" loading="lazy"></figure></div>')
    return doc[:a] + new + doc[end:]


# Volunteer page, the section under the hero: rebuilt in the Who We Are style (culcha-art.css). The Eco-Volunteers card is
# gone (its photo and words are on Who We Are now); Skill-based Volunteers is one photo + text row, its photo (a
# volunteer with her arms spread wide on a lawn) on a stroke of paint, with the Register button (the Google form) under its words.
VOLUNTEER = ('comp-lkqv12ao', 'Skill-based Volunteers',
             'Culcha Foundation is entirely operated by skill-based volunteers. We are looking for willing, qualified '
             'individuals, and the balance of projects allows us to tailor activity to one&#39;s comfortability. Program '
             'and event volunteers are offered first-hand experience of creating CULCHA events &amp; programs.',
             'volunteer-skill.jpg', 'A smiling woman with long braids and white gloves, arms spread wide on a green lawn in town',
             'http://docs.google.com/forms/d/e/1FAIpQLScMkmdn3M-X8UCA-rvkqssRr1r5CJgr5blyKYnVnF2sQxZ8qg/viewform')


def volunteer_section(doc, page_dir):
    if page_dir != 'volunteer':
        return doc
    sid, head, text, photo, alt, form = VOLUNTEER
    k = doc.find(f'<section id="{sid}"')
    if k < 0:
        return doc
    end = doc.find('</section>', k)
    a = min(i for i in (doc.find('<div data-testid="responsive-container-content"', k, end),
                        doc.find('<div class="culcha-about culcha-volunteer"', k, end)) if i >= 0)
    w, h = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', photo)).size
    new = ('<div class="culcha-about culcha-volunteer">'
           '<div class="vo-head"><div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'
           '<h2 id="vo-title">Volunteer</h2></div>'
           '<div class="ab-rows"><article class="ab-row ab-skill" aria-labelledby="vo-skill">'
           '<figure class="ab-photo"><div class="culcha-paint" aria-hidden="true"><i></i></div>'
           f'<img src="../assets/media/{photo}" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy"></figure>'
           f'<div class="ab-text"><h2 id="vo-skill">{head}</h2><p>{text}</p>'
           f'<a class="ab-btn" href="{form}" target="_blank" rel="noreferrer noopener">Register</a></div>'
           '</article></div></div>')
    return doc[:a] + new + doc[end:]


# Exact text replacements in single pages (by page folder); a pair whose old text is gone is skipped.
ASETAN_INTRO = ('Welcome to our virtual showroom! This selection of high-quality images is a celebration where style is '
                'elevated to fine art, intertwining craftsmanship with tradition and body positivity. Each image has been '
                'thoughtfully selected to capture the essence of its location, mood and texture, and the rich storytelling '
                'traditions of CULCHA, resonating globally. Explore with us as we showcase photography and fashion as forms '
                'of cultural expression and empowerment.')
PAGE_TEXT = {
    'space': [('>Book A Consultation</span>', '>Activities</span>'),
              # the last section shows a photo (HEROES) instead of its spa video: drop the video, show the photo
              ('<div class="UeoHYs" tabindex="0" role="button" aria-label="Tropical Spa Play video" aria-pressed="true">',
               '<div class="UeoHYs">')],
    # "Visionary&nbsp;&&nbsp;Fashion" is one unbreakable word, too wide below ~1400px: it broke as "FASHIO / N"
    'sa-ra': [('>Visionary</span></span>&nbsp;&amp;</span>', '>Visionary</span></span> &amp;</span>')],
    'art': [('>E KAABO</span>', '>Art</span>'),  # the intro's title
            # the intro (title + description) under the hero: a photo behind it (dimmed), drifting slowly as the page
            # scrolls (data-culcha-bg-parallax; culcha-art.js and .art-intro-bg in culcha-art.css)
            ('<div id="bgMedia_comp-l5pojuu0" data-motion-part="BG_MEDIA comp-l5pojuu0" class="ROWgFb"></div>',
             '<div id="bgMedia_comp-l5pojuu0" data-motion-part="BG_MEDIA comp-l5pojuu0" class="ROWgFb" data-culcha-bg-parallax>'
             '<img class="art-intro-bg" src="../assets/media/art-intro-staff.jpg" '
             'srcset="../assets/media/art-intro-staff-1000.jpg 1000w, ../assets/media/art-intro-staff.jpg 2000w" sizes="100vw" '
             'alt="" width="2000" height="1123" loading="lazy" decoding="async"></div>'),
            ('ART | CULCHA', 'Art | CULCHA'),  # page title, og:title, twitter:title
            ('A Spiritual process unleasing RAW expression', 'A Spiritual process unleashing RAW expression'),
            ('Welcome to our virtual showroom! Aṣetan, derived from the Yoruba word for "masterpiece", embodies our '
                '"Fashion for Empowerment" initiative, spearheaded by SA-RA, drawing from his rich experience in fashion. '
                'These selection of high quality images are&nbsp;a celebration where style is elevated to fine art, intertwining '
                'craftsmanship with tradition and body positivity. Each image has been thoughtfully selected to capture the '
                'essence of its location, mood, texture, and the rich storytelling traditions of the Motherland, resonating '
                'globally. Explore with us as we showcase fashion as a form of cultural expression and empowerment.',
                ASETAN_INTRO)],
    # ORIJIN: the recording-deal sentence taken out; "their music" then had no one to refer to
    'music': [('Offered a recording deal at just 17, SA-RA chose a different path: advocating for independent artists. '
               'This program aims to distribute their music globally',
               'This program aims to distribute independent artists’ music globally')],
    'video': [('Oju-iTan | CULCHA Foundation', 'Video | CULCHA Foundation')],  # page title, og:title, twitter:title
    'about': [('<title>WE ARE | CULCHA</title>', '<title>Who We Are | CULCHA</title>'),
              ('content="WE ARE | CULCHA"', 'content="Who We Are | CULCHA"')],
}

# Links taken off every page (the element stays, it just no longer links anywhere): addresses starting with these.
UNLINK = ('https://onlyfans.com/',)


def unlink(doc):
    for start in UNLINK:
        doc = re.sub(r'(<a\b[^>]*?) href="' + re.escape(start) + r'[^"]*"([^>]*>)',
                     lambda m: re.sub(r' (?:target|rel)="[^"]*"', '', m.group(1) + m.group(2)), doc)
    return doc


# Text changed inside one element only, by page folder and element id: (old, new), first match inside the element.
ELEMENT_TEXT = {}


def element_text(doc, page_dir):
    for cid, (old, new) in ELEMENT_TEXT.get(page_dir, {}).items():
        i = doc.find(f'id="{cid}"')
        j = doc.find('</div>', i) if i >= 0 else -1
        k = doc.find(old, i, j) if j >= 0 else -1
        if k >= 0:
            doc = doc[:k] + new + doc[k + len(old):]
    return doc


# Pages that load the painted design elements (culcha-art.css).
ART_PAGES = ('', 'art', 'space', 'video', 'about', 'festival', 'music', 'eznira', 'ove', 'asha', 'podcast', 'volunteer', 'donate', 'events', 'academy', 'wildlife')
# Brush strokes paint themselves in (culcha-art.css/js). This runs first thing in <head> so the strokes start
# unpainted instead of flashing; without culcha-art.js (or with reduced motion) they simply stay painted.
# Every page: words and headlines fade in as they come into view (culcha-header.css/js). This runs first thing in
# <head> so they start hidden instead of flashing; without culcha-header.js (or with reduced motion) they just show.
FADE_HEAD = ('<script data-culcha-fade>(function(d){if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)return;'
             'd.classList.add("cf-js");setTimeout(function(){if(!window.culchaFade)d.classList.remove("cf-js")},3000)})'
             '(document.documentElement)</script>')
DRAW_HEAD = ('<script data-culcha-draw>(function(d){if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)return;'
             'd.classList.add("cd-js");setTimeout(function(){if(!window.culchaDraw)d.classList.remove("cd-js")},3000)})'
             '(document.documentElement)</script>')

# Homepage loading screen: the gold medallion on black, which slides up to reveal the page once it has
# loaded (shown at least LOADER_MIN ms, never longer than 5 s; a fade instead for reduced motion; hidden without JS).
LOADER_MIN = 1400
LOADER_HEAD = ('<style data-culcha-loader>'
               '#culcha-loader{position:fixed;inset:0;z-index:2147483000;background:#000;display:grid;place-items:center;'
               'transition:transform .9s cubic-bezier(.76,0,.24,1)}'
               '#culcha-loader img{width:min(60vw,340px);height:auto;animation:cl-in 1s ease-out both,cl-glow 2.6s ease-in-out 1s infinite}'
               '#culcha-loader.cl-up{transform:translateY(-100%)}'
               'html.cl-lock,html.cl-lock body{overflow:hidden}'
               '@keyframes cl-in{from{opacity:0;transform:scale(.9)}to{opacity:1;transform:none}}'
               '@keyframes cl-glow{50%{filter:drop-shadow(0 0 22px rgba(242,193,78,.45))}}'
               '@media (prefers-reduced-motion:reduce){#culcha-loader{transition:opacity .6s}#culcha-loader.cl-up{transform:none;opacity:0}'
               '#culcha-loader img{animation:none}}'
               '</style><noscript><style>#culcha-loader{display:none}</style></noscript>'
               '<script>document.documentElement.classList.add("cl-lock")</script>')
LOADER_BODY = ('<div id="culcha-loader" aria-hidden="true"><img src="{base}assets/media/culcha-medallion-900.webp" alt="" '
               'width="900" height="877" fetchpriority="high"></div>'
               '<script>(function(){var l=document.getElementById("culcha-loader"),d=document.documentElement,t=Date.now(),done=0;'
               'function go(){if(done)return;done=1;setTimeout(function(){l.classList.add("cl-up");d.classList.remove("cl-lock");'
               'setTimeout(function(){l.parentNode&&l.parentNode.removeChild(l)},1000)},Math.max(0,' + str(LOADER_MIN) + '-(Date.now()-t)))}'
               'if(document.readyState==="complete")go();else addEventListener("load",go);setTimeout(go,5000)})()</script>')

# Layers added at the back of a section (inside its bgLayers), by page folder and section id;
# styled in culcha-art.css. {base} is the path from the page to the site root.
PAGE_LAYERS = {
    # "Shaping CULCHA", the first section after the homepage hero: red / purple / blue brush strokes
    # in place of its background photo.
    '': {'comp-l352k1uz': '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'},
    # Music page: the same strokes behind the ORIJIN text (white text that sat on a white paper texture)
    'music': {'comp-lpasxmfo': '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'},
    # EZNIRA player section: red / purple / blue paint on the clouds, behind the player card.
    'eznira': {'comp-lh9d1fv3': '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'},
    'ove': {'comp-l1gylxoo': '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'},
    'asha': {'comp-l1gylxoo': '<div class="culcha-paint" aria-hidden="true"><i></i><i></i><i></i></div>'},
}

# Theme classes put on Wix elements, by page folder and element id (styled in culcha-art.css, drawn in by culcha-art.js):
# culcha-uline = a brush underline under a title (culcha-uline-left: under a left-aligned one); culcha-swash = a paint
# swash behind a section's photos. Each element's colours are set by its id in culcha-art.css.
PAGE_CLASSES = {
    'art': {
        'comp-l5poqz0q': 'culcha-uline',                    # Art (the intro's title, E KAABO on Wix)
    },
}


THEME_CLASSES = ('culcha-uline', 'culcha-uline-left', 'culcha-swash')


def add_classes(doc, page_dir):
    # drop the theme classes first, so an element taken out of PAGE_CLASSES loses them on the next run
    doc = re.sub(r'(?<= class=")[^"]*\bculcha-(?:uline|swash)\b[^"]*(?=")',
                 lambda m: ' '.join(c for c in m.group(0).split() if c not in THEME_CLASSES), doc)
    for cid, cls in PAGE_CLASSES.get(page_dir, {}).items():
        def put(m):
            have = m.group(2).split()
            return m.group(1) + ' '.join(have + [c for c in cls.split() if c not in have]) + '"'
        doc = re.sub(r'(<[a-z-]+ id="' + re.escape(cid) + r'"[^>]*? class=")([^"]*)"', put, doc, count=1)
    return doc


# Downloaded asset folders, named after Wix's CDN hosts -> neutral names.
HOST_DIRS = {
    'static.wixstatic.com': 'media',
    'video.wixstatic.com': 'video',
    'music.wixstatic.com': 'audio',
    'static.parastorage.com': 'static',
    'siteassets.parastorage.com': 'site',
}
WIX_URL = re.compile(r'(?:https?:)?//[a-z0-9.-]*(?:wix|parastorage)[a-z0-9.-]*\.(?:com|net)[^"\'\s)<>]*', re.I)

TOP_LI = 'Onlmt7 GrMktH WIf5uD wixui-vertical-menu__item'
HAS_SUB = 'Hp2waC'
SUB_LI = 'Onlmt7 GrMktH jieHoL wixui-vertical-menu__item'
SELECTED, EXPANDED = 'jqR3kU', 'rErQ82'
LABEL_A = 'G7GdaI wixui-vertical-menu__item-label'


def page_href(page_dir, target):
    """Relative link from page_dir (e.g. 'music' or '') to target page folder."""
    rel = os.path.relpath(target or '.', page_dir or '.')
    return './' if rel == '.' else rel + '/'   # folder links, no "index.html"


def rebuild_menu(doc, page_dir):
    m = re.search(r'[a-z]+ui-vertical-menu', doc)
    if not m:
        return doc, False
    start = m.start()
    s = doc.rfind('<nav', 0, start)
    e = doc.find('</nav>', start) + len('</nav>')
    nav_raw = doc[s:e]
    nav = bs4.BeautifulSoup(nav_raw, 'html.parser').nav
    nav_id = nav.get('id')
    ul_class = ' '.join(nav.ul.get('class', []))
    sub_ul_class = ' '.join(nav.ul.find('ul').get('class', [])) if nav.ul.find('ul') else 'tFexI9 wixui-vertical-menu__submenu'
    # Raw chevron markup (bs4 would lowercase the SVG's viewBox).
    arrow = re.search(r'<div class="[^"]*ui-vertical-menu__arrow">.*?</div>', nav_raw, re.S).group(0)

    current = os.path.normpath(page_dir or '.')
    is_cur = lambda target: target is not None and os.path.normpath(target or '.') == current

    def link(target, label, testid, cls, extra=''):
        aria = ' aria-current="page"' if is_cur(target) else ''
        return (f'<li data-testid="{testid}" class="{cls}"{aria}><div data-testid="itemWrapper" class="keDKhi">'
                f'<span data-testid="linkWrapper" class="j945c8"><a data-testid="linkElement"{extra} '
                f'href="{html.escape(page_href(page_dir, target))}" target="_self" class="{LABEL_A}">{html.escape(label)}</a></span>')

    out = []
    for i, (target, label, subs) in enumerate(MENU):
        tid = f'{nav_id}-{i}'
        if not subs:
            cls = TOP_LI + (' ' + SELECTED if is_cur(target) else '')
            out.append(link(target, label, tid, cls) + '</div></li>')
            continue
        child_current = any(is_cur(t) for t, _ in subs)
        cls = TOP_LI + ' ' + HAS_SUB
        if is_cur(target) or child_current:
            cls += ' ' + SELECTED
        if child_current:  # Wix opens the group that holds the current page
            cls += ' ' + EXPANDED
        folder = target is None
        head = link(subs[0][0] if folder else target, label, tid, cls, ' data-menu-folder="1"' if folder else '')
        head += (f'<button aria-expanded="{str(child_current).lower()}" aria-haspopup="true" aria-label="{html.escape(label)}" '
                 f'class="NUCS6n" data-testid="expandablemenu-toggle">{arrow}</button></div>')
        kids = ''.join(
            link(t, l, f'{tid}-{j}', SUB_LI + (' ' + SELECTED if is_cur(t) else '')) + '</div></li>'
            for j, (t, l) in enumerate(subs))
        out.append(head + f'<ul class="{sub_ul_class}">{kids}</ul></li>')

    new_nav = nav_raw[:nav_raw.index('>') + 1] + f'<ul class="{ul_class}" data-culcha-menu="1">' + ''.join(out) + '</ul></nav>'
    if new_nav == nav_raw:
        return doc, False
    return doc[:s] + new_nav + doc[e:], True


def footer_href(page_dir, target):
    if re.match(r'[a-z]+:', target):
        return target
    folder, _, anchor = target.partition('#')
    return page_href(page_dir, folder) + ('#' + anchor if anchor else '')


def footer_html(page_dir):
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    a = lambda text, t, cls='': (f'<a href="{html.escape(footer_href(page_dir, t))}"{cls}>{html.escape(text)}</a>'
                                 if t else html.escape(text))
    cols = []
    for head, target, lines in FOOTER:
        if lines == 'social':
            body = '<ul class="cf-social">' + ''.join(
                f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener" aria-label="{n}">'
                f'<img src="{base}{img}" alt="{n}" width="30" height="30" loading="lazy"></a></li>'
                for n, u, img in FOOTER_SOCIAL) + '</ul>'
        else:
            body = '<p>' + '<br>'.join(a(t, u) for t, u in lines) + '</p>'
        gold = ' cf-gold' if head == 'DONATE' else ''
        cols.append(f'<div class="cf-col{gold}"><h2 class="cf-h">{a(head, target)}</h2>{body}</div>')
    return (f'<div class="culcha-footer"><a class="cf-logo" href="{page_href(page_dir, "")}">'
            f'<img src="{base}{FOOTER_LOGO}" alt="Music Art &amp; Culture Foundation" width="160" height="160" loading="lazy"></a>'
            f'<div class="cf-cols">{"".join(cols)}</div>'
            f'<p class="cf-copy">© Copyright CULCHA Foundation {COPYRIGHT_YEAR}</p></div>')


def rebuild_footer(doc, page_dir):
    """Put our footer inside the Wix footer's section (replacing an earlier run's); CSS hides Wix's items."""
    doc = re.sub(r'<div class="culcha-footer">.*?<p class="cf-copy">[^<]*</p></div>', '', doc, flags=re.S)
    m = re.search(r'<section id="comp-[\w]+_r_comp-l1gy3uxk"[^>]*>', doc)
    if not m:
        return doc
    depth, pos = 1, m.end()
    pat = re.compile(r'<(/?)section\b[^>]*>')
    while depth:
        t = pat.search(doc, pos)
        depth += -1 if t.group(1) else 1
        pos = t.end()
    end = pos - len('</section>')
    return doc[:end] + footer_html(page_dir) + doc[end:]


def placeholder_section(label, page_dir):
    home = page_href(page_dir, '')
    text = 'margin:0;max-width:560px;width:100%;white-space:normal;overflow-wrap:break-word;color:#333;font-size:18px;line-height:1.6'
    return (
        '<section data-culcha-placeholder="1" style="box-sizing:border-box;width:100%;min-height:70vh;display:flex;'
        'flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:28px;'
        'padding:140px 24px;background:#fff">'
        f'<h1 class="font_2" style="margin:0;white-space:normal">{html.escape(label)}</h1>'
        f'<p class="font_8" style="{text}">{html.escape(PLACEHOLDER_TEXT)}</p>'
        f'<a href="{home}" class="font_8" style="display:inline-block;padding:12px 32px;border:1px solid #333;'
        'border-radius:999px;text-decoration:none;color:#333;font-size:16px;white-space:nowrap">Back to home</a></section>')


def make_placeholder(doc, page_dir):
    """Turn Wix's 403 page into a CULCHA page: template header/menu/footer + a short message."""
    label = PLACEHOLDERS.get(page_dir)
    if not label:
        return doc
    if 'data-culcha-placeholder' in doc:  # already converted: refresh the message block only
        return re.sub(r'<section data-culcha-placeholder.*?</section>', lambda m: placeholder_section(label, page_dir), doc, flags=re.S)
    if '403' not in doc[:doc.find('</title>')]:
        return doc
    tpl_path = os.path.join(SITE, PLACEHOLDER_TEMPLATE, 'index.html')
    tpl = open(tpl_path, encoding='utf-8').read()  # same folder depth, so relative links still work
    tpl_title = re.search(r'<title>(.*?)</title>', tpl, re.S).group(1)
    tpl = tpl.replace(tpl_title, html.escape(f'{label} | CULCHA'))
    tpl = re.sub(r'<meta (?:name|property)="(?:description|og:description|twitter:description)"[^>]*>', '', tpl)
    s = tpl.find('<main'); e = tpl.find('</main>') + len('</main>')
    main_open = tpl[s:tpl.index('>', s) + 1]
    return tpl[:s] + main_open + placeholder_section(label, page_dir) + '</main>' + tpl[e:]


def set_hero(doc, page_dir):
    for hero in HEROES:
        if hero['page'] != page_dir:
            continue
        m = re.search(r'<div[^>]*id="bgMedia_' + re.escape(hero['section']) + r'"', doc)
        if not m:
            continue
        img = re.compile(r'<img\b[^>]*>').search(doc, m.end())
        # a background video box: drop the video and show its poster's place, which takes the photo
        lead = doc[m.end():img.start()]
        if '<video' in lead or 'opacity: 0;' in lead:
            lead = re.sub(r'<video\b[^>]*>.*?</video>', '', lead, flags=re.S).replace('opacity: 0;', 'opacity: 1;')
            doc = doc[:m.end()] + lead + doc[img.start():]
            img = re.compile(r'<img\b[^>]*>').search(doc, m.end())
        name, widths = hero['image'], hero['widths']
        base = '../' * len(page_dir.split('/')) if page_dir else ''
        srcset = ', '.join(f'{base}assets/media/{name}-{w}.jpg {w}w' for w in widths)
        first = hero is next(h for h in HEROES if h['page'] == page_dir) and not hero.get('lazy')
        tag = (f'<img src="{base}assets/media/{name}-{widths[len(widths) // 2]}.jpg" srcset="{srcset}" sizes="100vw" '
               f'alt="{html.escape(hero["alt"])}"' + (' fetchpriority="high"' if first else ' loading="lazy"')
               + ' data-culcha-hero="1" '
               f'style="display:block;width:100%;height:100%;object-fit:cover;object-position:{hero["focus"]};'
               + (f'--focus-phone:{hero["focus_phone"]};' if hero.get('focus_phone') else '')
               + (f'filter:brightness({hero["shade"]});' if hero.get('shade') else '') + '">')
        doc = doc[:img.start()] + tag + doc[img.end():]
    return doc


def set_images(doc, page_dir):
    """Swap the photo in each PAGE_IMAGES element: its first <img> (our own, from an earlier run, too)."""
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    for cid, (path, alt, *fit) in PAGE_IMAGES.get(page_dir, {}).items():
        m = re.search(r'<div id="' + re.escape(cid) + r'"', doc)
        if not m:
            continue
        img = re.compile(r'<img\b[^>]*>').search(doc, m.end())
        tag = (f'<img src="{base}assets/{path}" alt="{html.escape(alt)}" loading="lazy" data-culcha-img="1" '
               f'style="object-fit: {fit[0] if fit else "cover"}; object-position: 50% 50%; width: 100%; height: 100%;">')
        doc = doc[:img.start()] + tag + doc[img.end():]
    return doc


# Pages whose titles fade in letter by letter and text word by word (and the video titles in the Video page's list) (culcha-header.js, styles in culcha-header.css);
# every other page keeps the site-wide fade of whole headings and paragraphs. The page is marked on its <html> tag.
LETTER_FADE_PAGES = ('art', 'music', 'video', 'podcast', 'about', 'festival', 'events', 'academy', 'wildlife')


def letter_fade(doc, page_dir):
    doc = re.sub(r'(<html\b[^>]*?) data-letter-fade(?=[\s>])', r'\1', doc, count=1)
    if page_dir in LETTER_FADE_PAGES:
        doc = re.sub(r'<html\b', '<html data-letter-fade', doc, count=1)
    return doc


def insert_sections(doc, page_dir):
    for before, build in PAGE_INSERT.get(page_dir, []):
        section = build(page_dir)
        sid = re.search(r'id="([^"]+)"', section).group(1)
        doc = remove_elements(doc, {sid: ''}, exact=True)
        if before == ':start':
            m = re.search(r'<(?:div|main) id="PAGE_SECTIONS[^"]*"[^>]*>', doc)
            if m:
                doc = doc[:m.end()] + section + doc[m.end():]
            continue
        if before.startswith('after:'):
            m = re.search(r'<section id="' + re.escape(before[6:]) + r'".*?</section>', doc, flags=re.S)
            if m:
                doc = doc[:m.end()] + section + doc[m.end():]
            continue
        m = re.search(r'<section id="' + re.escape(before) + r'"', doc)
        if m:
            doc = doc[:m.start()] + section + doc[m.start():]
    return doc


def real_jpeg(src, page_dir):
    """Some downloaded '.jpg' files are really AVIF, which <img> shows but a video poster does not:
    give such a file a real JPEG copy (<name>-poster.jpg) and return its path."""
    rel = src.split('?')[0]
    path = os.path.normpath(os.path.join(SITE, page_dir, rel))
    if not rel.endswith('-poster.jpg') and os.path.exists(path):
        with open(path, 'rb') as f:
            head = f.read(12)
        if head[:3] != b'\xff\xd8\xff':
            out = path.rsplit('.', 1)[0] + '-poster.jpg'
            if not os.path.exists(out):
                Image.open(path).convert('RGB').save(out, quality=86, optimize=True)
            return rel.rsplit('.', 1)[0] + '-poster.jpg'
    return rel


def native_videos(doc, page_dir):
    """Wix's video player only works with Wix's scripts. Swap each one's insides for a plain
    <video controls> with the same video file and poster image (styled in culcha-header.css)."""
    out, pos = [], 0
    for m in re.finditer(r'<div id="([^"]+)" class="VideoPlayer[^"]*cului-video-player"[^>]*>', doc):
        if m.start() < pos:
            continue
        depth, end = 0, None
        for t in re.compile(r'<(/?)div\b[^>]*>').finditer(doc, m.start()):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                end = t.end()
                break
        inner = doc[m.end():end - len('</div>')]
        src = re.search(r'<video\b[^>]*\bsrc="([^"]+)"', inner)
        if not src:
            continue
        # the poster: the player's preview image, or (re-run) the poster already set
        poster = re.search(r'<img\b[^>]*\bsrc="([^"]+)"', inner) or re.search(r'\bposter="([^"]+)"', inner)
        if poster:
            poster = real_jpeg(poster.group(1), page_dir)
        title = re.search(r'<img\b[^>]*\balt="([^"]*)"', inner) or re.search(r'aria-label="([^"]*)"', inner)
        label = title.group(1) if title and 'Your Video Title' not in title.group(1) else 'Video'
        # the browser's controls appear once it plays; before that only our play button shows
        video = (f'<video class="culcha-video" src="{src.group(1)}" preload="none" playsinline'
                 + (f' poster="{poster}"' if poster else '') + f' aria-label="{label}"'
                 ' onplay="this.classList.add(\'is-playing\');this.controls=true"></video>'
                 '<button type="button" class="culcha-video-play" aria-label="Play video"'
                 ' onclick="this.previousElementSibling.play()"></button>')
        out.append(doc[pos:m.end()] + video + '</div>')
        pos = end
    return ''.join(out) + doc[pos:]


def remove_elements(doc, ids=REMOVE_ELEMENTS, exact=False):
    """Cut out each element whose id ends with (or, exact, equals) one of ids,
    matching its closing tag by counting nested tags."""
    for suffix in ids:
        while True:
            m = re.search(r'<(\w+)[^>]*\bid="' + ('' if exact else '[^"]*') + re.escape(suffix) + r'"[^>]*>', doc)
            if not m:
                break
            tag, depth, pos = m.group(1), 1, m.end()
            pattern = re.compile(r'<(/?)' + tag + r'\b[^>]*?(/?)>')
            while depth:
                t = pattern.search(doc, pos)
                if not t:
                    raise ValueError(f'unbalanced <{tag}> while removing {suffix}')
                if t.group(1):
                    depth -= 1
                elif not t.group(2):
                    depth += 1
                pos = t.end()
            doc = doc[:m.start()] + doc[pos:]
    return doc


def add_layers(doc, page_dir):
    """Insert PAGE_LAYERS at the back of their sections (first thing inside bgLayers). A layer added
    by an earlier run (any <div class="culcha-..."> in that spot) is replaced, or removed if the
    section no longer has one, so changing PAGE_LAYERS and re-running updates the pages."""
    base = '../' * len(page_dir.split('/')) if page_dir else ''
    layers = PAGE_LAYERS.get(page_dir, {})
    for m in reversed(list(re.finditer(r'<div id="bgLayers_([\w-]+)"[^>]*>', doc))):
        start = m.end()
        if doc.startswith('<div class="culcha-', start):
            depth, pos = 0, start
            for t in re.finditer(r'<(/?)div\b[^>]*>', doc[start:]):
                depth += -1 if t.group(1) else 1
                if depth == 0:
                    pos = start + t.end()
                    break
            doc = doc[:start] + doc[pos:]
        if m.group(1) in layers:
            doc = doc[:start] + layers[m.group(1)].replace('{base}', base) + doc[start:]
    return doc


def file_version(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:10]


def stamp_versions(text, versions):
    """Add ?v=<content hash> to references of our own assets, so browsers fetch a new copy as soon
    as the file changes (nginx lets browsers cache /assets/ for 30 days)."""
    def repl(m):
        return m.group(1) + '?v=' + versions[m.group(2)]
    names = '|'.join(re.escape(n) for n in sorted(versions, key=len, reverse=True))
    return re.sub(r'((?<![\w.-])(?:\.\./)*(?:assets/)?(' + names + r'))(?:\?v=[0-9a-f]+)?', repl, text)


def case_like(word, repl):
    return repl.upper() if word.isupper() else repl.capitalize() if word[0].isupper() else repl


def rename_token(text):
    """wix -> cul, keeping case (wixui -> cului, Wix -> Cul, WIX_ADS -> CUL_ADS)."""
    return re.sub(r'wix', lambda m: case_like(m.group(0), 'cul'), text, flags=re.I)


def outside_data_uris(text, fn):
    """Apply fn to text but leave data: URIs (base64 could contain 'wix' by chance) untouched."""
    parts = re.split(r'(data:[^"\'\s)]+)', text)
    return ''.join(p if i % 2 else fn(p) for i, p in enumerate(parts))


def move_asset_folders():
    assets = os.path.join(SITE, 'assets')
    for old, new in HOST_DIRS.items():
        src = os.path.join(assets, old)
        if not os.path.isdir(src):
            continue
        dst = os.path.join(assets, new)
        os.makedirs(dst, exist_ok=True)
        for name in os.listdir(src):
            shutil.move(os.path.join(src, name), os.path.join(dst, name))
        os.rmdir(src)
    for root, _, files in os.walk(assets):
        for name in files:
            if re.search('wix', name, re.I):
                os.replace(os.path.join(root, name), os.path.join(root, rename_token(name)))


def make_favicon():
    out = os.path.join(SITE, 'assets', 'favicon.png')
    media = os.path.join(SITE, 'assets', 'media')
    if not os.path.isdir(media):
        return
    logos = [os.path.join(media, f) for f in os.listdir(media) if f.startswith(FAVICON_SOURCE)]
    if not logos:
        return
    src = max(logos, key=os.path.getsize)
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return
    img = Image.open(src).convert('RGBA')
    img = img.crop(img.getbbox() or (0, 0, *img.size))
    side = max(img.size)
    square = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    square.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    square.resize((192, 192), Image.LANCZOS).save(out)
    square.resize((32, 32), Image.LANCZOS).save(os.path.join(SITE, 'assets', 'favicon-32.png'))


def local_video(url):
    """A remote Wix video we keep a compressed copy of in assets/video/<id>.mp4."""
    m = re.search(r'/video/([0-9a-f]+_[0-9a-f]+)/', url)
    if m and os.path.exists(os.path.join(SITE, 'assets', 'video', m.group(1) + '.mp4')):
        return f'assets/video/{m.group(1)}.mp4'
    return None


# Tablets. Wix's phone layout ended at 750px, and its 751-1000px tablet layout was never
# finished (overlapping text, white on white). The phone layout now runs to 1000px, and a
# portrait tablet lays the page out 540px wide and scales it up (TABLET_HEAD), so it looks
# like a large phone. Landscape tablets (wider than 1000px) get the desktop layout.
def tablet_breakpoints(text):
    text = re.sub(r'max-width:\s*750px', lambda m: m.group(0).replace('750', '1000'), text)
    text = re.sub(r'min-width:\s*751px', lambda m: m.group(0).replace('751', '1001'), text)
    return re.sub(r'(only screen and \(min-width:\s*)750px', r'\g<1>1001px', text)


TABLET_HEAD = ('<script data-culcha-tablet>(function(){var m=document.getElementById("culDesktopViewport");'
               'if(!m)return;function f(){var a=screen.width,b=screen.height,s=Math.min(a,b),'
               'l=matchMedia("(orientation: landscape)").matches?Math.max(a,b):s;'
               'm.setAttribute("content",s>=600&&l<=1000?"width=540":"width=device-width, initial-scale=1")}'
               'f();addEventListener("orientationchange",f);addEventListener("resize",f)})()</script>')


def clean_text_asset(text):
    """CSS/JS: neutral folder names, no source maps or Wix URLs, renamed identifiers."""
    for old, new in HOST_DIRS.items():
        text = re.sub(r'(?<!//)(?<![\w.-])' + re.escape(old) + '/', new + '/', text)
    text = re.sub(r'/\*# sourceMappingURL=[^*]*\*/', '', text)
    text = re.sub(r'url\((["\']?)' + WIX_URL.pattern + r'\1\)', 'url(data:,)', text, flags=re.I)  # fonts Wix 404s too
    text = WIX_URL.sub('', text)
    return outside_data_uris(text, rename_token)


def swap_logo(doc):
    """Old Wix logo files -> the medallion, shown whole (contain) rather than cropped to the old logo's box."""
    for old, new in LOGO_SWAP.items():
        doc = re.sub(r'(<img\b[^>]*?src="[^"]*?)assets/media/' + re.escape(old) + r'([^>]*>)',
                     lambda m: (m.group(1) + 'assets/media/' + new + m.group(2)).replace('object-fit: cover', 'object-fit: contain'),
                     doc)
        doc = doc.replace('assets/media/' + old, 'assets/media/' + new)
    return doc


def clean_page(doc, page_dir):
    rel = lambda p: os.path.relpath(p, page_dir or '.')
    for old, new in HOST_DIRS.items():
        doc = re.sub(r'(?<!//)(?<![\w.-])' + re.escape(old) + '/', new + '/', doc)
    # Wix-only head tags.
    doc = re.sub(r'<meta [^>]*(?:name="generator"|http-equiv="X-Wix-)[^>]*>\s*', '', doc)
    doc = re.sub(r'<link [^>]*rel="(?:icon|shortcut icon|apple-touch-icon|mask-icon)"[^>]*>\s*', '', doc)
    doc = re.sub(r'<link [^>]*(?:blog-feed\.xml|rel="alternate" type="application/rss)[^>]*>\s*', '', doc)
    icons = (f'<link rel="icon" type="image/png" sizes="32x32" href="{rel("assets/favicon-32.png")}">'
             f'<link rel="icon" type="image/png" sizes="192x192" href="{rel("assets/favicon.png")}">'
             f'<link rel="apple-touch-icon" href="{rel("assets/favicon.png")}">')
    if 'assets/favicon.png' not in doc:
        doc = doc.replace('</head>', icons + '</head>', 1)
    # Canonical and share links: culcha.org instead of the Wix address; share images need absolute URLs.
    url = SITE_URL + ('/' + page_dir + '/' if page_dir else '/')
    doc = re.sub(r'(<link rel="canonical" href=")[^"]*', r'\g<1>' + url, doc)
    doc = re.sub(r'(<meta property="og:url" content=")[^"]*', r'\g<1>' + url, doc)
    doc = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")(?!https?:)([^"]*)',
                 lambda m: m.group(1) + SITE_URL + '/' + os.path.normpath(os.path.join(page_dir, m.group(2))), doc)
    doc = re.sub(r'<!--(?!\[if).*?-->', '', doc, flags=re.S)  # Wix build comments
    # Page links point at folders, without "index.html": "../music/index.html" -> "../music/".
    doc = re.sub(r'(href=")((?:\.\./|[\w-]+/)*)index\.html(?=["#?])',
                 lambda m: m.group(1) + (m.group(2) or './'), doc)
    # Wix's links labelled Info@Culcha.org mailed Tribe@Culcha.org: Info@Culcha.org is the right address.
    doc = doc.replace('mailto:Tribe@Culcha.org', 'mailto:Info@Culcha.org')
    # The foundation's Instagram is now instagram.com/culchasociety (Wix's social bar still had the old account).
    doc = doc.replace('http://www.instagram.com/musicartculture', 'https://www.instagram.com/culchasociety')
    # Likewise the foundation's Facebook: the share link the owner gave, in place of facebook.com/TheMACFoundation.
    doc = doc.replace('http://www.facebook.com/TheMACFoundation', 'https://www.facebook.com/share/1HnvgZaJAB/')
    # SoundCloud is no longer in the footer: take it out of Wix's old social bars too.
    doc = re.sub(r'<li[^>]*><a[^>]*href="https://soundcloud\.com/MorGlobal".*?</li>', '', doc)
    # Links to pages' old addresses -> their new ones (PAGE_MOVES).
    for old, new in PAGE_MOVES.items():
        doc = re.sub(r'(href="(?:\.\./)*)' + old + '/', r'\g<1>' + new + '/', doc)
    # Videos still on Wix's servers -> local compressed copies.
    doc = WIX_URL.sub(lambda m: rel(local_video(m.group(0))) if local_video(m.group(0)) else m.group(0), doc)
    doc = re.sub(r'(<style[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + clean_text_asset(m.group(2)) + m.group(3), doc, flags=re.S)
    leftovers = sorted(set(WIX_URL.findall(doc)))
    for u in leftovers:
        print(f'  note: {page_dir or "home"} still references {u[:100]}')
    doc = re.sub(r'\n\s*\n+', '\n', doc)
    return outside_data_uris(doc, rename_token)


def div_inner(doc, cid, new):
    """Replace everything inside <div id="cid">...</div>."""
    m = re.search(r'<div id="' + re.escape(cid) + r'"[^>]*>', doc)
    if not m:
        return doc
    depth, pos = 1, m.end()
    pat = re.compile(r'<(/?)div\b[^>]*>')
    while depth:
        t = pat.search(doc, pos)
        depth += -1 if t.group(1) else 1
        pos = t.end()
    return doc[:m.end()] + new + doc[pos - len('</div>'):]


def make_asha(ove_doc):
    """The ASHA page has no Wix original: it is the (processed) Chris Ove page with ASHA's name and photo in the
    hero, no social links yet, and "Stay Tuned.." for her bio and music (PLAYER_SOON, bios.json). The rest
    (hero photo, bio, player card, paint) is filled in by the normal page steps for 'asha'."""
    doc = ove_doc
    doc = seo_title(doc, 'ASHA')   # (the Chris Ove page's title, with the site name: see seo_title)
    doc = doc.replace('https://culcha.org/ove/', 'https://culcha.org/asha/')
    doc = re.sub(r'(<meta property="og:image" content=")[^"]*(")', r'\1https://culcha.org/assets/media/asha-hero.jpg\2', doc)
    doc = re.sub(r'<meta property="og:image:(width|height)" content="\d+">',
                 lambda m: f'<meta property="og:image:{m.group(1)}" content="{1920 if m.group(1) == "width" else 1120}">', doc)
    # hero: her name as text in place of the O / V / E letter images
    doc = div_inner(doc, 'comp-l1gylxjp1', '<h1 class="culcha-hero-name">ASHA</h1>')
    # no social links yet: keep the bar (the Bio button hangs from it), empty
    doc = re.sub(r'<ul class="tDHQQD" aria-label="Social Bar">.*?</ul>', '', doc, count=1, flags=re.S)
    # Chris Ove's videos are his own (ARTIST_VIDEOS)
    doc = remove_elements(doc, {'culcha-avids': ''}, exact=True)
    return doc


def main():
    changed = 0
    os.makedirs(os.path.join(SITE, 'assets'), exist_ok=True)
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'culcha-menu.js'),
                    os.path.join(SITE, 'assets', 'culcha-menu.js'))
    manifest = os.path.join(SITE, 'manifest.json')  # crawl log listing the old Wix addresses
    if os.path.exists(manifest):
        os.remove(manifest)
    move_asset_folders()
    # Pages with a new address (PAGE_MOVES): a fresh clone brings the old folder back.
    for old, new in PAGE_MOVES.items():
        if os.path.isdir(os.path.join(SITE, old)):
            shutil.rmtree(os.path.join(SITE, new), ignore_errors=True)
            os.rename(os.path.join(SITE, old), os.path.join(SITE, new))
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ('culcha-art.css', 'culcha-art.js', 'culcha-header.css', 'culcha-header.js'):
        shutil.copyfile(os.path.join(here, name), os.path.join(SITE, 'assets', name))
    os.makedirs(os.path.join(SITE, 'assets', 'art'), exist_ok=True)
    for name in os.listdir(os.path.join(here, 'art')):
        if name.endswith('.svg'):
            shutil.copyfile(os.path.join(here, 'art', name), os.path.join(SITE, 'assets', 'art', name))
    # Our own photos (section backgrounds, Vision hero): scripts/assets -> assets/media.
    photo_src = os.path.join(here, 'assets')
    photos = sorted(n for n in os.listdir(photo_src) if n.endswith(('.jpg', '.png', '.webp')))
    for name in photos:
        shutil.copyfile(os.path.join(photo_src, name), os.path.join(SITE, 'assets', 'media', name))
    make_favicon()  # from the logo copied just above
    # Album audio and covers for the artist pages' players: scripts/assets/audio -> assets/audio.
    audio_src = os.path.join(photo_src, 'audio')
    os.makedirs(os.path.join(SITE, 'assets', 'audio'), exist_ok=True)
    audio = sorted(n for n in os.listdir(audio_src) if n.endswith(('.mp3', '.jpg', '.webp')))
    for name in audio:
        dst = os.path.join(SITE, 'assets', 'audio', name)
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(os.path.join(audio_src, name)):
            shutil.copyfile(os.path.join(audio_src, name), dst)
    # Videos for the Video page: scripts/assets/video -> assets/video.
    video_src = os.path.join(photo_src, 'video')
    videos = sorted(n for n in os.listdir(video_src) if n.endswith('.mp4'))
    os.makedirs(os.path.join(SITE, 'assets', 'video'), exist_ok=True)
    for name in videos:
        dst = os.path.join(SITE, 'assets', 'video', name)
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(os.path.join(video_src, name)):
            shutil.copyfile(os.path.join(video_src, name), dst)
    for root, _, files in os.walk(os.path.join(SITE, 'assets')):
        for name in files:
            if name.endswith(('.css', '.js')):
                path = os.path.join(root, name)
                text = open(path, encoding='utf-8', errors='surrogateescape').read()
                new = clean_text_asset(text)
                if name.endswith('.css'):
                    new = tablet_breakpoints(new)
                if new != text:
                    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(new)
                    changed += 1
    # Cache-busting: art SVGs inside culcha-art.css, then our own files inside the pages.
    assets = os.path.join(SITE, 'assets')
    art = {f'art/{n}': file_version(os.path.join(assets, 'art', n))
           for n in os.listdir(os.path.join(assets, 'art')) if n.endswith('.svg')}
    for css_name in ('culcha-art.css', 'culcha-header.css'):
        css_path = os.path.join(assets, css_name)
        css = open(css_path, encoding='utf-8').read()
        css = re.sub(r'url\((art/[\w.-]+\.svg)(?:\?v=[0-9a-f]+)?\)', lambda m: f'url({m.group(1)}?v={art[m.group(1)]})', css)
        open(css_path, 'w', encoding='utf-8').write(css)
    own = [f'assets/{n}' for n in ('culcha-art.css', 'culcha-art.js', 'culcha-header.css', 'culcha-header.js', 'culcha-menu.js')]
    own += [f'assets/media/{n}' for n in photos]
    own += [f'assets/audio/{n}' for n in audio]
    own += [f'assets/video/{n}' for n in videos]
    versions = {o: file_version(os.path.join(SITE, o)) for o in own}

    pages = []
    for root, _, files in os.walk(SITE):
        if 'index.html' not in files or '/assets' in root:
            continue
        page_dir = os.path.relpath(root, SITE)
        page_dir = '' if page_dir == '.' else page_dir
        if page_dir not in ('asha', 'events', 'wildlife'):
            pages.append((os.path.join(root, 'index.html'), page_dir))
    pages.append((os.path.join(SITE, 'asha', 'index.html'), 'asha'))  # last: it is made from the finished Chris Ove page
    pages.append((os.path.join(SITE, 'events', 'index.html'), 'events'))  # made from the finished ACADEMY page
    pages.append((os.path.join(SITE, 'wildlife', 'index.html'), 'wildlife'))  # likewise
    for path, page_dir in pages:
        if page_dir == 'asha':
            os.makedirs(os.path.dirname(path), exist_ok=True)
            orig = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
            doc = make_asha(open(os.path.join(SITE, 'ove', 'index.html'), encoding='utf-8').read())
        elif page_dir == 'events':
            os.makedirs(os.path.dirname(path), exist_ok=True)
            orig = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
            doc = make_events(open(os.path.join(SITE, 'academy', 'index.html'), encoding='utf-8').read())
        elif page_dir == 'wildlife':
            os.makedirs(os.path.dirname(path), exist_ok=True)
            orig = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
            doc = make_wildlife(open(os.path.join(SITE, 'academy', 'index.html'), encoding='utf-8').read())
        else:
            doc = orig = open(path, encoding='utf-8').read()

        doc = make_placeholder(doc, page_dir)
        if page_dir == 'academy':
            doc = make_academy(doc)
        doc = set_hero(doc, page_dir)
        doc = set_images(doc, page_dir)
        doc = remove_elements(doc)
        doc = remove_elements(doc, PAGE_REMOVE.get(page_dir, {}), exact=True)
        doc = add_layers(doc, page_dir)
        doc = add_classes(doc, page_dir)
        doc = insert_sections(doc, page_dir)
        doc = letter_fade(doc, page_dir)
        doc = native_videos(doc, page_dir)
        doc = insert_player(doc, page_dir)
        doc = insert_bio(doc, page_dir)
        doc = space_intro(doc, page_dir)
        doc = volunteer_section(doc, page_dir)
        for a, b in PAGE_TEXT.get(page_dir, []):
            doc = doc.replace(a, b)
        doc = element_text(doc, page_dir)
        doc = seo_title(doc)
        doc = unlink(doc)
        if '<header' in doc and 'culcha-header.css' not in doc:
            css = os.path.relpath(os.path.join('assets', 'culcha-header.css'), page_dir or '.')
            js = os.path.relpath(os.path.join('assets', 'culcha-header.js'), page_dir or '.')
            doc = doc.replace('</head>', f'<link rel="stylesheet" href="{css}"></head>', 1)
            doc = doc.replace('</body>', f'<script src="{js}" defer></script>\n</body>', 1)
        if '<header' in doc and 'data-culcha-fade' not in doc:
            doc = doc.replace('</head>', FADE_HEAD + '</head>', 1)
        if page_dir in ART_PAGES and 'culcha-art.css' not in doc:
            href = os.path.relpath(os.path.join('assets', 'culcha-art.css'), page_dir or '.')
            doc = doc.replace('</head>', f'<link rel="stylesheet" href="{href}"></head>', 1)
        if page_dir in ART_PAGES and 'data-culcha-draw' not in doc:
            doc = doc.replace('</head>', DRAW_HEAD + '</head>', 1)
        if page_dir in ART_PAGES and 'culcha-art.js' not in doc:
            src = os.path.relpath(os.path.join('assets', 'culcha-art.js'), page_dir or '.')
            doc = doc.replace('</body>', f'<script src="{src}" defer></script>\n</body>', 1)
        doc = re.sub(r'(© Copyright CULCHA Foundation )\d{4}', r'\g<1>' + COPYRIGHT_YEAR, doc)
        if page_dir == '' and 'culcha-loader' not in doc:
            doc = doc.replace('</head>', LOADER_HEAD + '</head>', 1)
            doc = re.sub(r'(<body\b[^>]*>)', lambda m: m.group(1) + LOADER_BODY.replace('{base}', ''), doc, count=1)
        doc = rebuild_footer(doc, page_dir)
        doc, menu_done = rebuild_menu(doc, page_dir)
        if 'culcha-menu.js' not in doc and re.search(r'[a-z]+ui-vertical-menu', doc):
            src = os.path.relpath(os.path.join('assets', 'culcha-menu.js'), page_dir or '.')
            doc = doc.replace('</body>', f'<script src="{src}" defer></script>\n</body>', 1)

        doc = clean_page(doc, page_dir)
        doc = swap_logo(doc)
        doc = tablet_breakpoints(doc)
        if 'data-culcha-tablet' not in doc:
            doc = re.sub(r'(<meta[^>]*id="culDesktopViewport"[^>]*>)', lambda m: m.group(1) + TABLET_HEAD, doc, count=1)
        doc = stamp_versions(doc, versions)
        if doc != orig:
            open(path, 'w', encoding='utf-8').write(doc)
            changed += 1
            print(f'updated {os.path.relpath(path, SITE)}' + (' (menu rebuilt)' if menu_done else ''))
    print(f'{changed} file(s) changed')


if __name__ == '__main__':
    main()
