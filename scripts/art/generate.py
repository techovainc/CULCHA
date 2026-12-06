#!/usr/bin/env python3
"""Generate the hand-painted SVG design elements used on the homepage.

  python3 scripts/art/generate.py      # writes the .svg files next to this script

Shapes are drawn with seeded randomness (rough edges) plus SVG turbulence filters
(dry-brush streaks), so they look painted but are reproducible. Files ending in
-mask.svg are black shapes used as CSS masks, so any colour/gradient can fill them.
"""
import math
import os
import random

OUT = os.path.dirname(os.path.abspath(__file__))
RED, GOLD, BLUE, PURPLE = '#E8141B', '#F2A814', '#1A2EDC', '#8F1FD0'


def write(name, body, w, h, aspect='none'):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'preserveAspectRatio="{aspect}">{body}</svg>\n')
    with open(os.path.join(OUT, name), 'w') as f:
        f.write(svg)


def pts(points):
    return ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)


def brush_filter(fid, streak_freq='0.002 0.35', edge=6, seed=3, dry=0.2):
    """Rough edges (displacement) + horizontal dry-brush streaks (alpha cut by turbulence).
    dry is roughly the share of the stroke left unpainted by bristle gaps."""
    return (
        f'<filter id="{fid}" x="-5%" y="-20%" width="110%" height="140%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="3" seed="{seed}" result="n1"/>'
        f'<feDisplacementMap in="SourceGraphic" in2="n1" scale="{edge}" xChannelSelector="R" yChannelSelector="G" result="rough"/>'
        f'<feTurbulence type="fractalNoise" baseFrequency="{streak_freq}" numOctaves="2" seed="{seed + 7}" result="n2"/>'
        # turn noise into a mostly-opaque alpha with thin gaps (bristle streaks)
        f'<feColorMatrix in="n2" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  12 0 0 0 {-12 * (0.5 + 0.55 * (0.5 - dry)):.2f}" result="streaks"/>'
        f'<feComposite in="rough" in2="streaks" operator="out"/>'
        f'</filter>')


def stroke_shape(rng, length, thick, y0=0.0, wave=0.0, waves=1.0, taper=0.12, steps=90):
    """Closed polygon of a tapered brush stroke running left->right."""
    top, bot = [], []
    for i in range(steps + 1):
        t = i / steps
        x = t * length
        cy = y0 + wave * math.sin(t * math.pi * 2 * waves)
        # taper both ends, slightly blunter at the start (brush lands, then lifts)
        k = min(1.0, t / taper * 1.4, (1 - t) / taper)
        k = max(0.05, k) ** 0.6
        half = thick / 2 * k * (1 + rng.uniform(-0.08, 0.08))
        top.append((x, cy - half + rng.uniform(-1.5, 1.5)))
        bot.append((x, cy + half + rng.uniform(-1.5, 1.5)))
    return top + bot[::-1]


def underline():
    rng = random.Random(11)
    w, h = 600, 60
    shape = stroke_shape(rng, 580, 34, y0=30, wave=4, waves=0.5)
    shape = [(x + 10, y) for x, y in shape]
    body = brush_filter('f', streak_freq='0.003 0.5', edge=5, dry=0.22) + \
        f'<polygon points="{pts(shape)}" fill="#000" filter="url(#f)"/>'
    write('stroke-mask.svg', body, w, h)


def swash(name, w, h, angle, length, thick, wave, seed):
    """One sweeping stroke drawn horizontally, then rotated, so streaks follow the brush direction."""
    rng = random.Random(seed)
    shape = stroke_shape(rng, length, thick, y0=0, wave=wave, waves=1.0, taper=0.18, steps=140)
    shape = [(x - length / 2 + w / 2, y + h / 2) for x, y in shape]
    body = brush_filter('f', streak_freq='0.0015 0.08', edge=18, dry=0.2, seed=seed) + \
        f'<g transform="rotate({angle} {w / 2} {h / 2})"><polygon points="{pts(shape)}" fill="#000" filter="url(#f)"/></g>'
    write(name, body, w, h)


def bristle_bundle(rng, x0, reach, w, cy, thick, tilt=0.0, bow=0.0, density=2.6, ragged=0.0):
    """Polygons for one brush stroke made of bristle marks: they land together at x0 (rounded) and
    run out around reach, some ending early, some trailing towards w (dry brush)."""
    polys = []
    count = int(thick / density)
    for k in range(count):
        off = (k + rng.uniform(0.2, 0.8)) / count - 0.5      # -0.5 .. 0.5 across the brush
        edge = abs(off) * 2                                   # 0 centre .. 1 edge
        half = thick / count * rng.uniform(0.9, 1.7)         # overlap neighbours in the dense part
        sx = x0 + edge ** 3 * thick * 0.35 + rng.uniform(0, 6)  # rounded landing
        if ragged:
            # broken, uneven outer bristles: some missing, some landing late, some thinner
            if edge > 0.55 and rng.random() < ragged * edge:
                continue
            sx += rng.uniform(0, 60) * ragged * edge ** 2
            half *= 1 - 0.5 * ragged * edge ** 2 * rng.random()
        r = rng.random()
        if r < 0.12:
            ex = reach - rng.uniform(80, 220)                 # bristle ran dry early
        elif r < 0.30:
            ex = reach + rng.uniform(20, max(21, w - reach - 4))  # long trail
        else:
            ex = reach + rng.uniform(-35, 25)
        ex -= edge ** 2 * rng.uniform(0, 60)                  # edges thin out sooner
        top, bot = [], []
        for j in range(9):
            t = j / 8
            x = sx + t * (ex - sx)
            u = (x - x0) / max(1, w - x0)
            y = cy + off * thick + tilt * (u - 0.5) + bow * math.sin(u * math.pi)
            hw = half * (1 - 0.85 * t ** 3)                   # taper to the tip
            top.append((x, y - hw))
            bot.append((x, y + hw))
        polys.append(f'<polygon points="{pts(top + bot[::-1])}"/>')
    return polys


def rough(seed, scale=4):
    return ('<filter id="f" x="-2%" y="-5%" width="104%" height="110%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.05 0.2" numOctaves="2" seed="{seed}" result="n"/>'
            f'<feDisplacementMap in="SourceGraphic" in2="n" scale="{scale}" xChannelSelector="R" yChannelSelector="G"/></filter>')


def paint_stroke(name, seed, w=640, h=480, n=5):
    """A patch of paint laid down with a wide brush: n overlapping horizontal strokes, each a bundle
    of bristle marks that frays into dry-brush trails on the right. The middle stays solid, so text
    on top stays readable."""
    rng = random.Random(seed)
    parts = []
    gap = (h - 110) / n  # margin so the outer strokes keep their rough edges
    for i in range(n):
        thick = gap * rng.uniform(1.3, 1.6)
        cy = 55 + gap * (i + 0.5) + rng.uniform(-5, 5)
        x0 = rng.uniform(4, 60)
        reach = w - rng.uniform(40, 150)   # where most bristles run out
        parts += bristle_bundle(rng, x0, reach, w, cy, thick, tilt=rng.uniform(-10, 10), bow=rng.uniform(-6, 6))
    write(name, rough(seed) + f'<g fill="#000" filter="url(#f)">{"".join(parts)}</g>', w, h)


def split_stroke(prefix, w, h, seed, thick, cut, gap, tilt, full=False):
    """One big brush stroke cut diagonally into two pieces (prefix-a / prefix-b masks, same frame),
    so two photos can fill it side by side and still read as a single stroke.
    cut = (x at the top, x at the bottom) of the diagonal; gap = width of the cut.
    full: the stroke runs past both sides of the frame, so the photos fill the full width."""
    rng = random.Random(seed)
    if full:
        parts = bristle_bundle(rng, -w * 0.08, w * 1.06, w * 1.12, h / 2, thick, tilt=tilt, bow=-h * 0.03, ragged=0.55)
        parts += bristle_bundle(rng, -w * 0.06, w * 1.04, w * 1.1, h / 2 + thick * 0.05, thick * 0.82, tilt=tilt * 1.1, bow=h * 0.02, ragged=0.5)
        parts += bristle_bundle(rng, -w * 0.07, w * 1.08, w * 1.12, h / 2 - thick * 0.08, thick * 0.55, tilt=tilt * 0.9, bow=-h * 0.02, ragged=0.3)
        return _split(prefix, w, h, seed, parts, cut, gap)
    # two passes of the brush on top of each other make the stroke fuller and less regular
    parts = bristle_bundle(rng, w * 0.02, w * 0.88, w * 0.995, h / 2, thick, tilt=tilt, bow=-h * 0.03, ragged=0.55)
    parts += bristle_bundle(rng, w * 0.05, w * 0.84, w * 0.97, h / 2 + thick * 0.05, thick * 0.82, tilt=tilt * 1.1, bow=h * 0.02, ragged=0.5)
    parts += bristle_bundle(rng, w * 0.03, w * 0.9, w * 0.99, h / 2 - thick * 0.08, thick * 0.55, tilt=tilt * 0.9, bow=-h * 0.02, ragged=0.3)
    return _split(prefix, w, h, seed, parts, cut, gap)


def _split(prefix, w, h, seed, parts, cut, gap):
    stroke = f'<g fill="#000" filter="url(#f)">{"".join(parts)}</g>'
    (t, b), g = cut, gap / 2
    sides = {'a': [(-10, -10), (t - g, -10), (b - g, h + 10), (-10, h + 10)],
             'b': [(t + g, -10), (w + 10, -10), (w + 10, h + 10), (b + g, h + 10)]}
    for side, poly in sides.items():
        body = (rough(seed, 7) + f'<clipPath id="c"><polygon points="{pts(poly)}"/></clipPath>'
                f'<g clip-path="url(#c)">{stroke}</g>')
        write(f'{prefix}-{side}-mask.svg', body, w, h)


def bristle_texture():
    """Tonal streaks laid over the paint colour: light and dark bristle lines, mostly horizontal."""
    w, h = 640, 480
    body = ('<filter id="b" x="0" y="0" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.003 0.09" numOctaves="3" seed="8" result="n"/>'
            # light streaks
            '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  1.6 0 0 0 -0.92" result="hi"/>'
            # dark streaks
            '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1.2 0 0 0 0.52" result="lo"/>'
            '<feMerge><feMergeNode in="hi"/><feMergeNode in="lo"/></feMerge></filter>'
            f'<rect width="{w}" height="{h}" filter="url(#b)"/>')
    write('bristle-texture.svg', body, w, h)


def torn_edge():
    """Hero bottom: logo-gradient paint streak above a torn white paper edge."""
    rng = random.Random(21)
    w, h = 1440, 110
    streak = stroke_shape(rng, 1500, 26, y0=44, wave=6, waves=1.5, taper=0.06, steps=160)
    streak = [(x - 30, y) for x, y in streak]
    paper = [(-10, h + 5)]
    x, y = -10, 64
    while x < w + 10:
        y = min(86, max(60, y + rng.uniform(-6, 6)))
        paper.append((x, y))
        x += rng.uniform(6, 22)
    paper.append((w + 10, h + 5))
    body = (
        f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{BLUE}"/>'
        f'<stop offset=".35" stop-color="{PURPLE}"/><stop offset=".65" stop-color="{RED}"/>'
        f'<stop offset="1" stop-color="{GOLD}"/></linearGradient>'
        + brush_filter('f', streak_freq='0.002 0.45', edge=5, dry=0.18, seed=4)
        + '<filter id="t" x="-2%" y="-50%" width="104%" height="200%"><feTurbulence type="fractalNoise" '
          'baseFrequency="0.08" numOctaves="2" seed="2"/><feDisplacementMap in="SourceGraphic" scale="6"/></filter></defs>'
        f'<polygon points="{pts(streak)}" fill="url(#g)" filter="url(#f)"/>'
        f'<polygon points="{pts(paper)}" fill="#fff" filter="url(#t)"/>')
    write('torn-edge.svg', body, w, h)


def dots():
    """Face-paint dot ornament: a teardrop flanked by dots that shrink outwards."""
    w, h = 420, 44
    cx, cy = w / 2, h / 2
    colors = [RED, PURPLE, BLUE, GOLD]
    parts = [f'<path d="M{cx},{cy - 15} C{cx + 9},{cy - 2} {cx + 8},{cy + 13} {cx},{cy + 13} '
             f'C{cx - 8},{cy + 13} {cx - 9},{cy - 2} {cx},{cy - 15}Z" fill="{GOLD}"/>']
    for i in range(1, 9):
        r = max(3.2, 9.5 - i * 0.8)
        dx = 16 + i * 23
        c = colors[(i - 1) % 4]
        for sx in (-1, 1):
            parts.append(f'<circle cx="{cx + sx * dx:.1f}" cy="{cy + (1.5 if i % 2 else -1.5):.1f}" r="{r:.1f}" fill="{c}"/>')
    body = ('<filter id="p"><feTurbulence type="fractalNoise" baseFrequency="0.3" numOctaves="2" seed="6"/>'
            '<feDisplacementMap in="SourceGraphic" scale="2.2"/></filter>'
            f'<g filter="url(#p)">{"".join(parts)}</g>')
    write('dots.svg', body, w, h, aspect='xMidYMid meet')


if __name__ == '__main__':
    underline()
    for i, seed in enumerate((31, 47, 63), 1):
        paint_stroke(f'paint-stroke-{i}-mask.svg', seed)
    bristle_texture()
    # Vision hero: two photos in one stroke, cut on a diagonal (desktop landscape, phone portrait-ish)
    split_stroke('split', 1440, 700, seed=71, thick=500, cut=(800, 640), gap=26, tilt=-110, full=True)
    split_stroke('split-m', 400, 440, seed=73, thick=320, cut=(232, 168), gap=14, tilt=-40, full=True)
    swash('swash-mask.svg', 1440, 1024, angle=-24, length=1750, thick=300, wave=40, seed=13)
    swash('swash-v-mask.svg', 390, 1300, angle=-72, length=1500, thick=250, wave=26, seed=17)
    torn_edge()
    dots()
    print('wrote', sorted(f for f in os.listdir(OUT) if f.endswith('.svg')))
