"""Typeset the showpieces on a character grid (emoji take two cells)."""
import glob, unicodedata
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
D = '/usr/share/fonts/truetype/dejavu/'; U = '/usr/share/fonts/opentype/unifont/'
EMOJI = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
EMAP = set(TTFont('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf').getBestCmap())
def load(path):
    out, cur = {}, None
    for l in open(path, encoding='utf-8').read().split('\n'):
        if l.startswith('@@'):
            _, n, x, y, s = l.split(); cur = out[n] = {'x': float(x), 'y': float(y), 'size': float(s), 'lines': []}
        elif cur: cur['lines'].append(l)
    for p in out.values():
        while p['lines'] and not p['lines'][-1].strip(): p['lines'].pop()
        p['cells'] = [cells(l) for l in p['lines']]; p['cols'] = max(c[-1][1]+c[-1][2] for c in p['cells'] if c); p['rows'] = len(p['lines'])
    return out
def cells(line):
    out, col = [], 0
    for i, ch in enumerate(line):
        if ch == '\ufe0f': continue
        if unicodedata.combining(ch) and out: out[-1] = (out[-1][0]+ch, *out[-1][1:]); continue
        vs = line[i+1:i+2] == '\ufe0f'
        wide = ord(ch) in EMAP and (vs or ord(ch) >= 0x1F000 or ch in '☕✨❌')
        out.append((ch, col, 2 if wide else 1, wide)); col += 2 if wide else 1
    return out
class Setter:
    def __init__(self, fontdir):
        self.paths = [D+'DejaVuSansMono-Bold.ttf', D+'DejaVuSansMono.ttf'] + sorted(glob.glob(fontdir+'/**/*.ttf', recursive=True)) + [D+'DejaVuSans.ttf', U+'unifont.otf', U+'unifont_upper.otf']
        self.maps = [set(TTFont(p).getBestCmap()) for p in self.paths]
    @lru_cache(None)
    def font(self, i, px): return ImageFont.truetype(self.paths[i], px)
    def draw(self, piece, px, ink):
        """RGBA image; px is the font size, a cell is .602 x 1.22 em."""
        cw, lh = px*.602, px*1.22
        im = Image.new('RGBA', (round(piece['cols']*cw)+2, round(piece['rows']*lh)+2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for r, row in enumerate(piece['cells']):
            for ch, c, w, emoji in row:
                x, base = c*cw, r*lh + px*.95
                if ch == ' ': continue
                if emoji:
                    g = Image.new('RGBA', (136, 128)); ImageDraw.Draw(g).text((0, 0), ch, font=EMOJI, embedded_color=True)
                    g = g.crop(g.getbbox()); s = min(cw*1.95/g.width, px*1.05/g.height); g = g.resize((max(1, round(g.width*s)), max(1, round(g.height*s))), Image.LANCZOS)
                    im.alpha_composite(g, (round(x+(2*cw-g.width)/2), max(0, round(r*lh+(lh-g.height)/2)))); continue
                f = next((i for i, m in enumerate(self.maps) if ord(ch[0]) in m), None)
                if f is None: raise SystemExit(f'no font has U+{ord(ch[0]):04X}')
                size = px; a = self.font(f, px).getlength(ch[0])
                if a > cw*1.25: size = max(4, int(px*cw*1.25/a))
                d.text((x+cw/2, base), ch, font=self.font(f, size), fill=ink, anchor='ms')
        return im
