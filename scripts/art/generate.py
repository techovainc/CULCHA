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


def swash_through(name, w, h, path, thick, seed, pad=0.03, ribbons=16):
    """One sweeping stroke whose ends both lie outside the box, so it runs off the page at both ends with no start or
    end in view. path = (y_left, y_right, rise_from, rise_to), in shares of the section it is drawn on: the stroke's
    middle runs level at y_left, rises smoothly between x = rise_from and rise_to, then runs on at y_right. The box is
    the section widened by pad on each side (the CSS puts it there); thick is a share of the section's height.
    Drawn as side-by-side ribbons with dry gaps between some of them, so the bristle streaks follow the stroke."""
    rng = random.Random(seed)
    y_l, y_r, r0, r1 = path

    def at(xs):  # share of the section across -> point in the box
        k = min(1.0, max(0.0, (xs - r0) / (r1 - r0)))
        return (xs + pad) / (1 + 2 * pad) * w, (y_l + (y_r - y_l) * k * k * (3 - 2 * k)) * h
    steps = 220
    spine = []
    for i in range(steps + 1):
        xs = -pad - 0.04 + (1 + 2 * pad + 0.08) * i / steps
        x, y = at(xs)
        xa, ya = at(xs - 0.002)
        xb, yb = at(xs + 0.002)
        dx, dy = xb - xa, yb - ya
        n = math.hypot(dx, dy) or 1
        half = thick * h / 2 * (1 + 0.08 * math.sin(i / steps * 7.0 + seed) + rng.uniform(-0.03, 0.03))
        spine.append((x, y, -dy / n, dx / n, half))
    # dry gaps: some ribbon boundaries open into a thin gap over part of the stroke's length
    gaps = []
    for k in range(1, ribbons):
        if rng.random() < 0.45:
            gaps.append((k, rng.uniform(0.1, 0.9), rng.uniform(0.15, 0.5), rng.uniform(0.006, 0.016)))

    def gap_at(k, t):
        return sum(g * max(0.0, 1 - abs(t - c) / span) for kk, c, span, g in gaps if kk == k)

    body = ('<filter id="f" x="-5%" y="-20%" width="110%" height="140%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="3" seed="{seed}" result="n1"/>'
            '<feDisplacementMap in="SourceGraphic" in2="n1" scale="16" xChannelSelector="R" yChannelSelector="G"/></filter>'
            '<g filter="url(#f)">')
    for k in range(ribbons):
        lo, hi = -1 + 2 * k / ribbons, -1 + 2 * (k + 1) / ribbons
        a_side, b_side = [], []
        for i, (x, y, nx, ny, half) in enumerate(spine):
            t = i / steps
            # neighbours overlap a little, so only the dry gaps open (no hairline seams)
            o1 = (lo + (gap_at(k, t) if k else 0)) * half - (0.8 if k else 0)
            o2 = (hi - (gap_at(k + 1, t) if k + 1 < ribbons else 0)) * half + (0.8 if k + 1 < ribbons else 0)
            a_side.append((x + nx * o1, y + ny * o1))
            b_side.append((x + nx * o2, y + ny * o2))
        body += f'<polygon points="{pts(a_side + b_side[::-1])}" fill="#000"/>'
    write(name, body + '</g>', w, h)


def bristle_bundle(rng, x0, reach, w, cy, thick, tilt=0.0, bow=0.0, density=2.6, ragged=0.0, start=0.0, corner=0.0):
    """Polygons for one brush stroke made of bristle marks: they land together at x0 (rounded) and
    run out around reach, some ending early, some trailing towards w (dry brush).
    With start > 0 the landing is unfinished instead of rounded: each bristle begins somewhere in the
    first start px, thin, so the end is a ragged comb of streaks. corner (px) makes the outer
    bristles start later and stop sooner than the middle ones, so neither end is a squared-off block.
    """
    polys = []
    count = int(thick / density)
    for k in range(count):
        off = (k + rng.uniform(0.2, 0.8)) / count - 0.5      # -0.5 .. 0.5 across the brush
        edge = abs(off) * 2                                   # 0 centre .. 1 edge
        half = thick / count * rng.uniform(0.9, 1.7)         # overlap neighbours in the dense part
        sx = x0 + edge ** 3 * thick * 0.35 + rng.uniform(0, 6)  # rounded landing
        if start:
            sx = x0 + edge ** 2 * thick * 0.04 + start * rng.random() ** 1.6
        sx += corner * edge ** 1.5 * rng.uniform(0.4, 1.0)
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
        ex -= corner * edge ** 1.5 * rng.uniform(0.2, 1.0)
        top, bot = [], []
        for j in range(9):
            t = j / 8
            x = sx + t * (ex - sx)
            u = (x - x0) / max(1, w - x0)
            y = cy + off * thick + tilt * (u - 0.5) + bow * math.sin(u * math.pi)
            hw = half * (1 - 0.85 * t ** 3)                   # taper to the tip
            if start:
                hw *= 0.3 + 0.7 * min(1, t * 6)               # thin, dry start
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


def broad_stroke(name, w, h, seed, thick, angle, core=0.7, mirror=True, start=0.08, corner=0.0, reach=0.9, ragged=0.45):
    """One broad diagonal brush stroke that lands on the right and drags to the left, fraying into
    dry-brush trails at the left end (drawn left-to-right, then mirrored), rotated by angle degrees.
    With mirror=False it lands on the left and frays to the right.
    Several overlapping passes make it full; the outer bristles are broken and uneven, and both ends
    look unfinished: the landing is a ragged comb of streaks (start, as a share of the length), not a
    rounded end."""
    rng = random.Random(seed)
    L = w * 1.02
    S, C = L * start, L * corner
    kw = dict(tilt=0, start=S, corner=C)
    parts = bristle_bundle(rng, 0, L * reach, L, 0, thick, bow=-thick * 0.04, ragged=ragged, **kw)
    parts += bristle_bundle(rng, L * 0.01, L * (reach - 0.04), L * 0.97, thick * 0.04, thick * 0.86, bow=thick * 0.03, ragged=ragged * 0.9, **kw)
    parts += bristle_bundle(rng, L * 0.005, L * (reach - 0.02), L, -thick * 0.08, thick * 0.55, bow=-thick * 0.03, ragged=ragged * 0.66, **kw)
    # a solid body under the bristles where the photo's subjects sit (no gaps or broken edges there),
    # starting where the ragged landing has filled in; its ends taper like the bristles' (corner)
    a, b, y2 = S * 0.95, L * core, thick * 0.4
    c = C * 0.7 + thick * 0.03
    ys = [y2 * (k / 10 - 1) for k in range(21)]      # top to bottom
    jag = lambda y: c * abs(y / y2) ** 1.4 + rng.uniform(0, c * 0.5) + rng.uniform(0, thick * 0.02)
    left = [(a + jag(y), y) for y in ys]
    right = [(b - jag(y), y) for y in reversed(ys)]
    parts.append(f'<polygon points="{pts(left[::-1][::-1] + right)}"/>')
    # centre the stroke, mirror it (lands right, frays left) and tilt it
    g = (f'<g transform="translate({w / 2} {h / 2}) rotate({angle}) {'scale(-1 1) ' if mirror else ''}translate({-L / 2} 0)">'
         f'<g fill="#000" filter="url(#f)">{"".join(parts)}</g></g>')
    write(name, rough(seed, 7) + g, w, h)


def timeline_line(name='timeline-line-mask.svg', w=90, h=1800, seed=91, thick=46):
    """The festival timeline's spine: one raw, unfinished vertical brush line. It lands ragged at the
    top and runs dry at the bottom, with broken bristles along both edges."""
    rng = random.Random(seed)
    parts = bristle_bundle(rng, 0, h * 0.86, h, 0, thick, bow=thick * 0.25, ragged=0.7, start=h * 0.03, density=1.6)
    parts += bristle_bundle(rng, h * 0.01, h * 0.8, h * 0.97, thick * 0.08, thick * 0.6, bow=-thick * 0.2, ragged=0.5, density=1.6)
    g = (f'<g transform="translate({w / 2} 0) rotate(90)">'
         f'<g fill="#000" filter="url(#f)">{"".join(parts)}</g></g>')
    write(name, rough(seed, 5) + g, w, h)


def brush_fade(name='brush-fade-mask.svg', w=1440, h=240, seed=95):
    """Top of a section that a white one above fades into: solid at the top, breaking into
    horizontal white brush strokes of uneven length and thickness, thinning out downwards."""
    rng = random.Random(seed)
    # solid top, overdrawn past the edges so the rough filter leaves no jagged line along the top
    parts = [f'<rect x="-20" y="{-h * 0.1:.0f}" width="{w + 40}" height="{h * 0.22:.0f}"/>']
    # rows of strokes: the lower the row, the thinner and sparser the strokes
    for k, cy in enumerate((0.17, 0.3, 0.44)):
        x = -rng.uniform(40, 160)
        while x < w:
            length = rng.uniform(0.35, 0.95) * w * (1 - k * 0.1)
            thick = h * rng.uniform(0.13, 0.22) * (1 - k * 0.12)
            if rng.random() < 0.95 - k * 0.12:
                y = h * (cy + rng.uniform(-0.03, 0.03))
                parts += bristle_bundle(rng, x, x + length * 0.85, x + length, y, thick,
                                        bow=rng.uniform(-6, 6), ragged=0.5, start=length * 0.06, density=2.2)
            x += length * rng.uniform(0.5, 1.0)
    write(name, rough(seed, 6) + f'<g fill="#000" filter="url(#f)">{"".join(parts)}</g>', w, h)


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
    # Vision hero: one broad diagonal stroke, right to left (desktop, phone)
    broad_stroke('broad-stroke-mask.svg', 1440, 720, seed=81, thick=600, angle=6, core=0.72)
    broad_stroke('broad-stroke-m-mask.svg', 400, 460, seed=83, thick=380, angle=-8, core=0.84, start=0.12, corner=0.14, ragged=0.6)
    # Vision, EORAURA section: the camera operator photo in a stroke that lands left and frays right
    broad_stroke('broad-stroke-l-mask.svg', 1440, 580, seed=85, thick=520, angle=-4, core=0.7, mirror=False)
    broad_stroke('broad-stroke-lm-mask.svg', 400, 480, seed=87, thick=420, angle=-6, core=0.86, mirror=False, start=0.08, corner=0.16, ragged=0.6, reach=0.96)
    # CULCHA Space, the sanctuary section: the swash behind the photos, running off the page at both ends
    # (level under the text, then up behind the photos and off the right edge)
    swash_through('swash-off-mask.svg', 1526, 667, (0.865, 0.2, 0.4, 1.0), thick=0.16, seed=13)
    swash_through('swash-v-off-mask.svg', 421, 593, (0.93, 0.45, 0.15, 1.0), thick=0.11, seed=17, pad=0.04)
    # the big swashes behind photos (homepage, Art page, Festival video): one straight dry-brush stroke, long enough
    # that both tapered ends lie outside the box, so it crosses the screen from edge to edge with no start or end
    # in view (the boxes are as wide as the screen). Phones: steeper, still entering and leaving at the sides.
    swash('swash-mask.svg', 1440, 1024, angle=-24, length=2600, thick=300, wave=40, seed=13)
    swash('swash-v-mask.svg', 390, 1300, angle=-62, length=2600, thick=250, wave=26, seed=17)
    torn_edge()
    dots()
    timeline_line()
    brush_fade()
    print('wrote', sorted(f for f in os.listdir(OUT) if f.endswith('.svg')))
