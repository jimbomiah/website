"""Draw a picture entirely out of poems: each line of text follows the grain of the image.
usage: render.py IMAGE POEMS FONTDIR OUT.jpg [scale] [REPAINTED.png] (showpieces.txt is read from the POEMS folder)"""
import sys, math, random, glob, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter as blur
from fontTools.ttLib import TTFont
import showpieces
from regions import region_map, NAMES
src, poems_path, fontdir, out = sys.argv[1:5]
SC = int(sys.argv[5]) if len(sys.argv) > 5 else 8
random.seed(14); M = 4; RIBBON = .68 if len(sys.argv) < 7 else 1.0                       # M: collision-mask resolution
im = Image.open(src).convert('RGB').resize((1000, 1000), Image.LANCZOS)
rgb = np.asarray(im).astype(float) / 255; N = 1000

# --- regions (hand-placed for this illustration) ---
reg = region_map(rgb)
SIZE = np.array([3.9, 4.8, 3.5, 1.7, 2.2, 2.6])
size = blur(SIZE[reg], 2)
for x, y, w, h in [(560,293,95,24),(765,290,40,22),(740,450,62,38),(320,610,60,60)]:  # brows, nose, ear
    yy, xx = np.mgrid[:N, :N]; size = np.where(((xx-x)/w)**2 + ((yy-y)/h)**2 < 1, np.minimum(size, 2.6), size)

art = rgb; drawn = np.zeros((N, N), bool)      # an optional repaint from stylize.py supplies the colours
if len(sys.argv) > 6:
    art = np.asarray(Image.open(sys.argv[6]).convert('RGB')).astype(float)/255
    mark = sys.argv[6].replace('.png', '-mark.png')      # shapes stylize.py drew on top, if any
    if os.path.exists(mark): drawn = np.asarray(Image.open(mark).convert('L')) > 60
    size = np.where(blur(drawn.astype(float), 2) > .2, np.minimum(size, 2.8), size)
# --- grain: direction along which the picture changes least ---
g = blur(np.where(drawn, art.mean(2), rgb.mean(2)), 1.0); gy, gx = np.gradient(g)
def grain(s): return [blur(a, s) for a in (gx*gx, gy*gy, gx*gy)]
fine, broad = grain(4), grain(16)
soft = (np.isin(reg, [1, 2]) & ~drawn).astype(float); soft = blur(soft, 3)
J = [f*(1-soft) + b*soft for f, b in zip(fine, broad)]
# Where the picture is smooth, follow the form instead: arcs over the face, a necklace curve below the jaw.
yy, xx = np.mgrid[:N, :N]
neck = Image.new('L', (N, N), 0); ImageDraw.Draw(neck).polygon([(380,1000),(355,680),(470,745),(600,792),(690,815),(690,1000)], fill=1)
neck = blur(np.array(neck).astype(float), 14)
slope = np.clip((xx-650)/430, -.75, .55)*(1-neck) - np.clip((xx-540)/260, -.7, .7)*neck
slope = np.where(reg == 1, .22*np.sin(xx/90 + yy/160), slope)          # a light breeze in the sky
th = np.arctan(slope); pull = 1e-5 + soft*5e-4
J[0] = J[0] + pull*np.sin(th)**2; J[1] = J[1] + pull*np.cos(th)**2; J[2] = J[2] - pull*np.sin(th)*np.cos(th)
ang = .5*np.arctan2(2*J[2], J[0]-J[1]) + np.pi/2
c2, s2 = blur(np.cos(2*ang), 2), blur(np.sin(2*ang), 2)
ang = .5*np.arctan2(s2, c2)

# --- fonts and lettering ---
paths = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] + sorted(glob.glob(fontdir + '/**/*.ttf', recursive=True))
cmaps = [set(TTFont(p).getBestCmap()) for p in paths]; fonts = {}; advs = {}; masks = {}
def face(ch):
    for i, c in enumerate(cmaps):
        if ord(ch) in c: return i
    sys.exit(f'no font has U+{ord(ch):04X}')
def font(i, px):
    if (i, px) not in fonts: fonts[i, px] = ImageFont.truetype(paths[i], px)
    return fonts[i, px]
def adv(ch):
    if ch not in advs: advs[ch] = font(face(ch), 100).getlength(ch) / 100
    return advs[ch]
def alpha(base): return lambda s: ''.join(chr(base+ord(c)-97) if 'a' <= c <= 'z' else c for c in s)
PLAIN, FRAK, SCRIPT, DOUBLE, SLANT = (lambda s: s), alpha(0x1D586), alpha(0x1D4EA), alpha(0x1D552), alpha(0x1D656)
STYLES = {'hair': [PLAIN, PLAIN, SCRIPT, FRAK, SLANT], 'sky': [PLAIN, SLANT, DOUBLE], 'skin': [PLAIN, PLAIN, SLANT],
          'eye': [PLAIN], 'mouth': [PLAIN], 'pin': [DOUBLE, PLAIN]}
SEP = {'hair': ' ❀ ', 'sky': ' ☀ ', 'skin': ' · ', 'eye': ' ✦ ', 'mouth': ' · ', 'pin': ' △ '}
poems, cur = {n: [] for n in NAMES}, None
for l in open(poems_path, encoding='utf-8'):
    l = l.strip()
    if l.startswith('# region:'): cur = l.split(':')[1].strip()
    elif l: poems[cur].append(l)
def width(t): return sum(.35 if c == ' ' else adv(c) for c in t)
# Everything that may fill a line, longest unit first: whole poems, single verses, single words.
units = {}
for n in NAMES:
    whole_ = [p.replace(' / ', '  ') for p in poems[n]]
    verses = sorted({v for p in poems[n] for v in p.split(' / ')} - set(whole_))
    words = sorted({w for p in poems[n] for w in p.replace(' / ', ' ').split() if len(w) > 2})
    for st in set(STYLES[n]): units[n, st] = [sorted((width(st(t)), t) for t in group) for group in (whole_, verses, words)]
used = {}; tally = [0, 0, 0]
def pick(n, st, room, tight):
    """The least-used unit that fits; `tight` insists that it nearly fills the room."""
    for kind, group in enumerate(units[n, st]):
        fits = [(used.get(t, 0) + random.random()*.9, w, t) for w, t in group if w <= room and (not tight or w >= room*.80)]
        if fits:
            _, w, t = min(fits); used[t] = used.get(t, 0) + 1; tally[kind] += 1
            return w, st(t)
        if not tight and kind == 1: break
def fit(n, room):
    st, sep = random.choice(STYLES[n]), SEP[n]; ws = width(sep); out = ''; left = room
    while True:
        gap = ws if out else 0
        got = pick(n, st, left-gap, True) if left < 26 else None
        got = got or pick(n, st, left-gap, False)
        if not got: break
        out += (sep if out else '') + got[1]; left -= gap + got[0]
    if not out and room >= .9: return SEP[n].strip()
    return out

# --- lay lines ---
occ = Image.new('L', (N*M, N*M), 0); od = ImageDraw.Draw(occ); px = occ.load()
show = showpieces.load(os.path.join(os.path.dirname(poems_path), 'showpieces.txt'))
for p in show.values():                       # reserve room first; the lines then stop at the edge
    p['w'], p['h'] = p['cols']*p['size']*.602, p['rows']*p['size']*1.22; pad = p['size']*.7
    od.rounded_rectangle([(p['x']-p['w']/2-pad)*M, (p['y']-p['h']/2-pad)*M, (p['x']+p['w']/2+pad)*M, (p['y']+p['h']/2+pad)*M], pad*2*M, fill=255)
def free(x, y, a, s):
    nx, ny = -math.sin(a)*s*.36, math.cos(a)*s*.36
    for k in (-1, 0, 1):
        u, v = int((x+k*nx)*M), int((y+k*ny)*M)
        if not (0 <= u < N*M and 0 <= v < N*M) or px[u, v]: return False
    return True
def walk(x, y, sign, home, limit):
    pts, a0 = [], None
    while len(pts) < limit:
        i, j = int(y), int(x)
        if not (0 <= i < N and 0 <= j < N) or reg[i, j] != home: break
        a, s = ang[i, j], size[i, j]
        if a0 is None: a0 = a if sign > 0 else a + math.pi
        a += math.pi*round((a0-a)/math.pi)
        if abs(a-a0) > .5 or not free(x, y, a, s): break
        pts.append((x, y)); a0 = a; x += math.cos(a); y += math.sin(a)
    return pts
glyphs = []
for minlen, step in ((60, 2.0), (22, 1.5), (7, 1.2)):
    seeds = [(x*step, y*step) for x in range(int(N/step)) for y in range(int(N/step))]
    random.shuffle(seeds)
    for x, y in seeds:
        i, j = int(y), int(x)
        if px[int(x*M), int(y*M)]: continue
        home = reg[i, j]; need = minlen * (.35 if home >= 3 else 1)
        pts = walk(x, y, -1, home, 260)[::-1][:-1] + walk(x, y, 1, home, 260)
        if len(pts) < need: continue
        if pts[-1][0] < pts[0][0]: pts.reverse()
        # Keep the longest stretch that never runs right to left, so no line is upside down.
        best = run = (0, 0)
        for k in range(1, len(pts)):
            run = (run[0], k) if pts[k][0]-pts[k-1][0] > -.12 else (k, k)
            if run[1]-run[0] > best[1]-best[0]: best = run
        pts = pts[best[0]:best[1]+1]
        if len(pts) < need: continue
        name = NAMES[home]; ss = [size[int(b), int(a)] for a, b in pts]
        em = np.concatenate([[0], np.cumsum([1/v for v in ss[1:]])])   # path length measured in local ems
        text = fit(name, em[-1])
        if not text: continue
        natural = sum(.35 if c == ' ' else adv(c) for c in text)
        stretch = min((em[-1]-natural)/max(1, len(text)-1), .22); t = 0.
        X, Y = zip(*pts); idx = np.arange(len(pts))
        def at(e):
            f = np.interp(e, em, idx); return np.interp(f, idx, X), np.interp(f, idx, Y)
        for ch in text:
            w = .35 if ch == ' ' else adv(ch)
            if ch != ' ':
                (x0, y0), (x1, y1), (xm, ym) = at(t), at(t+w), at(t+w/2)
                glyphs.append((ch, xm, ym, math.atan2(y1-y0, x1-x0), float(np.interp(np.interp(t+w/2, em, idx), idx, ss)), home))
            t += w + stretch
        for (a, b), (c, e), v in zip(pts, pts[1:], ss):
            od.line([a*M, b*M, c*M, e*M], fill=255, width=max(1, int(v*.72*M)))

# --- ink ---
# Each line sits on a ribbon of the picture's own colour, so the tones survive from a distance.
ribbon = Image.fromarray((np.clip(art*RIBBON, 0, 1)*255).astype('uint8')).resize((N*SC, N*SC), Image.BICUBIC)
img = Image.eval(ribbon, lambda v: int(v*(.66 if len(sys.argv) < 7 else .9)))                    # gaps between lines: same colour, deeper
img.paste(ribbon, mask=occ.resize((N*SC, N*SC), Image.BILINEAR))
ink = art**1.1; top = ink.max(2, keepdims=True)
ink = ink * np.minimum(1.75, 1/np.maximum(top, .01)) 
ink = (ink*.8 + .2*top) * 255      # brighten without shifting hue
if len(sys.argv) > 6:                         # repaint: dark letters on light ribbons, light letters on dark ones
    lum = blur(art @ [.3, .59, .11], 1.5)[..., None]
    dark = art**2.6*.56*255             # richer, deeper ink of the same hue
    dark[reg == 1] *= (.62, .74, 1.)      # paper and sky: blue ink
    light = (art*.45 + .55)*255
    ink = np.where(lum > .5, dark, light)
for ch, x, y, a, s, _ in glyphs:
    p = max(6, round(s*SC*1.04)); deg = round(-math.degrees(a)/3)*3; key = (ch, p, deg)
    if key not in masks:
        c = Image.new('L', (p*2, p*2)); ImageDraw.Draw(c).text((p, p), ch, font=font(face(ch), p), fill=255, anchor='ms')
        masks[key] = c.rotate(deg, Image.BICUBIC)
    col = tuple(int(v) for v in ink[min(N-1, int(y)), min(N-1, int(x))])
    img.paste(col, (round(x*SC - s*SC*.27*math.sin(a))-p, round(y*SC + s*SC*.27*math.cos(a))-p), masks[key])
setter = showpieces.Setter(fontdir)
for p in show.values():
    x, y = p['x'], p['y']; box = art[int(max(0, y-p['h']/2)):int(y+p['h']/2)+1, int(max(0, x-p['w']/2)):int(x+p['w']/2)+1].reshape(-1, 3).mean(0)
    # Pale spots get a deeper plaque so the showpiece stays readable.
    pale = len(sys.argv) > 6 and box.mean() > .6
    dim = 1 if pale else min(1, .29/(box.mean()*RIBBON)); q = p['size']*.7
    area = tuple(round(v*SC) for v in (max(0, x-p['w']/2-q), max(0, y-p['h']/2-q), min(N, x+p['w']/2+q), min(N, y+p['h']/2+q)))
    patch = img.crop(area); shape = Image.new('L', patch.size); ImageDraw.Draw(shape).rounded_rectangle([0, 0, patch.width-1, patch.height-1], q*2*SC, fill=255)
    img.paste(Image.eval(patch, lambda v: int(v*dim)), area[:2], shape)
    tone = np.clip(box/max(box.max(), .01)*.35 + .65, 0, 1)*255
    if pale: tone = box*.2*255
    if pale:                              # calm the paint behind the words so they read, and settle it into its surroundings
        soft_ = np.asarray(img.crop(area).filter(ImageFilter.GaussianBlur(3*SC))).astype(float)
        img.paste(Image.fromarray((soft_*.55 + soft_.mean((0, 1))*.36).astype('uint8')), area[:2], shape)
    piece = setter.draw(p, max(5, round(p['size']*SC)), tuple(int(v) for v in tone))
    img.paste(piece, (round(x*SC-piece.width/2), round(y*SC-piece.height/2)), piece)
img.save(out, quality=90)
print(len(glyphs) + sum(1 for p in show.values() for row in p['cells'] for c in row if c[0] != ' '), 'glyphs;', len(show), 'showpieces;',
      sum(map(len, poems.values())), 'strands;', dict(zip(('whole poems', 'verses', 'single words'), tally)), 'laid; most used', max(used.values()))
