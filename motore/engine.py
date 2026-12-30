"""Motore Shorts a blocchi: da una storia JSON a un MP4 verticale 1080x1920 con musica generata.
Uso: python3 engine.py storia.json output.mp4
"""
import json, math, random, subprocess, sys, wave
import numpy as np
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
FONT = "DejaVu Sans"
GROUND_Y = 1380

SKIN = (1.0, 0.82, 0.25)

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))

def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi/2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi/2)
    c.arc(x + r, y + h - r, r, math.pi/2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5*math.pi)
    c.close_path()

def box(c, x, y, w, h, col, r=8, shade=True):
    rrect(c, x, y, w, h, r)
    c.set_source_rgb(*col); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(4); c.stroke()
    if shade:
        rrect(c, x + w*0.62, y + 4, w*0.38 - 4, h - 8, max(2, r-4))
        c.set_source_rgba(0, 0, 0, 0.12); c.fill()

# ---------------- sfondi ----------------
def sky(c, top, bottom, stars=False, seed=1):
    g = cairo.LinearGradient(0, 0, 0, GROUND_Y)
    g.add_color_stop_rgb(0, *rgb(top)); g.add_color_stop_rgb(1, *rgb(bottom))
    c.set_source(g); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    if stars:
        rnd = random.Random(seed)
        for _ in range(90):
            c.set_source_rgba(1, 1, 1, rnd.uniform(0.3, 0.9))
            s = rnd.choice([4, 6, 8])
            c.rectangle(rnd.uniform(0, W), rnd.uniform(0, GROUND_Y*0.7), s, s); c.fill()

def baseplate(c, col):
    base = rgb(col)
    c.set_source_rgb(*base); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    c.set_source_rgba(1, 1, 1, 0.10); c.rectangle(0, GROUND_Y, W, 10); c.fill()
    for row, y in enumerate(range(GROUND_Y + 50, H, 90)):
        for x in range(30 + (row % 2) * 45, W, 90):
            c.arc(x, y, 18, 0, 2*math.pi)
            c.set_source_rgba(0, 0, 0, 0.18); c.fill()
            c.arc(x - 3, y - 3, 15, 0, 2*math.pi)
            c.set_source_rgba(1, 1, 1, 0.10); c.fill()

def moon(c, x, y, r=90):
    c.set_source_rgba(1, 1, 0.9, 0.15); c.rectangle(x - r*1.5, y - r*1.5, r*3, r*3); c.fill()
    box(c, x - r, y - r, 2*r, 2*r, (0.95, 0.95, 0.85), 14, shade=False)

def sun(c, x, y, r=90):
    c.set_source_rgba(1, 0.9, 0.3, 0.25); c.rectangle(x - r*1.5, y - r*1.5, r*3, r*3); c.fill()
    box(c, x - r, y - r, 2*r, 2*r, (1, 0.85, 0.2), 14, shade=False)

def tree(c, x, night=False):
    k = 0.55 if night else 1
    box(c, x - 25, GROUND_Y - 220, 50, 220, (0.45*k, 0.28*k, 0.15*k), 4)
    box(c, x - 110, GROUND_Y - 420, 220, 220, (0.2*k, 0.55*k, 0.2*k), 10)

def house(c, x, w=560, h=440, col='#8a4b2a', lit=True, night=True):
    y = GROUND_Y - h
    box(c, x, y, w, h, rgb(col), 6)
    # tetto a gradini
    for i in range(5):
        box(c, x - 30 + i*40, y - 60 - i*60 + 60, w + 60 - i*80, 62, (0.35, 0.12, 0.1), 4, shade=False)
    box(c, x + w/2 - 60, GROUND_Y - 220, 120, 220, (0.25, 0.15, 0.08), 4)
    win = (1, 0.85, 0.4) if lit else (0.1, 0.12, 0.18)
    for wx in (x + 50, x + w - 170):
        box(c, wx, y + 80, 120, 110, win, 4, shade=False)

def interior(c, wall='#3b3350', floor='#5a3d26', lamp=True):
    c.set_source_rgb(*rgb(wall)); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    for y in range(0, GROUND_Y, 160):
        c.set_source_rgba(0, 0, 0, 0.12); c.rectangle(0, y, W, 6); c.fill()
    c.set_source_rgb(*rgb(floor)); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    for x in range(0, W, 180):
        c.set_source_rgba(0, 0, 0, 0.2); c.rectangle(x, GROUND_Y, 6, H - GROUND_Y); c.fill()
    box(c, 140, 380, 260, 300, (0.08, 0.1, 0.2), 6, shade=False)  # finestra
    c.set_source_rgba(0.5, 0.6, 1, 0.5); c.rectangle(268, 380, 6, 300); c.fill()
    box(c, 700, GROUND_Y - 520, 200, 520, (0.28, 0.17, 0.08), 6)  # porta/armadio
    if lamp:
        c.set_source_rgba(0.1, 0.1, 0.1, 1); c.rectangle(W/2 - 3, 0, 6, 200); c.fill()
        box(c, W/2 - 50, 200, 100, 60, (1, 0.9, 0.5), 10, shade=False)

def classroom(c):
    interior(c, wall='#cfe3d4', floor='#b98a5a', lamp=False)
    box(c, 140, 300, 800, 380, (0.12, 0.3, 0.2), 8, shade=False)  # lavagna
    c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(6)
    c.move_to(200, 400); c.line_to(420, 400); c.move_to(200, 470); c.line_to(560, 470); c.stroke()
    for x in (120, 620):
        box(c, x, GROUND_Y - 200, 340, 40, (0.6, 0.4, 0.2), 4)
        box(c, x + 20, GROUND_Y - 160, 30, 160, (0.4, 0.4, 0.45), 3)
        box(c, x + 290, GROUND_Y - 160, 30, 160, (0.4, 0.4, 0.45), 3)

BACKGROUNDS = {}
def bg(name):
    def deco(f):
        BACKGROUNDS[name] = f; return f
    return deco

@bg('notte_baseplate')
def _(c):
    sky(c, '#05060f', '#1c2340', stars=True); moon(c, 820, 720); baseplate(c, '#2f4a2f')
    tree(c, 150, night=True); tree(c, 960, night=True)

@bg('casa_notte')
def _(c):
    sky(c, '#05060f', '#1c2340', stars=True, seed=3); moon(c, 180, 300, 70); baseplate(c, '#2f4a2f')
    house(c, 260, lit=True); tree(c, 110, night=True)

@bg('interno_buio')
def _(c):
    interior(c)

@bg('parco_giorno')
def _(c):
    sky(c, '#5ab4ff', '#cdeaff'); sun(c, 860, 300); baseplate(c, '#4caf50')
    tree(c, 160); tree(c, 900)
    for cx in (300, 640):
        box(c, cx, 420 + (cx % 7)*10, 220, 70, (1, 1, 1), 30, shade=False)

@bg('scuola')
def _(c):
    classroom(c)

@bg('tramonto')
def _(c):
    sky(c, '#ff7a59', '#ffd38a'); sun(c, W/2, 1000, 120); baseplate(c, '#3e7d3a')
    tree(c, 130); tree(c, 950)

@bg('spiaggia')
def _(c):
    # cielo arancio del tardo pomeriggio, mare a blocchi e sabbia
    sky(c, '#ff9a5a', '#ffe0a8'); sun(c, 800, 620, 95)
    sea_top = 900
    c.set_source_rgb(*rgb('#1f6fb2')); c.rectangle(0, sea_top, W, GROUND_Y - sea_top); c.fill()
    for row, y in enumerate(range(sea_top + 30, GROUND_Y, 70)):
        for x in range(20 + (row % 2) * 60, W, 140):
            c.set_source_rgba(1, 1, 1, 0.22); c.rectangle(x, y, 70, 10); c.fill()
    c.set_source_rgba(1, 0.85, 0.5, 0.35); c.rectangle(740, sea_top, 120, GROUND_Y - sea_top); c.fill()
    # isoletta lontana all'orizzonte
    box(c, 230, sea_top - 40, 180, 50, (0.85, 0.75, 0.45), 6, shade=False)
    box(c, 290, sea_top - 120, 26, 85, (0.45, 0.28, 0.15), 3, shade=False)
    box(c, 245, sea_top - 160, 115, 55, (0.2, 0.55, 0.25), 8, shade=False)
    baseplate(c, '#e8c77a')
    box(c, 60, GROUND_Y - 70, 120, 70, (0.55, 0.55, 0.6), 8)  # scoglio

@bg('isola')
def _(c):
    # piccola isola al tramonto: mare a blocchi sul fondo, palme, vecchia tenda a gradini
    sky(c, '#ff8a5c', '#ffd59a'); sun(c, 180, 760, 85)
    sea_top = 980
    c.set_source_rgb(*rgb('#1f6fb2')); c.rectangle(0, sea_top, W, GROUND_Y - sea_top); c.fill()
    for row, y in enumerate(range(sea_top + 25, GROUND_Y - 120, 60)):
        for x in range(10 + (row % 2) * 60, W, 140):
            c.set_source_rgba(1, 1, 1, 0.22); c.rectangle(x, y, 70, 10); c.fill()
    box(c, -20, GROUND_Y - 130, W + 40, 140, (0.91, 0.78, 0.48), 10, shade=False)  # riva
    for px, ph in ((120, 520), (960, 460)):  # palme
        for i in range(6):
            box(c, px - 22 + (i % 2) * 6, GROUND_Y - 90 - (i + 1) * ph / 6, 44, ph / 6 + 4, (0.5, 0.32, 0.17), 4, shade=False)
        top = GROUND_Y - 90 - ph
        for dx, dy, w_ in ((-150, 10, 160), (0, -30, 150), (110, 10, 160), (-60, -60, 120)):
            box(c, px + dx - 20, top + dy, w_, 50, (0.18, 0.55, 0.22), 10)
    # vecchia tenda a gradini (tela scolorita)
    tx, ty = 600, GROUND_Y - 60
    for i in range(5):
        w_ = 300 - i*56
        box(c, tx + i*28, ty - (i + 1)*56, w_, 58, (0.62, 0.55, 0.38), 4, shade=False)
    box(c, tx + 120, ty - 120, 60, 120, (0.2, 0.15, 0.1), 4, shade=False)
    baseplate(c, '#e8c77a')

def _ascensore(c, speciale=13):
    # cabina metallica a pannelli, pulsantiera a destra con il misterioso tasto speciale (13, o 14 dal 27/12)
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0, *rgb('#5d6470')); g.add_color_stop_rgb(0.5, *rgb('#8a929e')); g.add_color_stop_rgb(1, *rgb('#5d6470'))
    c.set_source(g); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    for x in range(0, W, 270):
        c.set_source_rgba(0, 0, 0, 0.25); c.rectangle(x, 0, 8, GROUND_Y); c.fill()
        c.set_source_rgba(1, 1, 1, 0.12); c.rectangle(x + 8, 0, 4, GROUND_Y); c.fill()
    c.set_source_rgba(0, 0, 0, 0.3); c.rectangle(0, 980, W, 14); c.fill()  # corrimano
    c.set_source_rgba(0.85, 0.85, 0.85, 1); c.rectangle(0, 970, W, 12); c.fill()
    # luce al soffitto
    box(c, W/2 - 220, 0, 440, 40, (1, 0.97, 0.85), 6, shade=False)
    # display del piano
    box(c, 840, 500, 190, 80, (0.05, 0.05, 0.05), 8, shade=False)
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(54)
    c.set_source_rgb(1, 0.3, 0.2); c.move_to(893, 560); c.show_text('--')
    # pulsantiera
    box(c, 840, 610, 190, 380, (0.25, 0.27, 0.3), 10)
    c.set_font_size(28)
    n = 1
    for row in range(6, -1, -1):
        for col in range(2):
            if n > 13: break
            bx, by = 862 + col*80, 630 + row*50
            is13 = n == 13
            t = str(speciale) if is13 else str(n)
            box(c, bx, by, 66, 40, (0.95, 0.55, 0.1) if is13 else (0.75, 0.77, 0.8), 8, shade=False)
            c.set_source_rgb(0.1, 0.1, 0.1)
            tw = c.text_extents(t)[4]
            c.move_to(bx + 33 - tw/2, by + 30); c.show_text(t)
            n += 1
    # pavimento a lastre
    c.set_source_rgb(*rgb('#3a3d44')); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    for x in range(0, W, 135):
        c.set_source_rgba(1, 1, 1, 0.08); c.rectangle(x, GROUND_Y, 4, H - GROUND_Y); c.fill()
    for y in range(GROUND_Y, H, 135):
        c.set_source_rgba(1, 1, 1, 0.08); c.rectangle(0, y, W, 4); c.fill()

@bg('ascensore')
def _(c):
    _ascensore(c, 13)

@bg('ascensore_14')
def _(c):
    # aggiunto il 27/12: il tasto 13 è sparito, al suo posto c'è il 14
    _ascensore(c, 14)

@bg('cucina')
def _(c):
    # cucina di casa la sera di Natale: piastrelle, finestra con neve, piano cottura, alberello a blocchi
    c.set_source_rgb(*rgb('#f3e3c3')); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    for y in range(GROUND_Y - 420, GROUND_Y, 70):  # piastrelle
        for x in range(0, W, 70):
            c.set_source_rgba(0, 0, 0, 0.06); c.rectangle(x, y, 66, 66); c.fill()
    # finestra notturna con neve
    box(c, 90, 520, 300, 300, (0.09, 0.12, 0.25), 6, shade=False)
    rnd = random.Random(7)
    for _ in range(40):
        c.set_source_rgba(1, 1, 1, 0.85); s = rnd.choice([6, 8, 10])
        c.rectangle(rnd.uniform(100, 380), rnd.uniform(530, 810), s, s); c.fill()
    c.set_source_rgba(0.95, 0.95, 0.95, 1); c.rectangle(236, 520, 8, 300); c.fill(); c.rectangle(90, 666, 300, 8); c.fill()
    # festone di lucine sopra la finestra e lungo la parete
    cols = [(1, 0.25, 0.25), (1, 0.85, 0.2), (0.3, 0.8, 0.35), (0.3, 0.6, 1)]
    for i, x in enumerate(range(60, W, 70)):
        c.set_source_rgb(*cols[i % 4]); c.rectangle(x, 470 + (i % 2) * 14, 22, 22); c.fill()
    # mobili bassi e piano cottura
    box(c, -10, GROUND_Y - 300, 760, 300, (0.55, 0.36, 0.2), 6)
    box(c, -10, GROUND_Y - 320, 760, 30, (0.85, 0.85, 0.82), 4, shade=False)
    box(c, 430, GROUND_Y - 260, 260, 200, (0.15, 0.15, 0.17), 6, shade=False)  # forno
    box(c, 455, GROUND_Y - 235, 210, 120, (0.95, 0.55, 0.2), 6, shade=False)
    for x in (80, 250):  # pentole
        box(c, x, GROUND_Y - 410, 130, 90, (0.7, 0.72, 0.75), 8)
        box(c, x + 50, GROUND_Y - 430, 30, 22, (0.3, 0.3, 0.3), 4, shade=False)
    # alberello di Natale a blocchi a destra
    tx = 900
    box(c, tx - 22, GROUND_Y - 110, 44, 110, (0.45, 0.28, 0.15), 4)
    for i, w_ in enumerate((300, 240, 180, 120)):
        box(c, tx - w_/2, GROUND_Y - 200 - i*110, w_, 120, (0.12, 0.5, 0.22), 8)
    for i, (dx, dy) in enumerate(((-90, -170), (60, -230), (-40, -300), (50, -390), (-20, -470))):
        c.set_source_rgb(*cols[i % 4]); c.rectangle(tx + dx, GROUND_Y + dy, 26, 26); c.fill()
    box(c, tx - 32, GROUND_Y - 590, 64, 64, (1, 0.85, 0.2), 10, shade=False)  # stella
    # pavimento a scacchi
    c.set_source_rgb(*rgb('#d9d4cc')); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    for row, y in enumerate(range(GROUND_Y, H, 90)):
        for x in range((row % 2) * 90, W, 180):
            c.set_source_rgba(0.35, 0.1, 0.1, 0.35); c.rectangle(x, y, 90, 90); c.fill()

@bg('neve_notte')
def _(c):
    # giardino innevato di notte: casa illuminata col tetto bianco, camino, abeti con la neve, fiocchi
    sky(c, '#060a1a', '#27365e', stars=True, seed=11); moon(c, 170, 260, 65)
    house(c, 300, w=520, h=420, col='#7a4a32', lit=True)
    y = GROUND_Y - 420
    box(c, 300 + 520 - 140, y - 250, 70, 150, (0.45, 0.2, 0.15), 4)  # camino
    box(c, 300 + 520 - 150, y - 262, 90, 26, (0.96, 0.97, 1), 6, shade=False)
    for i in range(5):  # neve sul tetto a gradini
        box(c, 300 - 30 + i*40, y - i*60 - 6, 520 + 60 - i*80, 18, (0.96, 0.97, 1), 6, shade=False)
    for tx in (110, 980):  # abeti innevati
        box(c, tx - 20, GROUND_Y - 120, 40, 120, (0.3, 0.2, 0.12), 4)
        for i, w_ in enumerate((220, 170, 120)):
            box(c, tx - w_/2, GROUND_Y - 210 - i*100, w_, 110, (0.1, 0.32, 0.2), 8)
            box(c, tx - w_/2 + 8, GROUND_Y - 210 - i*100, w_ - 16, 20, (0.95, 0.96, 1), 6, shade=False)
    rnd = random.Random(5)
    for _ in range(70):
        c.set_source_rgba(1, 1, 1, rnd.uniform(0.5, 0.95)); s = rnd.choice([6, 8, 10])
        c.rectangle(rnd.uniform(0, W), rnd.uniform(0, GROUND_Y - 40), s, s); c.fill()
    baseplate(c, '#dfe8f2')

def _grotta(c, uovo=True):
    # grotta calda sotto la scuola: roccia a blocchi, cristalli luminosi, scala e nido con uovo gigante
    g = cairo.LinearGradient(0, 0, 0, GROUND_Y)
    g.add_color_stop_rgb(0, *rgb('#2a1e33')); g.add_color_stop_rgb(1, *rgb('#7a4038'))
    c.set_source(g); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    rnd = random.Random(21)
    for row, y in enumerate(range(0, GROUND_Y, 120)):  # parete di blocchi
        for x in range(-60 * (row % 2), W, 120):
            c.set_source_rgba(0, 0, 0, rnd.uniform(0.04, 0.2)); c.rectangle(x + 3, y + 3, 114, 114); c.fill()
    for i, x in enumerate(range(0, W, 120)):  # stalattiti
        h_ = (150, 90, 210, 120, 60, 170, 100, 230, 130)[i % 9]
        box(c, x, -10, 120, h_, (0.17, 0.12, 0.2), 6, shade=False)
        box(c, x + 30, h_ - 20, 60, 70, (0.17, 0.12, 0.2), 6, shade=False)
    for i in range(6):  # scala che scende dalla botola
        box(c, -20, GROUND_Y - 70*(i + 1), 330 - i*50, 72, (0.42, 0.34, 0.36), 4, shade=False)
    for x, y, h_, col in ((420, 760, 110, (0.3, 0.9, 0.9)), (980, 640, 130, (1, 0.6, 0.25)), (150, 620, 100, (1, 0.6, 0.25)), (690, 560, 90, (0.3, 0.9, 0.9))):
        c.set_source_rgba(*col, 0.18); c.rectangle(x - 60, y - 40, 150, h_ + 80); c.fill()
        box(c, x, y, 34, h_, col, 8); box(c, x - 26, y + 40, 26, h_ - 40, col, 6)
    nx = 800
    if uovo:
        c.set_source_rgba(1, 0.65, 0.2, 0.22); c.rectangle(nx - 220, GROUND_Y - 500, 440, 500); c.fill()
        for dy, w_ in ((420, 130), (360, 210), (290, 270), (210, 300), (130, 280)):  # uovo a gradini
            box(c, nx - w_/2, GROUND_Y - dy, w_, 90, (0.35, 0.72, 0.5), 14, shade=False)
        for dx, dy in ((-80, 310), (40, 360), (70, 230), (-30, 220), (-100, 190)):
            box(c, nx + dx, GROUND_Y - dy, 44, 44, (1, 0.8, 0.35), 8, shade=False)
    for i, dx in enumerate((-230, -150, -70, 10, 90, 160)):  # nido di pietre
        box(c, nx + dx, GROUND_Y - 80 - (i % 2)*14, 90, 96, (0.38, 0.28, 0.27), 12)
    baseplate(c, '#5a3a35')

@bg('grotta')
def _(c):
    # aggiunto il 29/12
    _grotta(c, True)

@bg('cameretta')
def _(c):
    # aggiunto il 30/12: cameretta di giorno con letto, finestra col sole, scaffale e tappeto
    c.set_source_rgb(*rgb('#8ec9d6')); c.rectangle(0, 0, W, GROUND_Y); c.fill()
    for x in range(0, W, 120):  # carta da parati a righe
        c.set_source_rgba(1, 1, 1, 0.13); c.rectangle(x, 0, 60, GROUND_Y); c.fill()
    box(c, 110, 560, 320, 320, (1, 1, 1), 8, shade=False)  # finestra
    box(c, 130, 580, 280, 280, rgb('#bfe6ff'), 4, shade=False)
    box(c, 300, 610, 76, 76, (1, 0.85, 0.2), 10, shade=False)
    box(c, 150, 760, 130, 44, (1, 1, 1), 16, shade=False)
    c.set_source_rgb(1, 1, 1); c.rectangle(264, 580, 12, 280); c.fill(); c.rectangle(130, 714, 280, 12); c.fill()
    box(c, 600, 720, 380, 26, (0.6, 0.4, 0.22), 4, shade=False)  # scaffale con libri e cubo
    for i, col in enumerate(('#e53935', '#fdd835', '#43a047', '#3949ab', '#fb8c00')):
        box(c, 620 + i*42, 720 - 110 - (i % 3)*14, 38, 110 + (i % 3)*14, rgb(col), 4)
    box(c, 870, 640, 80, 80, rgb('#ab47bc'), 8)
    box(c, 640, GROUND_Y - 330, 40, 330, (0.5, 0.32, 0.17), 6)  # letto
    box(c, 660, GROUND_Y - 150, 440, 110, (0.55, 0.36, 0.2), 6)
    box(c, 680, GROUND_Y - 215, 420, 80, rgb('#5c6bc0'), 14)
    box(c, 690, GROUND_Y - 255, 130, 60, (1, 1, 1), 18, shade=False)
    c.set_source_rgb(*rgb('#c69462')); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    for x in range(0, W, 180):
        c.set_source_rgba(0, 0, 0, 0.15); c.rectangle(x, GROUND_Y, 6, H - GROUND_Y); c.fill()
    box(c, 140, GROUND_Y + 40, 620, 90, rgb('#ef9a9a'), 30, shade=False)  # tappeto

@bg('grotta_vuota')
def _(c):
    # aggiunto il 30/12: nido senza uovo (serie J)
    _grotta(c, False)

def _stazione(c, treno=False):
    # aggiunto il 30/12: vecchia stazione di notte con pensilina, orologio fermo alle 3:33 e (variante) treno illuminato
    sky(c, '#070b1c', '#2b3560', stars=True, seed=33); moon(c, 170, 480, 60)
    if treno:
        box(c, 330, GROUND_Y - 560, 800, 500, (0.55, 0.12, 0.14), 16)
        c.set_source_rgb(*rgb('#e0c36a')); c.rectangle(330, GROUND_Y - 220, 750, 22); c.fill()
        for x in (380, 780, 960):
            c.set_source_rgba(1, 0.85, 0.4, 0.25); c.rectangle(x - 24, GROUND_Y - 514, 178, 218); c.fill()
            box(c, x, GROUND_Y - 490, 130, 170, (1, 0.88, 0.5), 10, shade=False)
        box(c, 560, GROUND_Y - 500, 170, 440, (0.35, 0.07, 0.09), 8)  # porta
        box(c, 595, GROUND_Y - 460, 100, 150, (1, 0.88, 0.5), 8, shade=False)
        for x in range(360, W, 150):
            box(c, x, GROUND_Y - 70, 90, 70, (0.12, 0.12, 0.14), 30, shade=False)
    else:
        box(c, 420, GROUND_Y - 470, 700, 470, (0.42, 0.34, 0.33), 6)
        for x in (470, 880):
            box(c, x, GROUND_Y - 360, 150, 170, (0.08, 0.09, 0.14), 6, shade=False)
            c.set_source_rgb(0.3, 0.2, 0.12); c.rectangle(x - 10, GROUND_Y - 300, 170, 24); c.fill()
        box(c, 680, GROUND_Y - 330, 150, 330, (0.22, 0.14, 0.1), 6)
    box(c, -20, GROUND_Y - 660, W + 40, 50, (0.2, 0.22, 0.27), 4, shade=False)  # pensilina
    for x in range(0, W, 90):
        box(c, x, GROUND_Y - 612, 46, 26, (0.27, 0.3, 0.36), 4, shade=False)
    box(c, 60, GROUND_Y - 612, 34, 612, (0.2, 0.22, 0.27), 4)
    c.set_source_rgb(0.2, 0.22, 0.27); c.rectangle(236, GROUND_Y - 612, 8, 60); c.fill()
    box(c, 165, GROUND_Y - 560, 150, 84, (0.05, 0.05, 0.07), 10, shade=False)  # orologio
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(48)
    c.set_source_rgb(1, 0.65, 0.2); c.move_to(182, GROUND_Y - 500); c.show_text('3:33')
    c.set_source_rgb(*rgb('#4a4f5c')); c.rectangle(0, GROUND_Y, W, H - GROUND_Y); c.fill()
    c.set_source_rgb(*rgb('#e6c229')); c.rectangle(0, GROUND_Y + 24, W, 18); c.fill()
    for x in range(0, W, 135):
        c.set_source_rgba(0, 0, 0, 0.18); c.rectangle(x, GROUND_Y + 42, 5, H - GROUND_Y); c.fill()

@bg('stazione')
def _(c):
    _stazione(c, False)

@bg('stazione_treno')
def _(c):
    _stazione(c, True)

# ---------------- personaggi ----------------
def avatar(c, x, scale, shirt, pants, t, action='idle', face='smile', facing=1, alpha=1.0, skin=SKIN, hair=None):
    s = scale
    bob = 0
    swing = 0
    if action == 'walk':
        swing = math.sin(t * 10) * 0.5; bob = abs(math.sin(t * 10)) * 8
    elif action == 'run':
        swing = math.sin(t * 16) * 0.8; bob = abs(math.sin(t * 16)) * 14
    elif action == 'scared':
        x += math.sin(t * 60) * 4
    elif action == 'jump':
        bob = abs(math.sin(t * 5)) * 120
    elif action == 'wave':
        pass
    c.push_group()
    feet = GROUND_Y - bob
    leg_h, leg_w = 150*s, 62*s
    torso_h, torso_w = 160*s, 130*s
    arm_w, arm_h = 60*s, 155*s
    head = 110*s
    top_torso = feet - leg_h - torso_h

    def limb(px, py, w, h, ang, col):
        c.save(); c.translate(px, py); c.rotate(ang)
        box(c, -w/2, 0, w, h, col, 6*s); c.restore()

    limb(x - torso_w/4, feet - leg_h, leg_w, leg_h, swing, pants)
    limb(x + torso_w/4, feet - leg_h, leg_w, leg_h, -swing, pants)
    arm_l = -swing
    arm_r = swing
    if action == 'scared':
        arm_l, arm_r = -2.6, 2.6
    if action == 'wave':
        arm_r = -2.6 + math.sin(t * 12) * 0.4
    if action == 'hug':
        arm_l, arm_r = -1.2, 1.2
    limb(x - torso_w/2 - arm_w/2, top_torso + 6*s, arm_w, arm_h, arm_l, skin)
    limb(x + torso_w/2 + arm_w/2, top_torso + 6*s, arm_w, arm_h, arm_r, skin)
    box(c, x - torso_w/2, top_torso, torso_w, torso_h, shirt, 6*s)
    hy = top_torso - head + 4
    box(c, x - head/2 - 6*s, hy - 10, head + 12*s, head, skin, 22*s)
    if hair:
        box(c, x - head/2 - 10*s, hy - 22, head + 20*s, 38*s, hair, 10*s, shade=False)
    # faccia
    ex = x + facing * 8 * s
    c.set_source_rgb(0.08, 0.08, 0.08)
    if face == 'glow':
        c.set_source_rgb(1, 0.1, 0.1)
    eye_h = 18*s if face != 'shock' else 26*s
    if face == 'shock':
        for dx in (-24*s, 24*s):
            c.arc(ex + dx, hy + 38*s, 12*s, 0, 2*math.pi); c.fill()
    else:
        for dx in (-24*s, 24*s):
            rrect(c, ex + dx - 6*s, hy + 28*s, 12*s, eye_h, 5*s); c.fill()
    c.set_line_width(6*s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if face in ('smile', 'love'):
        c.arc(ex, hy + 55*s, 26*s, 0.2*math.pi, 0.8*math.pi); c.stroke()
    elif face == 'sad':
        c.arc(ex, hy + 90*s, 24*s, 1.2*math.pi, 1.8*math.pi); c.stroke()
    elif face == 'shock':
        c.arc(ex, hy + 78*s, 12*s, 0, 2*math.pi); c.fill()
    elif face == 'neutral':
        c.move_to(ex - 20*s, hy + 74*s); c.line_to(ex + 20*s, hy + 74*s); c.stroke()
    if face == 'love':
        c.set_source_rgba(1, 0.4, 0.5, 0.6)
        for dx in (-42*s, 42*s):
            c.arc(ex + dx, hy + 62*s, 10*s, 0, 2*math.pi); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(alpha)

def heart(c, x, y, size, a):
    c.save(); c.translate(x, y); c.scale(size/100, size/100)
    c.move_to(0, 30); c.curve_to(0, 0, -50, 0, -50, 30); c.curve_to(-50, 60, 0, 80, 0, 100)
    c.curve_to(0, 80, 50, 60, 50, 30); c.curve_to(50, 0, 0, 0, 0, 30)
    c.set_source_rgba(1, 0.25, 0.4, a); c.fill(); c.restore()

# ---------------- testo e interfaccia ----------------
def wrap(c, text, size, maxw):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    words, lines, cur = text.split(), [], ''
    for w_ in words:
        test = (cur + ' ' + w_).strip()
        if c.text_extents(test)[4] > maxw and cur:
            lines.append(cur); cur = w_
        else:
            cur = test
    if cur: lines.append(cur)
    return lines

def caption(c, text, y, size=78, a=1.0, col=(1, 1, 1), pop=1.0):
    lines = wrap(c, text, size*pop, W - 140)
    c.set_font_size(size*pop)
    lh = size*pop*1.18
    y0 = y - lh*(len(lines)-1)/2
    for i, ln in enumerate(lines):
        tw = c.text_extents(ln)[4]
        c.move_to((W - tw)/2, y0 + i*lh)
        c.text_path(ln)
        c.set_source_rgba(0, 0, 0, a); c.set_line_width(16); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
        c.set_source_rgba(*col, a); c.fill()

def chat(c, lines, n_visible):
    if n_visible <= 0: return
    shown = lines[:n_visible]
    h = 30 + 62*len(shown)
    rrect(c, 40, 170, 760, h, 16); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(38)
    for i, (who, msg, colr) in enumerate(shown):
        y = 225 + i*62
        c.move_to(70, y); c.set_source_rgb(*rgb(colr)); c.show_text(f'[{who}]: ')
        c.set_source_rgb(1, 1, 1); c.show_text(msg)

def hud(c, label):
    rrect(c, W - 300, 60, 250, 70, 14); c.set_source_rgba(0, 0, 0, 0.5); c.fill()
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(36)
    c.set_source_rgb(1, 1, 1); c.move_to(W - 280, 108); c.show_text(label)

# ---------------- musica generata ----------------
NOTE = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def freq(n, octv):
    return 440 * 2 ** ((NOTE[n] + 12*(octv - 4) - 9) / 12)

MOODS = {
    'horror':  dict(chords=[('A',['A','C','E']),('F',['F','A','C']),('D',['D','F','A']),('E',['E','G#','B'])], bpm=60, bright=0.2, pulse='heart'),
    'amore':   dict(chords=[('C',['C','E','G']),('A',['A','C','E']),('F',['F','A','C']),('G',['G','B','D'])], bpm=80, bright=0.6, pulse='arp'),
    'commedia':dict(chords=[('C',['C','E','G']),('F',['F','A','C']),('G',['G','B','D']),('C',['C','E','G'])], bpm=120, bright=0.9, pulse='bounce'),
    'mistero': dict(chords=[('D',['D','F','A']),('A#',['A#','D','F']),('G',['G','A#','D']),('A',['A','C#','E'])], bpm=70, bright=0.35, pulse='arp'),
    'drammatico':dict(chords=[('A',['A','C','E']),('F',['F','A','C']),('C',['C','E','G']),('G',['G','B','D'])], bpm=72, bright=0.45, pulse='arp'),
    'avventura':dict(chords=[('D',['D','F#','A']),('G',['G','B','D']),('A',['A','C#','E']),('D',['D','F#','A'])], bpm=110, bright=0.8, pulse='bounce'),
}

def music(mood, dur, path, seed=0):
    sr = 44100
    m = MOODS.get(mood, MOODS['mistero'])
    n = int(dur * sr); t = np.arange(n) / sr
    out = np.zeros(n)
    beat = 60 / m['bpm']; bar = beat * 4
    rnd = np.random.default_rng(seed)
    for k in range(int(dur / bar) + 1):
        root, notes = m['chords'][k % 4]
        s0 = int(k * bar * sr); s1 = min(n, int((k + 1) * bar * sr))
        if s0 >= n: break
        tt = t[s0:s1] - t[s0]
        env = np.minimum(1, tt / 0.8) * np.minimum(1, (bar - tt) / 0.6)
        pad = sum(np.sin(2*np.pi*freq(nt, 3)*tt) + 0.5*np.sin(2*np.pi*freq(nt, 3)*1.003*tt) for nt in notes)
        out[s0:s1] += 0.06 * pad * env
        out[s0:s1] += 0.10 * np.sin(2*np.pi*freq(root, 2)*tt) * env
        for b in range(8 if m['pulse'] != 'heart' else 4):
            step = beat / (2 if m['pulse'] != 'heart' else 1)
            p0 = s0 + int(b * step * sr); p1 = min(n, p0 + int(0.35 * sr))
            if p0 >= n: break
            pt = t[p0:p1] - t[p0]
            if m['pulse'] == 'heart':
                for off in (0, 0.18):
                    q0 = p0 + int(off*sr); q1 = min(n, q0 + int(0.15*sr))
                    qt = t[q0:q1] - t[q0]
                    out[q0:q1] += 0.35 * np.sin(2*np.pi*55*qt) * np.exp(-qt*25)
            else:
                nt = notes[(b + k) % 3] if m['pulse'] == 'arp' else notes[b % 3]
                o = 5 if m['bright'] > 0.5 else 4
                out[p0:p1] += 0.09 * m['bright'] * np.sin(2*np.pi*freq(nt, o)*pt) * np.exp(-pt*7)
    out += 0.004 * rnd.standard_normal(n) * (1 - m['bright'])
    fade = np.minimum(1, np.minimum(t / 1.0, (dur - t) / 1.5))
    out *= fade
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.7
    data = (out * 32767).astype(np.int16)
    with wave.open(path, 'w') as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes(data.tobytes())

# ---------------- rendering ----------------
def render(story, out_path):
    scenes = story['scene']
    total = sum(s['durata'] for s in scenes)
    bg_cache = {}
    for s in scenes:
        if s['sfondo'] not in bg_cache:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            BACKGROUNDS[s['sfondo']](cairo.Context(surf)); bg_cache[s['sfondo']] = surf
    chars = story['personaggi']
    wav = out_path + '.wav'
    music(story.get('umore', 'mistero'), total, wav, seed=hash(story['titolo']) % 1000)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', out_path],
                          stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    gtime = 0.0
    for si, s in enumerate(scenes):
        nf = int(s['durata'] * FPS)
        for f in range(nf):
            lt = f / FPS; p = lt / s['durata']
            c.save()
            fx = s.get('effetti', [])
            if 'tremore' in fx:
                c.translate(math.sin(gtime*70)*10, math.cos(gtime*53)*8)
            if 'zoom' in fx:
                z = 1 + 0.12*p; c.translate(W/2, H/2); c.scale(z, z); c.translate(-W/2, -H/2)
            c.set_source_surface(bg_cache[s['sfondo']]); c.paint()
            for a in s.get('attori', []):
                ch = chars[a['chi']]
                x0 = a.get('x', 0.5) * W; x1 = a.get('x_fine', a.get('x', 0.5)) * W
                x = x0 + (x1 - x0) * min(1, p * 1.0)
                alpha = 1.0
                if a.get('appare'): alpha = min(1, max(0, (p - a['appare']) * 5))
                if a.get('sparisce'): alpha *= 1 - min(1, max(0, (p - a['sparisce']) * 5))
                if alpha <= 0: continue
                avatar(c, x, a.get('scala', 1.0), rgb(ch['maglia']), rgb(ch['pantaloni']), gtime,
                       a.get('azione', 'idle'), a.get('faccia', 'smile'), a.get('verso', 1), alpha,
                       rgb(ch.get('pelle', '#ffd140')), rgb(ch['capelli']) if ch.get('capelli') else None)
            if 'cuori' in fx:
                for i in range(7):
                    hy = H*0.7 - ((lt*180 + i*170) % 900)
                    heart(c, 150 + i*130, hy, 70 + (i % 3)*20, 0.8)
            c.restore()
            if 'buio' in fx:
                c.set_source_rgba(0, 0, 0, 0.55); c.paint()
            if 'sfarfallio' in fx and (int(gtime*12) % 5 in (1, 3) or (int(gtime*7) % 9 == 4)):
                c.set_source_rgba(0, 0, 0, 0.9); c.paint()
            if 'flash_rosso' in fx and p > 0.5:
                c.set_source_rgba(0.6, 0, 0, 0.25 + 0.2*math.sin(gtime*20)); c.paint()
            if 'nero_finale' in fx:
                c.set_source_rgba(0, 0, 0, min(1, max(0, (p - 0.4) * 2))); c.paint()
            if s.get('chat'):
                nvis = int(len(s['chat']) * min(1, p * 1.6 + 0.01)) + (1 if p > 0.02 else 0)
                chat(c, [tuple(x) for x in s['chat']], min(nvis, len(s['chat'])))
            if story.get('hud'): hud(c, story['hud'])
            if s.get('testo'):
                pop = 1 + 0.25 * max(0, 1 - lt / 0.18)
                a_ = min(1, lt / 0.12)
                caption(c, s['testo'], s.get('testo_y', 1600), s.get('testo_size', 78), a_,
                        rgb(s['testo_colore']) if s.get('testo_colore') else (1, 1, 1), pop)
            if si == 0 and story.get('gancio'):
                caption(c, story['gancio'], 420, 66, 1, (1, 0.9, 0.2))
            surf.flush()
            ff.stdin.write(bytes(surf.get_data()))
            gtime += 1 / FPS
    ff.stdin.close(); ff.wait()
    return total

if __name__ == '__main__':
    story = json.load(open(sys.argv[1]))
    d = render(story, sys.argv[2])
    print('ok', sys.argv[2], f'{d:.1f}s')
