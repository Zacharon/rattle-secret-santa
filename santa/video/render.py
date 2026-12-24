"""Draws the Silver Lanes video, frame by frame.

python3 render.py outputs.json music.wav OUT.mp4            the whole video
python3 render.py outputs.json --still SECONDS OUT.png      one frame

outputs.json has what the program printed, so nothing on the video's terminal is typed in by hand. See README.md.
"""
import json
import math
import random
import subprocess
import sys

import cairo
import gi

gi.require_version('Pango', '1.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Pango, PangoCairo  # noqa: E402

W, H, FPS, LENGTH = 1920, 1080, 30, 53.5
SKY_TOP, SKY_LOW = (.035, .07, .17), (.16, .28, .42)
CREAM, INK, RED, GREEN = (.98, .95, .87), (.16, .13, .12), (.76, .12, .16), (.09, .38, .25)
SILVER, GOLD, NIGHT = (.80, .86, .92), (.93, .73, .32), (.05, .08, .15)
SCRIPT, PLAIN, MONO = 'Z003', 'IBM Plex Sans', 'IBM Plex Mono'
TAU = 2 * math.pi


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def spring(x):
    x = min(1, max(0, x))
    return 1 - math.exp(-6 * x) * math.cos(9 * x) if x < 1 else 1


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def text(c, words, x, y, size, color, font=PLAIN, weight=Pango.Weight.NORMAL, align='center', width=None, alpha=1):
    """`y` is the middle of the text's height. Gives its size."""
    layout = PangoCairo.create_layout(c)
    face = Pango.FontDescription(font)
    face.set_absolute_size(size * Pango.SCALE)
    face.set_weight(weight)
    layout.set_font_description(face)
    layout.set_text(words, -1)
    if width:
        layout.set_width(int(width * Pango.SCALE))
        layout.set_alignment({'center': Pango.Alignment.CENTER, 'left': Pango.Alignment.LEFT}[align])
    wide, high = layout.get_pixel_size()
    if width:
        left = x - width / 2 if align == 'center' else x
    else:
        left = x - wide / 2 if align == 'center' else x
    c.set_source_rgba(*color, alpha)
    c.move_to(left, y - high / 2)
    PangoCairo.show_layout(c, layout)
    return wide, high


def rounded(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -TAU / 4, 0)
    c.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    c.arc(x + r, y + h - r, r, TAU / 4, TAU / 2)
    c.arc(x + r, y + r, r, TAU / 2, 3 * TAU / 4)
    c.close_path()


def glow(c, x, y, r, color, alpha):
    light = cairo.RadialGradient(x, y, 0, x, y, r)
    light.add_color_stop_rgba(0, *color, alpha)
    light.add_color_stop_rgba(1, *color, 0)
    c.set_source(light)
    c.arc(x, y, r, 0, TAU)
    c.fill()


# ---- The night that all scenes share

LANE = [(960, 742, 9), (1010, 790, 24), (930, 850, 52), (990, 930, 98), (940, 1090, 190)]


def lane_at(t):
    """The middle and half the width of the lane, from far (0) to near (1)"""
    t *= len(LANE) - 1
    i = min(int(t), len(LANE) - 2)
    a, b, s = LANE[i], LANE[i + 1], ease(t - i)
    return a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * (t - i), a[2] + (b[2] - a[2]) * (t - i)


def stripes(c, w, step, colors=((.97, .96, .94), RED)):
    """Candy stripes along the path that is set"""
    c.set_line_width(w)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(*colors[0])
    c.stroke_preserve()
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    c.set_dash([step, step])
    c.set_source_rgb(*colors[1])
    c.stroke()
    c.set_dash([])


def cane(c, x, y, h, side):
    r = h * .17
    c.move_to(x, y)
    c.line_to(x, y - h + r)
    if side > 0:
        c.arc(x + r, y - h + r, r, TAU / 2, TAU * .98)
    else:
        c.arc_negative(x - r, y - h + r, r, 0, -TAU * .48)
    stripes(c, h * .1, h * .1)


def make_night(moon=1500, high=250):
    night = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(night)
    sky = cairo.LinearGradient(0, 0, 0, 760)
    sky.add_color_stop_rgb(0, *SKY_TOP)
    sky.add_color_stop_rgb(1, *SKY_LOW)
    c.set_source(sky)
    c.paint()
    pick = random.Random(24)
    for _ in range(260):
        c.set_source_rgba(1, 1, .95, pick.uniform(.2, .9))
        c.arc(pick.uniform(0, W), pick.uniform(0, 640), pick.uniform(.5, 1.9), 0, TAU)
        c.fill()
    glow(c, moon, high, 330, (.95, .93, .80), .28)
    c.set_source_rgb(.96, .94, .84)
    c.arc(moon, high, 118, 0, TAU)
    c.fill()
    for x, y, r in ((moon - 35, high - 35, 20), (moon + 32, high + 35, 28), (moon + 10, high - 60, 11), (moon - 50, high + 40, 13)):
        c.set_source_rgba(.80, .78, .68, .45)
        c.arc(x, y, r, 0, TAU)
        c.fill()
    for base, tall, color, seed in ((720, 70, (.24, .36, .50), 3), (752, 52, (.42, .54, .67), 8)):
        c.move_to(0, H)
        for x in range(0, W + 20, 20):
            c.line_to(x, base - tall * (.5 + .5 * math.sin(x / (230 + 20 * seed) + seed)) * (.7 + .3 * math.sin(x / 97 + seed)))
        c.line_to(W, H)
        c.set_source_rgb(*color)
        c.fill()
    for i in range(34):
        x, y, h = pick.uniform(0, W), pick.uniform(728, 772), pick.uniform(50, 105)
        if abs(x - 960) < 120:
            continue
        for k in range(3):
            c.move_to(x, y - h + k * h * .22)
            c.line_to(x - h * (.17 + .09 * k), y - h * .52 + k * h * .26)
            c.line_to(x + h * (.17 + .09 * k), y - h * .52 + k * h * .26)
            c.close_path()
            c.set_source_rgb(*mix((.07, .20, .22), (.12, .30, .28), k / 3))
            c.fill()
    for x, y, w, h in ((640, 762, 82, 48), (752, 756, 64, 58), (1120, 758, 76, 52), (1236, 764, 92, 46), (520, 770, 66, 42)):
        c.rectangle(x, y - h, w, h)
        c.set_source_rgb(.22, .15, .16)
        c.fill()
        c.move_to(x - 9, y - h)
        c.line_to(x + w / 2, y - h - w * .5)
        c.line_to(x + w + 9, y - h)
        c.close_path()
        c.set_source_rgb(.86, .91, .96)
        c.fill()
        for k in range(2):
            wx = x + w * (.22 + .36 * k)
            glow(c, wx + 8, y - h * .5, 38, (1, .76, .35), .55)
            c.rectangle(wx, y - h * .66, 17, 19)
            c.set_source_rgb(1, .83, .45)
            c.fill()
    snow = cairo.LinearGradient(0, 750, 0, H)
    snow.add_color_stop_rgb(0, .62, .73, .84)
    snow.add_color_stop_rgb(1, .86, .91, .96)
    c.move_to(0, H)
    c.line_to(0, 790)
    c.curve_to(500, 735, 800, 770, 960, 752)
    c.curve_to(1200, 735, 1500, 800, W, 760)
    c.line_to(W, H)
    c.close_path()
    c.set_source(snow)
    c.fill()
    left, right = [], []
    for i in range(61):
        x, y, half = lane_at(i / 60)
        left.append((x - half, y))
        right.append((x + half, y))
    for p in left + right[::-1]:
        c.line_to(*p)
    c.close_path()
    ice = cairo.LinearGradient(0, 742, 0, H)
    ice.add_color_stop_rgb(0, .93, .95, 1)
    ice.add_color_stop_rgb(1, .55, .66, .80)
    c.set_source(ice)
    c.fill()
    for t in (.24, .42, .60, .78):
        x, y, half = lane_at(t)
        for side in (-1, 1):
            cane(c, x + side * half * 1.55, y + 6, 40 + 150 * t, -side)
    return night


NIGHT_SKY = make_night()
NOW = [0]  # the video's own time, so that the snow doesn't jump between scenes
FLAKES = [(p.uniform(0, W), p.uniform(0, H), p.uniform(1.2, 4.6), p.uniform(0, 6)) for p in [random.Random(7)] for _ in range(230)]


def backdrop(c, t, dim):
    c.set_source_surface(NIGHT_SKY)
    c.paint()
    for i, at in enumerate((.24, .42, .60, .78)):
        x, y, half = lane_at(at)
        for side in (-1, 1):
            high = 40 + 150 * at
            glow(c, x + side * half * 1.55 - side * high * .3, y - high * .72, high * .75, (1, .84, .5),
                 .42 + .12 * math.sin(t * 2.3 + i + side))
    if dim:
        c.set_source_rgba(*NIGHT, dim)
        c.paint()
    snowfall(c, NOW[0])


def snowfall(c, t):
    for x, y, r, phase in FLAKES:
        c.set_source_rgba(1, 1, 1, .32 + r * .11)
        c.arc((x + 26 * math.sin(t * .7 + phase) + t * r * 5) % W, (y + t * (26 + r * 27)) % (H + 20) - 10, r, 0, TAU)
        c.fill()


# ---- Things

def deer(c, x, y, s, t, nose, color):
    """Running to the right"""
    c.save()
    c.translate(x, y + 5 * s * math.sin(t * 7))
    c.scale(s, s)
    c.set_source_rgb(*color)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.save()
    c.scale(1, .46)
    c.arc(0, 0, 34, 0, TAU)
    c.restore()
    c.fill()
    c.move_to(20, -8)
    c.curve_to(34, -14, 38, -30, 44, -38)
    c.line_to(56, -30)
    c.curve_to(48, -20, 44, 0, 28, 8)
    c.fill()
    c.save()
    c.translate(56, -36)
    c.rotate(.32)
    c.scale(1, .55)
    c.arc(0, 0, 15, 0, TAU)
    c.restore()
    c.fill()
    c.set_line_width(4.2)
    swing = math.sin(t * 7)
    for foot, way in ((-24, 1), (-17, -1), (18, -1), (26, 1)):
        c.move_to(foot, 8)
        c.line_to(foot + way * swing * 9 + 4, 24)
        c.line_to(foot + way * swing * 20, 41)
        c.stroke()
    c.set_line_width(2.6)
    for lean in (-1, 7):
        c.move_to(46 + lean, -45)
        c.curve_to(40 + lean, -58, 32 + lean, -62, 34 + lean, -76)
        c.move_to(40 + lean, -58)
        c.line_to(50 + lean, -72)
        c.stroke()
    c.move_to(-33, -4)
    c.line_to(-41, -11)
    c.stroke()
    if nose:
        glow(c, 70, -31, 34, (1, .15, .12), .75 + .2 * math.sin(t * 5))
        c.set_source_rgb(1, .22, .18)
        c.arc(70, -31, 5, 0, TAU)
        c.fill()
    c.restore()


def sleigh(c, x, y, s, t):
    """The sleigh and its team. (x, y) is Rudolph."""
    c.save()
    c.translate(x, y)
    c.rotate(-.07)
    c.set_source_rgba(.75, .68, .5, .9)
    c.set_line_width(2 * s)
    c.move_to(24 * s, -4 * s)
    c.line_to(-480 * s, 12 * s)
    c.stroke()
    for i in range(4):
        deer(c, -i * 118 * s, 4 * i * s, s, t + i * .33, i == 0, (.62, .45, .32))
    c.translate(-560 * s, 6 * s)
    c.scale(s, s)
    c.set_source_rgb(.52, .36, .22)
    c.arc(-22, -40, 34, 0, TAU)
    c.fill()
    c.set_source_rgb(.80, .15, .18)
    c.arc(34, -50, 24, 0, TAU)
    c.fill()
    c.set_source_rgb(.96, .90, .84)
    c.arc(38, -80, 13, 0, TAU)
    c.arc(42, -66, 11, 0, TAU)
    c.fill()
    c.set_source_rgb(.80, .15, .18)
    c.move_to(26, -88)
    c.curve_to(30, -108, 14, -112, 4, -102)
    c.curve_to(18, -104, 22, -96, 50, -90)
    c.fill()
    c.set_source_rgb(.96, .95, .92)
    c.arc(4, -102, 5, 0, TAU)
    c.fill()
    c.set_source_rgb(*GREEN)
    c.move_to(-70, -58)
    c.curve_to(-62, 14, -40, 22, 20, 20)
    c.curve_to(60, 20, 66, -6, 84, -34)
    c.curve_to(54, -28, 40, -24, 10, -26)
    c.curve_to(-30, -26, -44, -40, -70, -58)
    c.fill()
    c.set_source_rgb(*GOLD)
    c.set_line_width(5)
    c.move_to(-66, 38)
    c.line_to(60, 38)
    c.curve_to(92, 38, 96, 14, 84, 6)
    c.move_to(-30, 20)
    c.line_to(-34, 38)
    c.move_to(28, 20)
    c.line_to(32, 38)
    c.stroke()
    c.restore()


def frame(c, x, y, w, h, t):
    """A panel with a candy-cane edge"""
    c.save()
    c.set_source_rgba(0, 0, 0, .35)
    rounded(c, x - 4, y + 10, w + 14, h + 14, 26)
    c.fill()
    rounded(c, x, y, w, h, 20)
    c.set_line_width(17)
    c.set_source_rgb(.97, .96, .94)
    c.stroke_preserve()
    c.set_dash([24, 24], -t * 10)
    c.set_source_rgb(*RED)
    c.stroke()
    c.restore()


def terminal(c, x, y, w, h, lines, t, size=31):
    """`lines` are (text, color, how much of it is there)"""
    frame(c, x, y, w, h, t)
    rounded(c, x + 7, y + 7, w - 14, h - 14, 14)
    c.set_source_rgb(.055, .075, .13)
    c.fill()
    row = y + 50
    for words, color, part in lines:
        if part <= 0:
            continue
        shown = words[:round(len(words) * min(1, part))]
        wide, _ = text(c, shown or ' ', x + 42, row, size, color, MONO, align='left')
        if part < 1:
            c.rectangle(x + 46 + (wide if shown else 0), row - size * .55, size * .5, size * 1.1)
            c.set_source_rgba(*SILVER, .85)
            c.fill()
        row += size * 1.58


def caption(c, words, alpha=1, y=98):
    text(c, words, W / 2, y + 3, 68, (0, 0, 0), SCRIPT, alpha=.45 * alpha)
    text(c, words, W / 2, y, 68, CREAM, SCRIPT, alpha=alpha)


def envelope(c, x, y, w, h, name, opened, inside, t):
    """`opened` goes from 0 (sealed) to 1 (the card is out)"""
    c.save()
    c.translate(x + w / 2, y + h / 2)
    c.scale(1 + .1 * ease(opened * 2), 1 + .1 * ease(opened * 2))
    c.translate(-w / 2, -h / 2)
    if opened:
        glow(c, w / 2, h / 2, w * .85, (1, .85, .5), .5 * ease(opened * 2))
    c.set_source_rgba(0, 0, 0, .3)
    rounded(c, 3, 9, w, h, 9)
    c.fill()
    flap, rise = ease(opened * 2.4), ease((opened - .4) / .6)
    c.set_source_rgb(.80, .74, .62)
    rounded(c, 0, 0, w, h, 9)
    c.fill()
    if flap > .5:
        c.move_to(4, 3)
        c.line_to(w / 2, -h * .52 * (flap * 2 - 1))
        c.line_to(w - 4, 3)
        c.close_path()
        c.set_source_rgb(.86, .80, .68)
        c.fill()
    if rise:
        top = 14 - rise * h * .60
        rounded(c, 20, top, w - 40, h * .92, 6)
        c.set_source_rgb(1, .99, .95)
        c.fill_preserve()
        c.set_source_rgb(*GREEN)
        c.set_line_width(3)
        c.stroke()
        text(c, 'Secret Santa to', w / 2, top + 30, 23, GREEN, PLAIN)
        text(c, inside, w / 2, top + 72, 49, RED, SCRIPT)
    c.move_to(0, 9)
    c.line_to(w / 2, h * .58)
    c.line_to(w, 9)
    c.line_to(w, h - 9)
    c.curve_to(w, h, w, h, w - 9, h)
    c.line_to(9, h)
    c.curve_to(0, h, 0, h, 0, h - 9)
    c.close_path()
    c.set_source_rgb(*CREAM)
    c.fill()
    if flap <= .5:
        c.move_to(3, 4)
        c.line_to(w / 2, h * .60 * (1 - flap * 2) + 2)
        c.line_to(w - 3, 4)
        c.close_path()
        c.set_source_rgb(.93, .88, .77)
        c.fill_preserve()
        c.set_source_rgb(.74, .67, .55)
        c.set_line_width(1.5)
        c.stroke()
    if not opened:
        c.set_source_rgb(*RED)
        for k in range(12):
            c.arc(w / 2 + 19 * math.cos(k * TAU / 12), h * .56 + 19 * math.sin(k * TAU / 12), 7, 0, TAU)
            c.fill()
        c.arc(w / 2, h * .56, 20, 0, TAU)
        c.fill()
        star(c, w / 2, h * .56, 12, (.97, .80, .55))
    text(c, name, w / 2, h * .84, 33, INK, PLAIN, Pango.Weight.SEMIBOLD)
    c.restore()


def star(c, x, y, r, color):
    for k in range(10):
        reach = r if k % 2 == 0 else r * .45
        c.line_to(x + reach * math.sin(k * TAU / 10), y - reach * math.cos(k * TAU / 10))
    c.close_path()
    c.set_source_rgb(*color)
    c.fill()


def bauble(c, x, y, r, color, sway):
    """Leaves the pen in its middle, so save and restore around it."""
    c.translate(x, 0)
    c.rotate(sway)
    c.set_source_rgba(*SILVER, .8)
    c.set_line_width(2.5)
    c.move_to(0, -30)
    c.line_to(0, y - r - 16)
    c.stroke()
    c.rectangle(-15, y - r - 18, 30, 24)
    c.set_source_rgb(*GOLD)
    c.fill()
    ball = cairo.RadialGradient(-r * .35, y - r * .4, r * .05, 0, y, r)
    ball.add_color_stop_rgb(0, *mix(color, (1, 1, 1), .5))
    ball.add_color_stop_rgb(.35, *color)
    ball.add_color_stop_rgb(1, *mix(color, (0, 0, 0), .45))
    c.set_source(ball)
    c.arc(0, y, r, 0, TAU)
    c.fill()
    c.translate(0, y)


def gift(c, x, y, s):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.set_source_rgba(0, 0, 0, .3)
    rounded(c, -46, -36, 100, 90, 8)
    c.fill()
    rounded(c, -48, -40, 96, 86, 6)
    c.set_source_rgb(*GREEN)
    c.fill()
    c.rectangle(-9, -40, 18, 86)
    c.rectangle(-48, -10, 96, 16)
    c.set_source_rgb(*GOLD)
    c.fill()
    c.set_line_width(9)
    for side in (-1, 1):
        c.move_to(0, -40)
        c.curve_to(side * 14, -74, side * 48, -66, side * 32, -48)
        c.curve_to(side * 24, -40, side * 8, -40, 0, -40)
        c.stroke()
    c.restore()


# ---- The scenes. Each takes its own time, from 0.

def typed(command, start, t, speed=26):
    return ('$ ' + command, CREAM, 0 if t < start else (t - start) * speed / (len(command) + 2) + 1e-6)


def printed(said, start, t, color):
    return [(line, color, 1 if t > start + .22 * i else 0) for i, line in enumerate(said.strip().split('\n'))]


def title(c, t, said):
    backdrop(c, t, 0)
    sleigh(c, -200 + t * 445, 268 - 40 * math.sin(t * .55), .85, t)
    show = ease((t - .5) / 1.1)
    text(c, 'Silver Lanes', W / 2, 468, 214, (0, 0, 0), SCRIPT, alpha=.4 * show)
    text(c, 'Silver Lanes', W / 2, 460, 214, CREAM, SCRIPT, alpha=show)
    text(c, 'A Secret Santa draw, proved in Rattle', W / 2, 610, 46, SILVER, PLAIN, alpha=ease((t - 1.5) / .9))


def the_list(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'Write the list once')
    drop = spring(t / 1.3)
    x, y, w, h = 460, 180, 1000, 60 + 780 * drop
    c.set_source_rgba(0, 0, 0, .35)
    c.rectangle(x + 8, y + 14, w, h)
    c.fill()
    paper = cairo.LinearGradient(x, 0, x + w, 0)
    for at, shade in ((0, .90), (.12, 1), (.88, 1), (1, .88)):
        paper.add_color_stop_rgb(at, .97 * shade, .92 * shade, .79 * shade)
    c.set_source(paper)
    c.rectangle(x, y, w, h)
    c.fill()
    for edge in (y, y + h):
        rounded(c, x - 26, edge - 17, w + 52, 34, 17)
        c.set_source_rgb(.62, .13, .15)
        c.fill()
        for side in (x - 26, x + w + 26):
            c.arc(side, edge, 21, 0, TAU)
            c.set_source_rgb(*GOLD)
            c.fill()
    lines = [line for line in said['list'].split('\n') if line and not line.startswith('#')]
    c.save()
    c.rectangle(x, y + 17, w, max(0, h - 34))
    c.clip()
    for i, line in enumerate(lines):
        show = ease((t - .9 - i * .27) / .35)
        word, rest = line.split(' ', 1)
        row = y + 66 + i * 55
        color = {'seed': (.62, .42, .08), 'name': GREEN, 'apart': RED}[word]
        text(c, word, x + 70, row, 33, color, MONO, Pango.Weight.SEMIBOLD, 'left', alpha=show)
        text(c, rest, x + 205, row, 33, INK, MONO, align='left', alpha=show)
    c.restore()


def the_check(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'Check that it can work, without a peek')
    lines = [typed('secret_santa < north-pole.txt', .5, t)] + printed(said['check'], 2.2, t, (.62, .90, .72))
    terminal(c, 235, 380, 1450, 226, lines, t, 32)
    for i in range(8):
        show = spring((t - 2.7 - i * .09) / 1)
        if t > 2.7 + i * .09:
            gift(c, 400 + i * 160, 800 + 70 * (1 - show), .95 * show)


def the_envelopes(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'Each person opens one envelope')
    names = said['names']
    opened = {said['opened'][0][0]: (3.0, said['opened'][0]), said['opened'][1][0]: (7.4, said['opened'][1])}
    w, h, gap = 330, 196, 46
    later = []
    for i, name in enumerate(names):
        arrive = spring((t - .1 * i) / 1.1)
        x, y = 231 + (i % 4) * (w + gap), 268 + (i // 4) * (h + 56) + 700 * (1 - arrive)
        start, it = opened.get(name, (99, None))
        if t > start:
            later.append((x, y, w, h, name, min(1, (t - start) / 1.2), it[1], t))
        else:
            envelope(c, x, y, w, h, name, 0, '', t)
    for it in later:
        envelope(c, *it)
    first, second = said['opened']
    one, two = 1.2, 5.6
    if t < two:
        lines = [typed(f'secret_santa {first[0]} < north-pole.txt', one, t)] + printed(first[2], one + 1.7, t, (1, .86, .55))
    else:
        lines = [typed(f'secret_santa "{second[0]}" < north-pole.txt', two, t)] + printed(second[2], two + 1.8, t, (1, .86, .55))
    terminal(c, 235, 800, 1450, 160, lines, t, 32)
    text(c, f'The other {len(names) - 2} stay sealed.', W / 2, 1022, 36, CREAM, PLAIN, alpha=ease((t - 9.2) / .6))


def the_refusal(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'If no fair draw exists, it says so')
    lines = [typed('secret_santa < snowed-in.txt', .4, t)] + printed(said['refusal'], 2, t, (1, .60, .56))
    terminal(c, 235, 190, 1450, 226, lines, t, 32)
    show = ease((t - 2.8) / .7)
    if show:
        c.push_group()
        middle, side, y = W / 2, 460, 700
        for way in (-1, 1):
            c.move_to(middle + way * 105, y)
            c.line_to(middle + way * (side - 125), y)
            c.set_source_rgba(*SILVER, .9)
            c.set_line_width(5)
            c.set_dash([16, 14], -t * 34)
            c.stroke()
            c.set_dash([])
            tip = middle + way * (side - 108)
            c.move_to(tip, y)
            c.line_to(tip - way * 26, y - 16)
            c.line_to(tip - way * 26, y + 16)
            c.close_path()
            c.fill()
        for x, name, color in ((middle, 'Jingle', GREEN), (middle - side, 'Blitzen', RED), (middle + side, 'Comet', RED)):
            c.new_path()
            c.arc(x, y, 96, 0, TAU)
            c.set_source_rgb(*color)
            c.fill_preserve()
            c.set_source_rgb(*CREAM)
            c.set_line_width(5)
            c.stroke()
            text(c, name, x, y, 45, CREAM, PLAIN, Pango.Weight.SEMIBOLD)
        gift(c, middle + 262 * math.sin((t - 2.8) * 1.7), y - 78 - 34 * abs(math.cos((t - 2.8) * 1.7)), .8)
        text(c, 'Only Jingle may give to Blitzen or to Comet, and Jingle has one gift.', middle, 880, 42, CREAM, PLAIN)
        c.pop_group_to_source()
        c.paint_with_alpha(show)


def the_state(c, t, said):
    backdrop(c, t, .6)
    for i, (number, below, color) in enumerate(said['facts']):
        fall = spring((t - .15 * i) / 1.4)
        x = 400 + 560 * i
        c.save()
        bauble(c, x, 400 * fall - 200 * (1 - fall), 168, color, .035 * math.sin(t * 1.5 + i))
        text(c, number, 0, 0, 92 if len(number) < 5 else 78, CREAM, PLAIN, Pango.Weight.BOLD)
        c.restore()
        text(c, below, x, 690, 38, CREAM, PLAIN, width=440, alpha=ease((t - .8 - .2 * i) / .6))
    claim, basis = said['state'].split('. ')
    text(c, claim + '.', W / 2, 865, 54, GOLD, PLAIN, Pango.Weight.SEMIBOLD, alpha=ease((t - 1.9) / .6))
    text(c, basis, W / 2, 945, 36, CREAM, PLAIN, alpha=ease((t - 2.3) / .6))


def the_end(c, t, said):
    backdrop(c, t, 0)
    s = .95 - t * .1
    sleigh(c, 700 + t * 215, 330 - t * 34, s, t)
    show = ease((t - .3) / 1)
    text(c, 'Merry Christmas', W / 2, 528, 200, (0, 0, 0), SCRIPT, alpha=.4 * show)
    text(c, 'Merry Christmas', W / 2, 520, 200, CREAM, SCRIPT, alpha=show)


SCENES = [(0, title), (6, the_list), (13.4, the_check), (19.8, the_envelopes), (32.2, the_refusal), (40.4, the_state), (47.4, the_end)]
FADE = .55


def draw(c, t, said):
    NOW[0] = t
    ends = [start for start, _ in SCENES[1:]] + [LENGTH + 1]
    for (start, scene), end in zip(SCENES, ends):
        if start <= t < end + FADE:
            part = ease((t - start) / FADE) if start else 1
            if part < 1:
                c.push_group()
                scene(c, t - start, said)
                c.pop_group_to_source()
                c.paint_with_alpha(part)
            else:
                scene(c, t - start, said)
    dark = max(1 - t / .6, (t - LENGTH + 1.3) / 1.2)
    if dark > 0:
        c.set_source_rgba(0, 0, 0, min(1, dark))
        c.paint()


def load(path):
    said = json.load(open(path))
    said['facts'] = [(a, b, {'red': RED, 'green': GREEN, 'gold': (.62, .42, .10)}[k]) for a, b, k in said['facts']]
    return said


def main():
    said = load(sys.argv[1])
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surface)
    if sys.argv[2] == '--still':
        draw(c, float(sys.argv[3]), said)
        surface.write_to_png(sys.argv[4])
        return
    # `--part FROM TO OUT` draws some of the frames, so that two can run at once.
    if sys.argv[2] == '--part':
        first, last, sound, out = int(sys.argv[3]), int(sys.argv[4]), [], sys.argv[5]
    else:
        first, last, sound, out = 0, int(LENGTH * FPS), ['-i', sys.argv[2], '-c:a', 'aac', '-b:a', '160k', '-shortest'], sys.argv[3]
    coder = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr0', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
         *sound, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
        stdin=subprocess.PIPE)
    for i in range(first, last):
        draw(c, i / FPS, said)
        surface.flush()
        coder.stdin.write(surface.get_data())
    coder.stdin.close()
    sys.exit(coder.wait())


if __name__ == '__main__':
    main()
