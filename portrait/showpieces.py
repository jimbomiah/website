"""Typeset the showpieces on a character grid (emoji take two cells)."""
import glob, math, unicodedata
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
PITCH = 1.12                                  # line spacing, in ems
def is_art(row): return any(ord(c[0][0]) > 0x2000 and not c[3] and c[0] not in '’—' for c in row) or '  ' in ''.join(c[0] for c in row).strip()
class Setter:
    """Sets a showpiece along a gentle arc, so that it follows the brushwork around it."""
    def __init__(self, fontdir):
        self.paths = [D+'DejaVuSansMono-Bold.ttf', D+'DejaVuSansMono.ttf'] + sorted(glob.glob(fontdir+'/**/*.ttf', recursive=True)) + [D+'DejaVuSans.ttf', U+'unifont.otf', U+'unifont_upper.otf', D+'DejaVuSans-Bold.ttf']
        self.maps = [set(TTFont(p).getBestCmap()) for p in self.paths]; self.sans = len(self.paths)-1; self.cache = {}
    @lru_cache(None)
    def font(self, i, px): return ImageFont.truetype(self.paths[i], px)
    def face(self, ch):
        f = next((i for i, m in enumerate(self.maps) if ord(ch) in m), None)
        if f is None: raise SystemExit(f'no font has U+{ord(ch):04X}')
        return f
    def layout(self, p, angle, bend):
        """Adds p['glyphs'] (char, font, em, x, y, angle, emoji) and p['rowpaths'], all in picture units."""
        s = p['size']; rows, v = [], 0.
        for row in p['cells']:
            row = [c for c in row]
            if not any(c[0] != ' ' for c in row): v += s*PITCH*.5; continue
            items, u, art = [], 0., is_art(row)
            for ch, col, w, emoji in row:                      # drawings stay on the grid; prose gets the portrait's own lettering
                f = None if emoji or ch == ' ' else self.face(ch[0]) if art or ord(ch[0]) not in self.maps[self.sans] else self.sans
                a = w*.602 if art else 1.2 if emoji else .35 if ch == ' ' else self.font(self.sans, 100).getlength(ch[0])/100
                if ch != ' ': items.append((ch, f, u+a*s/2 if not art else (col+w/2)*.602*s, emoji))
                u += a*s
            rows.append((items, v+s*PITCH/2, items[0][2]-s*1.0, items[-1][2]+s*(1.3 if items[-1][3] else 1.0))); v += s*PITCH
        W, H = max(r[3] for r in rows), v; p['w'], p['h'] = W, H
        k = bend/max(W, 1)                                     # total turn over the piece's width
        def at(u, vv):
            t = angle+k*u
            x, y = (u*math.cos(angle), u*math.sin(angle)) if abs(k) < 1e-6 else ((math.sin(t)-math.sin(angle))/k, (math.cos(angle)-math.cos(t))/k)
            return p['x']+x-vv*math.sin(t), p['y']+y+vv*math.cos(t), t
        p['glyphs'], p['rowpaths'] = [], []
        for items, vv, a, b in rows:
            vv -= H/2
            for ch, f, u, emoji in items: p['glyphs'].append((ch, f, s, *at(u-W/2, vv), emoji))
            p['rowpaths'].append([at(a-W/2+(b-a)*q/24, vv)[:2] for q in range(25)])
    def stamp(self, ch, f, px, t, emoji, bold=0):
        """Mask (or colour emoji) for one glyph, rotated; its centre line sits at the middle."""
        key = (ch, f, px, round(math.degrees(t)*2), emoji, bold)
        if key in self.cache: return self.cache[key]
        n = px*3
        if emoji:
            g = Image.new('RGBA', (136, 128)); ImageDraw.Draw(g).text((0, 0), ch, font=EMOJI, embedded_color=True)
            g = g.crop(g.getbbox()); z = min(px*1.12/g.width, px*1.0/g.height); g = g.resize((max(1, round(g.width*z)), max(1, round(g.height*z))), Image.LANCZOS)
            c = Image.new('RGBA', (n, n)); c.paste(g, ((n-g.width)//2, (n-g.height)//2))
        else:
            size, w = px, self.font(f, px).getlength(ch[0])
            if f != self.sans and w > px*.76: size = max(4, int(px*px*.76/w))
            c = Image.new('L', (n, n)); ImageDraw.Draw(c).text((n/2, n/2+px*.33), ch, font=self.font(f, size), fill=255, anchor='ms', stroke_width=bold)
        self.cache[key] = c.rotate(-key[3]/2, Image.BICUBIC); return self.cache[key]
