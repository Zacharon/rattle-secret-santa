"""Draws the portrait cut of the Silver Lanes video for LinkedIn, 1080 x 1350, and its cover.

python3 linkedin.py outputs.json music.wav OUT.mp4            the whole video
python3 linkedin.py outputs.json --cover OUT.png              the cover
python3 linkedin.py outputs.json --still SECONDS OUT.png      one frame

The scenes are those of render.py, laid out again for a phone. The terminal text comes from outputs.json here too.
"""
import subprocess
import sys
import textwrap

import cairo

import render as r
from render import CREAM, GOLD, GREEN, INK, MONO, NIGHT, PLAIN, RED, SCRIPT, SILVER, TAU, Pango, ease, math, spring, text

W, H, FPS, LENGTH = 1080, 1350, 30, 40.8
ZOOM, LEFT = 1.25, 528  # the slice of the wide night that fills the tall frame
r.NIGHT_SKY = r.make_night(moon=1235, high=148)
NOW = [0]


def backdrop(c, t, dim=0.):
    c.save()
    c.scale(ZOOM, ZOOM)
    c.translate(-LEFT, 0)
    r.NOW[0] = NOW[0]
    r.backdrop(c, t, dim)
    c.restore()


def shadowed(c, words, y, size, alpha=1., width=None):
    text(c, words, W / 2, y + size * .04, size, (0, 0, 0), SCRIPT, alpha=.45 * alpha, width=width)
    text(c, words, W / 2, y, size, CREAM, SCRIPT, alpha=alpha, width=width)


def caption(c, words):
    shadowed(c, words, 96, 78)


def terminal(c, y, command, start, said, answer, color, t, rows):
    """Long lines are wrapped between words. `rows` is how many the panel has room for."""
    lines = [r.typed(command, start, t)]
    for i, line in enumerate(said.strip().split('\n')):
        lines += [(part, color, 1 if t > answer + .25 * i else 0) for part in textwrap.wrap(line, 40)]
    assert len(lines) <= rows and all(len(line[0]) <= 44 for line in lines)
    r.terminal(c, 50, y, 980, 46 + rows * 54, lines, t, 34)


def title(c, t, said):
    backdrop(c, t)
    r.sleigh(c, 560 + t * 190, 262 - 22 * math.sin(t * .8), .8, t)
    shadowed(c, 'Silver Lanes', 505, 205)
    text(c, 'A Secret Santa draw, proved in Rattle,\nAnthropic’s new Rust-like language', W / 2, 705, 50, CREAM, PLAIN, width=1000)


def the_list(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'Write the list once')
    x, y, w, h = 60, 190, 960, 60 + 1000 * spring(t / 1.1)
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
        r.rounded(c, x - 22, edge - 17, w + 44, 34, 17)
        c.set_source_rgb(.62, .13, .15)
        c.fill()
        for side in (x - 22, x + w + 22):
            c.arc(side, edge, 21, 0, TAU)
            c.set_source_rgb(*GOLD)
            c.fill()
    c.save()
    c.rectangle(x, y + 17, w, max(0, h - 34))
    c.clip()
    for i, line in enumerate(line for line in said['list'].split('\n') if line and not line.startswith('#')):
        show = ease((t - .7 - i * .17) / .3)
        word, rest = line.split(' ', 1)
        color = {'seed': (.62, .42, .08), 'name': GREEN, 'apart': RED}[word]
        text(c, word, x + 48, y + 76 + i * 75, 35, color, MONO, Pango.Weight.SEMIBOLD, 'left', alpha=show)
        text(c, rest, x + 172, y + 76 + i * 75, 35, INK, MONO, align='left', alpha=show)
    c.restore()


def the_check(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'Check it, without a peek')
    terminal(c, 230, 'secret_santa < north-pole.txt', .3, said['check'], 1.6, (.62, .90, .72), t, 5)
    for i in range(8):
        begun = t - 2 - i * .08
        if begun > 0:
            show = spring(begun)
            r.gift(c, 195 + i % 4 * 230, 760 + i // 4 * 250 + 70 * (1 - show), 1.6 * show)


def the_envelopes(c, t, said):
    backdrop(c, t, .56)
    caption(c, 'One envelope each')
    first, second = said['opened']
    one, two = .7, 4.3
    opens = {first[0]: (one + 1.6, first[1]), second[0]: (two + 1.6, second[1])}
    later = []
    # The two that open go on top, so that their cards cover nobody's name.
    for i, name in enumerate(sorted(said['names'], key=lambda name: name not in opens)):
        x, y = 70 + i % 2 * 490, 262 + i // 2 * 200 + 900 * (1 - spring((t - .06 * i) / .9))
        start, inside = opens.get(name, (99, ''))
        if t > start:
            later.append((x, y, 450, 160, name, min(1, (t - start) / 1.1), inside, t))
        else:
            r.envelope(c, x, y, 450, 160, name, 0, '', t)
    for it in later:
        r.envelope(c, *it)
    if t < two:
        terminal(c, 1072, f'secret_santa {first[0]} < north-pole.txt', one, first[2], one + 1.4, (1, .86, .55), t, 3)
    else:
        terminal(c, 1072, f'secret_santa "{second[0]}" < north-pole.txt', two, second[2], two + 1.4, (1, .86, .55), t, 3)


def the_refusal(c, t, said):
    backdrop(c, t, .7)
    caption(c, 'No fair draw? It says so.')
    terminal(c, 230, 'secret_santa < snowed-in.txt', .3, said['refusal'], 1.5, (1, .60, .56), t, 5)
    show = ease((t - 2) / .6)
    if not show:
        return
    c.push_group()
    middle, side, y = W / 2, 370, 830
    for way in (-1, 1):
        tip = middle + way * (side - 118)
        c.move_to(middle + way * 118, y)
        c.line_to(tip - way * 20, y)
        c.set_source_rgba(*SILVER, .9)
        c.set_line_width(6)
        c.set_dash([16, 14], -t * 34)
        c.stroke()
        c.set_dash([])
        c.move_to(tip, y)
        c.line_to(tip - way * 28, y - 18)
        c.line_to(tip - way * 28, y + 18)
        c.close_path()
        c.fill()
    for x, name, color in ((middle, 'Jingle', GREEN), (middle - side, 'Blitzen', RED), (middle + side, 'Comet', RED)):
        c.new_path()
        c.arc(x, y, 108, 0, TAU)
        c.set_source_rgb(*color)
        c.fill_preserve()
        c.set_source_rgb(*CREAM)
        c.set_line_width(5)
        c.stroke()
        text(c, name, x, y, 50, CREAM, PLAIN, Pango.Weight.SEMIBOLD)
    swing = (t - 2) * 1.7
    r.gift(c, middle + 215 * math.sin(swing), y - 105 - 48 * abs(math.cos(swing)), .95)
    text(c, 'Only Jingle may give to Blitzen or to Comet, and Jingle has one gift.', middle, 1075, 50, CREAM, PLAIN, width=920)
    c.pop_group_to_source()
    c.paint_with_alpha(show)


def the_state(c, t, said):
    backdrop(c, t, .74)
    for i, (number, below, color) in enumerate(said['facts']):
        fall = spring((t - .12 * i) / 1.2)
        x = 195 + 345 * i
        c.save()
        r.bauble(c, x, 400 * fall - 200 * (1 - fall), 152, color, .03 * math.sin(t * 1.5 + i))
        text(c, number, 0, 0, 96 if len(number) < 5 else 74, CREAM, PLAIN, Pango.Weight.BOLD)
        c.restore()
        text(c, below, x, 690, 40, CREAM, PLAIN, width=315, alpha=ease((t - .6 - .15 * i) / .5))
    claim, basis = said['state'].split('. ')
    text(c, claim + '.', W / 2, 960, 64, GOLD, PLAIN, Pango.Weight.SEMIBOLD, width=900, alpha=ease((t - 1.5) / .5))
    text(c, basis, W / 2, 1110, 42, CREAM, PLAIN, width=900, alpha=ease((t - 1.9) / .5))


def the_end(c, t, said):
    backdrop(c, t)
    r.sleigh(c, 640 + t * 190, 300 - t * 28, .8 - t * .06, t)
    shadowed(c, 'Merry Christmas', 560, 172, ease((t - .2) / .8))


def cover(c, said):
    NOW[0] = 3
    backdrop(c, 3)
    r.sleigh(c, 905, 165, .8, .6)
    shadowed(c, 'Silver Lanes', 470, 205)
    text(c, 'A Secret Santa draw, proved in Rattle,\nAnthropic’s new Rust-like language', W / 2, 650, 50, CREAM, PLAIN, width=1000)
    name, inside, _ = said['opened'][0]
    c.save()
    c.translate(W / 2, 1072)
    c.scale(1.5, 1.5)
    r.envelope(c, -200, -90, 400, 200, name, 1, inside, 0)
    c.restore()


SCENES = [(0, title), (4.3, the_list), (9.6, the_check), (14.8, the_envelopes), (24, the_refusal), (30.4, the_state), (36.8, the_end)]


def draw(c, t, said):
    """No fade in, since the first frame is what the feed shows."""
    NOW[0] = t
    ends = [start for start, _ in SCENES[1:]] + [LENGTH + 1]
    for (start, scene), end in zip(SCENES, ends):
        if start <= t < end + r.FADE:
            part = ease((t - start) / r.FADE) if start else 1
            c.push_group()
            scene(c, t - start, said)
            c.pop_group_to_source()
            c.paint_with_alpha(part)
    dark = (t - LENGTH + .9) / .85
    if dark > 0:
        c.set_source_rgba(0, 0, 0, min(1, dark))
        c.paint()


def main():
    said = r.load(sys.argv[1])
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surface)
    if sys.argv[2] == '--cover':
        cover(c, said)
        surface.write_to_png(sys.argv[3])
        return
    if sys.argv[2] == '--still':
        draw(c, float(sys.argv[3]), said)
        surface.write_to_png(sys.argv[4])
        return
    coder = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr0', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
         '-i', sys.argv[2], '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-shortest', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
    for i in range(int(LENGTH * FPS)):
        draw(c, i / FPS, said)
        surface.flush()
        coder.stdin.write(surface.get_data())
    coder.stdin.close()
    sys.exit(coder.wait())


if __name__ == '__main__':
    main()
