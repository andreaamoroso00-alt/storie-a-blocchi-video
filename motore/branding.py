"""Immagine del profilo (800x800) e copertina (2560x1440) del canale Storie a Blocchi."""
import math, random, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import cairocffi as cairo
import engine as E
from engine import box, rrect, avatar, heart, rgb

FONT = "DejaVu Sans"

def outlined(c, text, x, y, size, fill, stroke=(0, 0, 0), lw=None, center=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    w = c.text_extents(text)[4]
    c.move_to(x - w/2 if center else x, y); c.text_path(text)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*stroke); c.set_line_width(lw or size*0.16); c.stroke_preserve()
    c.set_source_rgb(*fill); c.fill()

def stars(c, w, h, n, seed):
    r = random.Random(seed)
    for _ in range(n):
        c.set_source_rgba(1, 1, 1, r.uniform(0.3, 0.9)); s = r.choice([5, 7, 10])
        c.rectangle(r.uniform(0, w), r.uniform(0, h), s, s); c.fill()

def char_at(c, x, ground, scale, **kw):
    """Disegna un avatar con i piedi a quota `ground`."""
    c.save(); c.translate(0, ground - E.GROUND_Y)
    avatar(c, x, scale, kw.pop('shirt'), kw.pop('pants'), kw.pop('t', 0.3), **kw)
    c.restore()


SKINS = ['#ffd140', '#f2c9a0', '#d79b6a', '#8d5a3b', '#7fc97f', '#9aa0a8', '#8fb8ff']
SHIRTS = ['#2b6fd6', '#e85d75', '#3fa66b', '#ffb000', '#7b4fd6', '#111111', '#e04a2f', '#20b2aa', '#ffffff', '#ff7ac8', '#5a3b20', '#2e3440']
PANTS = ['#2e3440', '#3b3b58', '#1f4e8c', '#5a3b20', '#111111', '#4a4a4a', '#6b2e2e']
HAIRS = [None, '#3a2414', '#1f1f1f', '#f5d76e', '#c0392b', '#ff7ac8', '#ffffff', '#5a3015']
HATS = [None, None, 'cilindro', 'corona', 'strega', 'berretto', 'corna', 'casco', 'cappello', 'fiocco', 'antenne', 'aureola']
FACES = ['smile', 'smile', 'glow', 'shock', 'love', 'neutral', 'sad', 'smile']

def head_box(x, ground, s):
    feet = ground
    top_torso = feet - 150*s - 160*s
    head = 110*s
    hy = top_torso - head + 4
    return x - head/2 - 6*s, hy - 10, head + 12*s, head

def hat(c, kind, x, ground, s, col):
    hx, hy, hw, hh = head_box(x, ground, s)
    cx = hx + hw/2
    if kind == 'cilindro':
        box(c, hx - 12*s, hy - 10*s, hw + 24*s, 20*s, (0.1, 0.1, 0.1), 4*s, shade=False)
        box(c, hx + 8*s, hy - 95*s, hw - 16*s, 90*s, (0.12, 0.12, 0.12), 6*s)
        c.set_source_rgb(*col); c.rectangle(hx + 8*s, hy - 30*s, hw - 16*s, 14*s); c.fill()
    elif kind == 'corona':
        c.move_to(hx, hy + 4*s)
        for i, px in enumerate([0, .17, .33, .5, .67, .83, 1]):
            c.line_to(hx + px*hw, hy - (55*s if i % 2 == 0 else 20*s))
        c.line_to(hx + hw, hy + 4*s); c.close_path()
        c.set_source_rgb(1, 0.8, 0.1); c.fill_preserve(); c.set_source_rgba(0, 0, 0, .5); c.set_line_width(4*s); c.stroke()
        for px in (.25, .5, .75):
            c.arc(hx + px*hw, hy - 10*s, 7*s, 0, 2*math.pi); c.set_source_rgb(*col); c.fill()
    elif kind == 'strega':
        box(c, hx - 30*s, hy - 6*s, hw + 60*s, 18*s, (0.2, 0.1, 0.3), 6*s, shade=False)
        c.move_to(hx + 10*s, hy); c.line_to(cx + 30*s, hy - 140*s); c.line_to(hx + hw - 10*s, hy); c.close_path()
        c.set_source_rgb(0.25, 0.12, 0.38); c.fill_preserve(); c.set_source_rgba(0, 0, 0, .5); c.set_line_width(4*s); c.stroke()
    elif kind == 'berretto':
        box(c, hx - 4*s, hy - 30*s, hw + 8*s, 42*s, col, 14*s)
        box(c, cx, hy - 2*s, hw*0.75, 16*s, col, 6*s, shade=False)
    elif kind == 'corna':
        for sgn in (-1, 1):
            bx = cx + sgn*hw*0.35
            c.move_to(bx - 14*s, hy + 6*s); c.line_to(bx + sgn*22*s, hy - 55*s); c.line_to(bx + 14*s, hy + 6*s); c.close_path()
            c.set_source_rgb(0.85, 0.15, 0.15); c.fill()
    elif kind == 'casco':
        box(c, hx - 10*s, hy - 20*s, hw + 20*s, hh*0.75, (0.85, 0.85, 0.9), 26*s)
        c.set_source_rgb(*col); c.rectangle(cx - 10*s, hy - 20*s, 20*s, hh*0.6); c.fill()
    elif kind == 'cappello':
        box(c, hx - 35*s, hy - 4*s, hw + 70*s, 18*s, (0.45, 0.28, 0.12), 8*s, shade=False)
        box(c, hx + 6*s, hy - 50*s, hw - 12*s, 50*s, (0.5, 0.32, 0.15), 10*s)
    elif kind == 'fiocco':
        for sgn in (-1, 1):
            c.move_to(cx, hy - 2*s); c.line_to(cx + sgn*40*s, hy - 30*s); c.line_to(cx + sgn*40*s, hy + 22*s); c.close_path()
            c.set_source_rgb(*col); c.fill()
        box(c, cx - 10*s, hy - 12*s, 20*s, 24*s, col, 4*s, shade=False)
    elif kind == 'antenne':
        for sgn in (-1, 1):
            c.set_source_rgb(0.1, 0.1, 0.1); c.set_line_width(6*s)
            c.move_to(cx + sgn*20*s, hy); c.line_to(cx + sgn*45*s, hy - 60*s); c.stroke()
            c.arc(cx + sgn*45*s, hy - 60*s, 11*s, 0, 2*math.pi); c.set_source_rgb(*col); c.fill()
    elif kind == 'aureola':
        c.save(); c.translate(cx, hy - 30*s); c.scale(1, 0.3)
        c.arc(0, 0, hw*0.45, 0, 2*math.pi); c.restore()
        c.set_source_rgb(1, 0.9, 0.3); c.set_line_width(9*s); c.stroke()

def cape(c, x, ground, s, col):
    top = ground - 150*s - 160*s
    c.move_to(x - 85*s, top + 10*s); c.line_to(x + 85*s, top + 10*s)
    c.line_to(x + 150*s, ground - 10*s); c.line_to(x - 150*s, ground - 10*s); c.close_path()
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgba(0, 0, 0, .4); c.set_line_width(4*s); c.stroke()

def random_char(c, r, x, ground, s):
    shirt = rgb(r.choice(SHIRTS)); pants = rgb(r.choice(PANTS)); skin = rgb(r.choice(SKINS))
    hair = r.choice(HAIRS); hairc = rgb(hair) if hair else None
    face = r.choice(FACES); kind = r.choice(HATS); acc = rgb(r.choice(SHIRTS[:10]))
    if face == 'glow' and r.random() < .6: skin = rgb('#5c5c5c'); shirt = rgb('#111111')
    if r.random() < 0.18: cape(c, x, ground, s, rgb(r.choice(['#6b1d2e', '#2a1f5c', '#111111', '#7b4fd6', '#c0392b'])))
    action = r.choice(['idle', 'idle', 'hug', 'scared', 'idle'])
    char_at(c, x, ground, s, shirt=shirt, pants=pants, face=face, skin=skin,
            hair=None if kind in ('cilindro', 'strega', 'casco', 'cappello', 'berretto') else hairc,
            action=action, facing=r.choice([-1, 1]), t=r.uniform(0, 3))
    if kind: hat(c, kind, x, ground, s, acc)

def profile(path):
    S = 800
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
    g = cairo.RadialGradient(S/2, S/2, 50, S/2, S/2, 560)
    g.add_color_stop_rgb(0, *rgb('#7b4fd6')); g.add_color_stop_rgb(1, *rgb('#1b1442'))
    c.set_source(g); c.paint()
    # raggi
    c.save(); c.translate(S/2, S*0.62)
    for i in range(16):
        c.rotate(2*math.pi/16); c.move_to(0, 0); c.line_to(-60, -700); c.line_to(60, -700); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.06 if i % 2 else 0); c.fill()
    c.restore()
    # omino (testa e busto) in basso
    char_at(c, S/2, S + 390, 1.9, shirt=rgb('#2b6fd6'), pants=rgb('#2e3440'), face='smile', hair=rgb('#3a2414'), action='idle')
    # scritta sopra, dentro il cerchio
    outlined(c, "I RACCONTI", S/2, 200, 92, (1, 1, 1), lw=20)
    outlined(c, "DI CUBO", S/2, 325, 128, (1, 0.86, 0.2), lw=26)
    s.write_to_png(path)

def banner(path, seed=11):
    W, H = 2560, 1440
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    g = cairo.RadialGradient(W/2, 720, 80, W/2, 720, 1500)
    g.add_color_stop_rgb(0, *rgb('#ffcf5a')); g.add_color_stop_rgb(0.35, *rgb('#ff6a5a'))
    g.add_color_stop_rgb(0.7, *rgb('#7b2f8f')); g.add_color_stop_rgb(1, *rgb('#1b1442'))
    c.set_source(g); c.paint()
    c.save(); c.translate(W/2, 720)
    for i in range(28):
        c.rotate(2*math.pi/28); c.move_to(0, 0); c.line_to(-90, -1600); c.line_to(90, -1600); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.07 if i % 2 else 0); c.fill()
    c.restore()
    r = random.Random(seed)
    rows = [(470, 0.42), (600, 0.5), (740, 0.6), (900, 0.72), (1080, 0.86), (1290, 1.02), (1520, 1.2)]
    for ground, sc in rows:
        step = 190 * sc
        x = -r.uniform(0, step)
        while x < W + step:
            random_char(c, r, x + r.uniform(-20, 20)*sc, ground + r.uniform(-25, 25)*sc, sc * r.uniform(0.92, 1.08))
            x += step * r.uniform(0.85, 1.05)
    # protagonista al centro, più grande
    char_at(c, W/2, 1160, 1.35, shirt=rgb('#2b6fd6'), pants=rgb('#2e3440'), face='smile', hair=rgb('#3a2414'), action='idle')
    s.write_to_png(path)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    profile(f'{out}/profilo.png'); banner(f'{out}/copertina.png')
    print('ok')
