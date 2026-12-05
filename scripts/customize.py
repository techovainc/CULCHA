#!/usr/bin/env python3
"""Apply CULCHA's edits on top of a fresh clone in site/. Safe to run repeatedly.

  python3 scripts/customize.py [site_dir]

1. Footer copyright year -> COPYRIGHT_YEAR.
2. Menu tray: a single "CULCHA" folder whose dropdown holds every page.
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
FOLDER_LABEL = 'CULCHA'
FOLDER_LINK = 'weare'  # where the folder label goes if JavaScript is off

# Dropdown order: (page folder, label). '' is the home page.
MENU = [
    ('', 'Home'),
    ('weare', 'WHO WE ARE'),
    ('music', 'MUSIC'),
    ('podcast', 'Podcast'),
    ('asetan', 'ART'),
    ('oju', 'Vision'),
    ('space', 'CULCHA Space'),
    ('donate', 'Contribute'),
    ('volunteer', 'Volunteer'),
    ('forum', 'ACADEMY'),
]

TOP_LI = 'Onlmt7 GrMktH WIf5uD Hp2waC wixui-vertical-menu__item'
SUB_LI = 'Onlmt7 GrMktH jieHoL wixui-vertical-menu__item'
SELECTED, EXPANDED = 'jqR3kU', 'rErQ82'
LABEL_A = 'G7GdaI wixui-vertical-menu__item-label'


def page_href(page_dir, target):
    """Relative link from page_dir (e.g. 'music' or '') to target page folder."""
    dest = os.path.join(target, 'index.html') if target else 'index.html'
    return os.path.relpath(dest, page_dir or '.')


def rebuild_menu(doc, page_dir):
    start = doc.find('wixui-vertical-menu')
    if start < 0 or 'data-culcha-menu' in doc:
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
    items = []
    for i, (target, label) in enumerate(MENU):
        is_current = os.path.normpath(target or '.') == current
        cls = SUB_LI + (' ' + SELECTED if is_current else '')
        aria = ' aria-current="page"' if is_current else ''
        items.append(
            f'<li data-testid="{nav_id}-0-{i}" class="{cls}"{aria}><div data-testid="itemWrapper" class="keDKhi">'
            f'<span data-testid="linkWrapper" class="j945c8"><a data-testid="linkElement" href="{html.escape(page_href(page_dir, target))}" '
            f'target="_self" class="{LABEL_A}">{html.escape(label)}</a></span></div></li>')

    folder_cls = TOP_LI + ' ' + SELECTED  # every page lives in this folder
    new_nav = (
        nav_raw[:nav_raw.index('>') + 1]
        + f'<ul class="{ul_class}" data-culcha-menu="1">'
        + f'<li data-testid="{nav_id}-0" class="{folder_cls}"><div data-testid="itemWrapper" class="keDKhi">'
        + f'<span data-testid="linkWrapper" class="j945c8"><a data-testid="linkElement" data-menu-folder="1" '
        + f'href="{page_href(page_dir, FOLDER_LINK)}" target="_self" class="{LABEL_A}">{FOLDER_LABEL}</a></span>'
        + f'<button aria-expanded="false" aria-haspopup="true" aria-label="{FOLDER_LABEL}" class="NUCS6n" '
        + f'data-testid="expandablemenu-toggle">{arrow}</button></div>'
        + f'<ul class="{sub_ul_class}">' + ''.join(items) + '</ul></li></ul></nav>'
    )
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
