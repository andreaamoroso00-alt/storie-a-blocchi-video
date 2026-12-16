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

def profile(path):
    S = 800
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
    # sfondo diviso: notte (horror) a sinistra, rosa (amore) a destra
    g = cairo.LinearGradient(0, 0, S, S)
    g.add_color_stop_rgb(0, *rgb('#1b1442')); g.add_color_stop_rgb(0.5, *rgb('#4a2a8a')); g.add_color_stop_rgb(1, *rgb('#ff5c8a'))
    c.set_source(g); c.paint()
    stars(c, S*0.5, S*0.6, 25, 4)
    for hx, hy, hs in ((640, 150, 70), (700, 300, 50), (580, 80, 40)):
        heart(c, hx, hy, hs, 0.85)
    # personaggio grande (testa e busto)
    char_at(c, S/2, S + 330, 2.25, shirt=rgb('#2b6fd6'), pants=rgb('#2e3440'), face='smile', hair=rgb('#3a2414'))
    # libro aperto in basso
    c.save(); c.translate(S/2, 700)
    for side in (-1, 1):
        rrect(c, -10 if side > 0 else -250, -60, 260, 120, 12)
        c.set_source_rgb(1, 0.97, 0.88); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.5); c.set_line_width(6); c.stroke()
        c.set_source_rgba(0, 0, 0, 0.25)
        for k in range(3):
            c.rectangle(-220 + (side > 0) * 240, -30 + k*28, 180, 8); c.fill()
    c.restore()
    s.write_to_png(path)

def banner(path):
    W, H = 2560, 1440
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0.0, *rgb('#0b0c22')); g.add_color_stop_rgb(0.30, *rgb('#2a1f5c'))
    g.add_color_stop_rgb(0.55, *rgb('#7a3f8f')); g.add_color_stop_rgb(0.78, *rgb('#ff7a8a'))
    g.add_color_stop_rgb(1.0, *rgb('#ffb36b'))
    c.set_source(g); c.paint()
    stars(c, W*0.45, H, 140, 7)
    ground = 905
    c.set_source_rgb(*rgb('#2f6a33')); c.rectangle(0, ground, W, H - ground); c.fill()
    c.set_source_rgba(1, 1, 1, 0.12); c.rectangle(0, ground, W, 8); c.fill()
    for row, y in enumerate(range(ground + 40, H, 80)):
        for x in range(20 + (row % 2)*40, W, 80):
            c.arc(x, y, 16, 0, 2*math.pi); c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    # sinistra: casa infestata, luna, fantasma
    box(c, 70, 560, 90, 90, (0.95, 0.95, 0.85), 10, shade=False)
    c.save(); c.translate(0, ground - E.GROUND_Y); E.house(c, 190, w=250, h=230, lit=True); c.restore()
    char_at(c, 520, ground, 0.75, shirt=rgb('#111111'), pants=rgb('#111111'), face='glow', skin=rgb('#5c5c5c'))
    # destra: coppia con cuori
    char_at(c, 2090, ground, 0.75, shirt=rgb('#e85d75'), pants=rgb('#3b3b58'), face='love', hair=rgb('#5a3015'), action='hug')
    char_at(c, 2270, ground, 0.75, shirt=rgb('#3fa66b'), pants=rgb('#2e3440'), face='love', hair=rgb('#1f1f1f'), action='hug', facing=-1)
    for hx, hy, hs in ((2180, 540, 60), (2130, 515, 36), (2240, 505, 40)):
        heart(c, hx, hy, hs, 0.9)
    char_at(c, 2460, ground, 0.6, shirt=rgb('#ffb000'), pants=rgb('#2b6fd6'), face='shock', action='scared', t=0.1)
    # titolo nella zona sicura
    rrect(c, 640, 560, 1280, 320, 40); c.set_source_rgba(0, 0, 0, 0.5); c.fill()
    outlined(c, "STORIE A BLOCCHI", W/2, 700, 120, (1, 0.86, 0.2), lw=22)
    outlined(c, "3 storie nuove ogni giorno", W/2, 785, 58, (1, 1, 1), lw=11)
    outlined(c, "horror \u00b7 amore \u00b7 risate \u00b7 misteri", W/2, 850, 44, (1, 0.82, 0.88), lw=9)
    s.write_to_png(path)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    profile(f'{out}/profilo.png'); banner(f'{out}/copertina.png')
    print('ok')
