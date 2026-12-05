#!/usr/bin/env python3
"""Apply CULCHA's edits on top of a fresh clone in site/. Safe to run repeatedly.

  python3 scripts/customize.py [site_dir]

1. Footer copyright year -> COPYRIGHT_YEAR.
2. Menu tray built from MENU (CULCHA folder after ART).
3. Adds assets/culcha-menu.js so the tray and dropdown work without Wix.
"""
import html
import os
import re
import shutil
import sys

import bs4

SITE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site'))
COPYRIGHT_YEAR = '2027'
# Menu tray, top to bottom: (page folder, label, sub-items or None).
# '' is the home page. A page folder of None makes a folder: its label only opens the dropdown
# (with JavaScript off it links to its first sub-item).
MENU = [
    ('', 'Home', None),
    ('music', 'MUSIC', [('podcast', 'Podcast')]),
    ('asetan', 'ART', [('oju', 'Vision')]),
    (None, 'CULCHA', [
        ('weare', 'WHO WE ARE'),
        ('space', 'CULCHA Space'),
        ('donate', 'Contribute'),
        ('volunteer', 'Volunteer'),
    ]),
    ('forum', 'ACADEMY', None),
]

TOP_LI = 'Onlmt7 GrMktH WIf5uD wixui-vertical-menu__item'
HAS_SUB = 'Hp2waC'
SUB_LI = 'Onlmt7 GrMktH jieHoL wixui-vertical-menu__item'
SELECTED, EXPANDED = 'jqR3kU', 'rErQ82'
LABEL_A = 'G7GdaI wixui-vertical-menu__item-label'


def page_href(page_dir, target):
    """Relative link from page_dir (e.g. 'music' or '') to target page folder."""
    dest = os.path.join(target, 'index.html') if target else 'index.html'
    return os.path.relpath(dest, page_dir or '.')


def rebuild_menu(doc, page_dir):
    start = doc.find('wixui-vertical-menu')
    if start < 0:
        return doc, False
    s = doc.rfind('<nav', 0, start)
    e = doc.find('</nav>', start) + len('</nav>')
    nav_raw = doc[s:e]
    nav = bs4.BeautifulSoup(nav_raw, 'html.parser').nav
    nav_id = nav.get('id')
    ul_class = ' '.join(nav.ul.get('class', []))
    sub_ul_class = ' '.join(nav.ul.find('ul').get('class', [])) if nav.ul.find('ul') else 'tFexI9 wixui-vertical-menu__submenu'
    # Raw chevron markup (bs4 would lowercase the SVG's viewBox).
    arrow = re.search(r'<div class="[^"]*wixui-vertical-menu__arrow">.*?</div>', nav_raw, re.S).group(0)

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


def main():
    changed = 0
    os.makedirs(os.path.join(SITE, 'assets'), exist_ok=True)
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'culcha-menu.js'),
                    os.path.join(SITE, 'assets', 'culcha-menu.js'))
    for root, _, files in os.walk(SITE):
        if 'index.html' not in files or '/assets' in root:
            continue
        path = os.path.join(root, 'index.html')
        page_dir = os.path.relpath(root, SITE)
        page_dir = '' if page_dir == '.' else page_dir
        doc = orig = open(path, encoding='utf-8').read()

        doc = re.sub(r'(© Copyright CULCHA Foundation )\d{4}', r'\g<1>' + COPYRIGHT_YEAR, doc)
        doc, menu_done = rebuild_menu(doc, page_dir)
        if 'culcha-menu.js' not in doc and 'wixui-vertical-menu' in doc:
            src = os.path.relpath(os.path.join('assets', 'culcha-menu.js'), page_dir or '.')
            doc = doc.replace('</body>', f'<script src="{src}" defer></script>\n</body>', 1)

        if doc != orig:
            open(path, 'w', encoding='utf-8').write(doc)
            changed += 1
            print(f'updated {os.path.relpath(path, SITE)}' + (' (menu rebuilt)' if menu_done else ''))
    print(f'{changed} page(s) changed')


if __name__ == '__main__':
    main()
