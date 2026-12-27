"""Repaint the source illustration: flat tones, a new palette per region, a disc behind the head, blossoms in the hair.
usage: stylize.py IMAGE STYLE OUT.png"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as blur
STYLES = {   # ramps run dark to light
 'deep':   dict(sky='0b0a2a 141a52 24358a', hair='160a33 45187a 9a2f9e f0609f ffb08f ffe9c4', skin='2b1152 6d3096 c75fa8 ff9fae ffd9c0 fff3df', eye='0a0620 2b2f8f 35d0e0 f4ffff', mouth='25052e 8a1050 ea3f70 ff9fa5 fff4ec', pin='a8327e ff69b4 ffc4de', disc='ff7fae ffc48f', petal='ffd3e6 ff8fc0 ffe08a', stars=True),
 'print':  dict(sky='f2c9a8 f8d9bd fce8d2', hair='0f2a44 17506e 2c8394 6bbcb4 c4e6cf fff6dc', skin='7a2440 c9525c f28f7a ffc2a0 ffe2c8 fff4e4', eye='0f1a30 1f5f80 58b4c0 fffaf0', mouth='4a0f26 a51f3c e4504f ffa08a fff6ea', pin='b8325e ee6c8c ffc0c8', disc='e8503a f07a4a', petal='fff2ee ffb3bd e8503a', stars=False),
 'candy':  dict(sky='2f8fd8 5bc8f5 9fe2fb', hair='5b2a86 a24cb0 ee7fb6 ffb3d1 ffdcea ffffff', skin='8a3a78 dd6f98 ffa79f ffcdb4 ffe8d6 fffaf2', eye='2a1650 3b6fd0 7fd8ff ffffff', mouth='4b1048 b52468 f5588a ffaebb ffffff', pin='7a3cc0 b27cf0 e4ccff', disc='ffffff ffe3ef', petal='ffffff ffd0e4 ffcf5c', stars=False)}
src, name, out = sys.argv[1:4]; P = STYLES[name]; random.seed(8); N = 1000
from regions import region_map, NAMES
im = Image.open(src).convert('RGB').resize((N, N), Image.LANCZOS)
rgb = np.asarray(im).astype(float)/255; reg = region_map(rgb)
flat = np.asarray(im.filter(ImageFilter.MedianFilter(7))).astype(float)/255
def ramp(s): return np.array([[int(c[i:i+2], 16) for i in (0, 2, 4)] for c in s.split()], float)/255
art = np.zeros((N, N, 3))
for i, n in enumerate(NAMES):
    base = rgb if n in ('eye', 'pin') else flat
    L = base @ [.35, .5, .15]; m = reg == i; lo, hi = np.percentile(L[m], [2, 98])
    t = np.clip((L-lo)/(hi-lo), 0, 1); q = np.round(t*6)/6; t = blur(.8*q+.2*t, .7)     # mostly flat steps
    r = ramp(P[n]); k = np.linspace(0, 1, len(r))
    art[m] = np.stack([np.interp(t, k, r[:, c]) for c in range(3)], -1)[m]
yy, xx = np.mgrid[:N, :N]; sky = reg == 1
rad = np.hypot(xx-640, yy-330); a, b = ramp(P['disc'])                                 # disc behind the head
f = np.clip((yy+100)/900, 0, 1)[..., None]; art = np.where((sky & (rad < 455))[..., None], a*(1-f)+b*f, art)
ring = sky & (np.abs(rad-478) < 4); art[ring] = a
Z = 3; big = Image.fromarray((np.clip(art, 0, 1)*255).astype('uint8')).resize((N*Z, N*Z), Image.LANCZOS); d = ImageDraw.Draw(big)
mark = Image.new('L', (N*Z, N*Z), 0); md = ImageDraw.Draw(mark)
def rgb8(v): return tuple(int(c*255) for c in v)
pet, edge, core = map(rgb8, ramp(P['petal']))
def petal(cx, cy, r, th, fill):
    pts = []
    for u in np.linspace(0, 1, 40):                                                    # notched cherry petal
        w = .42*math.sin(math.pi*u**.75)*(1 if u < .5 else 1); pts.append((u, w))
    shape = pts + [(.86, 0)] + [(u, -w) for u, w in pts[::-1]]
    q = [((cx+r*(u*math.cos(th)-w*math.sin(th)))*Z, (cy+r*(u*math.sin(th)+w*math.cos(th)))*Z) for u, w in shape]
    d.polygon(q, fill=fill, outline=edge, width=Z*2); md.polygon(q, fill=255)
for x, y, r in [(425,82,50),(292,58,30),(85,205,40),(262,452,38),(62,735,52),(300,770,42),(492,222,27),(905,325,28),(868,625,26),(155,905,48),(335,925,32),(742,95,30),(745,900,34)]:
    t0 = random.random()*6.28
    for i in range(5): petal(x, y, r, t0+i*2*math.pi/5, pet)
    d.ellipse([(x-r*.2)*Z, (y-r*.2)*Z, (x+r*.2)*Z, (y+r*.2)*Z], fill=edge)
    for i in range(10):
        th = t0+i*.628; d.line([x*Z, y*Z, (x+r*.42*math.cos(th))*Z, (y+r*.42*math.sin(th))*Z], fill=core, width=Z)
        d.ellipse([(x+r*.42*math.cos(th)-1.8)*Z, (y+r*.42*math.sin(th)-1.8)*Z, (x+r*.42*math.cos(th)+1.8)*Z, (y+r*.42*math.sin(th)+1.8)*Z], fill=core)
n = 0
while n < 16:                                                                          # loose petals, or stars at night
    x, y = random.randrange(20, 980), random.randrange(15, 985)
    if not sky[max(0,y-10):y+10, max(0,x-10):x+10].all(): continue
    n += 1; petal(x, y, random.uniform(11, 18), random.random()*6.28, pet)
big = big.resize((N, N), Image.LANCZOS); big.save(out); mark.resize((N, N)).save(out.replace('.png', '-mark.png'))
