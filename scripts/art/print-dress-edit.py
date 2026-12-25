# One-off edit of the Fashion gallery's print dress photo (showroom-print.jpg), kept for reference.
# Run: python3 scripts/art/print-dress-edit.py <original.jpg> <outdir>
import sys
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

src, out_dir = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
im = ImageEnhance.Color(im).enhance(1.05 * 1.15)          # vibrancy: 5%, then 15% more
im = ImageEnhance.Brightness(im).enhance(0.90)            # brightness: 10% down
W, H = im.size

def region(polys, blur):
    r = Image.new('L', im.size, 0); d = ImageDraw.Draw(r)
    for p in polys: d.polygon(p, fill=255)
    return np.asarray(r.filter(ImageFilter.GaussianBlur(blur))) / 255 if blur else np.asarray(r) / 255

def hsv(img):
    a = np.asarray(img.convert('HSV')).astype(float)
    return a[..., 0] * 360 / 255, a[..., 1] / 255, a[..., 2] / 255

def feather(m, med=5, blur=3):
    return Image.fromarray((np.clip(m, 0, 1) * 255).astype('uint8')).filter(ImageFilter.MedianFilter(med)).filter(ImageFilter.GaussianBlur(blur))

# --- skin: arms, hands, neck, legs to a warmer brown
h, s, v = hsv(im)
skin_col = ((h > 3) & (h < 38) & (s > 0.12) & (s < 0.7) & (v > 0.2) & (v < 0.97)).astype(float)
skin_reg = region([
    [(240, 650), (830, 570), (830, 830), (520, 830), (360, 930), (240, 910)],                       # left arm, hand
    [(1100, 300), (1330, 300), (1430, 700), (1490, 1000), (1530, 1150), (1650, 1240), (1680, 1420),
     (1480, 1420), (1400, 1220), (1280, 920), (1150, 640), (1090, 460)],                             # right arm, hand
    [(870, 0), (1150, 0), (1110, 120), (910, 120)],                                                  # neck
    [(440, 1330), (800, 1330), (760, H), (440, H)],                                                  # legs
], 0)
skin = feather(skin_col * skin_reg)
im = Image.composite(ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(0.82)).enhance(1.25), im, skin)

# --- dress: everything in the dress outline that is not leaf green and not skin
h, s, v = hsv(im)
dress_reg = region([[(740, 160), (1360, 150), (1420, 600), (1560, 1150), (1700, 1330), (1660, H), (430, H),
                     (230, 1150), (240, 830), (700, 760), (760, 500)]], 0)
not_green = ~((h > 62) & (h < 170))
dress = feather(not_green * dress_reg * (1 - np.asarray(skin) / 255), med=7, blur=4)
# the washed-out left side of the skirt: darker and richer, fading out towards the middle
left = region([[(200, 820), (760, 760), (800, 1420), (420, 1400), (200, 1160)]], 60)
left_img = ImageEnhance.Contrast(ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(0.82)).enhance(1.30)).enhance(1.10)
lm = Image.fromarray((np.asarray(dress) / 255 * left * 255).astype('uint8'))
im = Image.composite(left_img, im, lm)
# then the whole dress a little richer, so both sides match
im = Image.composite(ImageEnhance.Color(im).enhance(1.10), im, dress)

for w, suf in ((1600, ''), (800, '-800')):
    im.resize((w, round(w * H / W)), Image.LANCZOS).save(f'{out_dir}/showroom-print{suf}.jpg', quality=86, optimize=True, progressive=True)
im.save(f'{out_dir}/print-full.png') if out_dir.startswith('/tmp') else None
