import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
S='/tmp/claude-0/s/373170873387/scratchpad/'
im=Image.open('/root/.claude/uploads/c2838d87-d8a4-50bd-826a-a8a825eafb99/eef66ff1-image.jpg').convert('RGB')
im=ImageEnhance.Color(im).enhance(1.05*1.15); im=ImageEnhance.Brightness(im).enhance(0.90)
hsv=np.asarray(im.convert('HSV')).astype(float)
h,s,v=hsv[...,0]*360/255,hsv[...,1]/255,hsv[...,2]/255
m=((h>3)&(h<38)&(s>0.12)&(s<0.7)&(v>0.2)&(v<0.97)).astype(float)
from PIL import ImageDraw
reg=Image.new('L',im.size,0); d=ImageDraw.Draw(reg)
for poly in [[(260,700),(800,620),(800,800),(470,800),(330,900),(270,880)],
             [(1180,330),(1320,330),(1420,700),(1480,1000),(1520,1150),(1640,1250),(1660,1400),(1500,1400),(1460,1200),(1360,900),(1240,620),(1180,480)],
             [(880,0),(1140,0),(1100,110),(920,110)],
             [(480,1360),(760,1360),(720,1538),(480,1538)]]:
    d.polygon(poly,fill=255)
m=m*(np.asarray(reg)/255)
mask=Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(3))
mask.save(S+'skinmask.png')
skin=ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(0.82)).enhance(1.25)
out=Image.composite(skin,im,mask)
out.save(S+'print-full.png')
for w,suf in ((1600,''),(800,'-800')):
    out.resize((w,round(w*out.size[1]/out.size[0])),Image.LANCZOS).save(f'scripts/assets/showroom-print{suf}.jpg',quality=86,optimize=True,progressive=True)
out.crop((200,600,1700,1538)).resize((1000,625)).save(S+'print-crop.jpg')
mask.resize((800,601)).save(S+'skinmask-s.png')
