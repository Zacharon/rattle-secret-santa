"""Writes the video's music: the chorus of "Jingle Bells" (James Pierpont, 1857, public domain) on a made-up music box.

python3 music.py OUT.wav          53.6 seconds: the chorus twice
python3 music.py OUT.wav short    40.8 seconds: the chorus, then its second half again
"""
import array
import math
import random
import sys
import wave

RATE = 44100
BEAT = 60 / 150
TWO_PI = 2 * math.pi
B, C, D, G, A = 71, 72, 74, 67, 69
FIRST = [(B, 1), (B, 1), (B, 2), (B, 1), (B, 1), (B, 2), (B, 1), (D, 1), (G, 1.5), (A, .5), (B, 4)]
SECOND = [(C, 1), (C, 1), (C, 1.5), (C, .5), (C, 1), (B, 1), (B, 1), (B, .5), (B, .5)]
TUNE = FIRST + SECOND + [(B, 1), (A, 1), (A, 1), (B, 1), (A, 2), (D, 2)] + FIRST + SECOND + [(D, 1), (D, 1), (C, 1), (A, 1), (G, 4)]
CHORDS = 'GGGG CGDD GGGG CGDG'.replace(' ', '')
TRIADS = {'G': (43, 55, 59, 62), 'C': (48, 55, 60, 64), 'D': (50, 54, 57, 62)}


def bell(pitch, seconds, partials, fade):
    step = 440 * 2 ** ((pitch - 69) / 12) / RATE * TWO_PI
    out = array.array('d', bytes(8 * int(seconds * RATE)))
    for ratio, level in partials:
        for i in range(len(out)):
            out[i] += level * math.sin(step * ratio * i) * math.exp(-i / RATE * fade * ratio ** .7)
    for i in range(60):
        out[i] *= i / 60
    return out


def jingle(seed):
    """A shake of sleigh bells: high, clashing and short"""
    pick = random.Random(seed)
    tones = [(pick.uniform(4200, 9000) / RATE * TWO_PI, pick.uniform(0, 6)) for _ in range(7)]
    return array.array('d', (
        sum(math.sin(step * i + at) for step, at in tones) / 7 * math.exp(-i / RATE * 26) for i in range(int(.16 * RATE))))


def main(path, short):
    skip = 32 if short else 0  # beats of the second chorus to leave out
    beats = 128 - skip
    mix = array.array('d', bytes(8 * int((beats * BEAT + 2.4) * RATE)))
    made = {}

    def play(key, at, level, make):
        note = made.get(key) or made.setdefault(key, make())
        start = int(at * BEAT * RATE)
        for i in range(min(len(note), len(mix) - start)):
            mix[start + i] += level * note[i]

    box = ((1, 1), (2, .35), (4.1, .18), (6.7, .06))
    warm = ((1, 1), (2, .25), (3, .08))
    for again in (0, 1):
        at = 64 * again - skip * again
        for pitch, length in TUNE:
            if at < 64 * again:
                at += length
                continue
            play(('box', pitch), at, .30, lambda p=pitch: bell(p + 12, 1.6, box, 3.2))
            if again:
                play(('low', pitch), at, .13, lambda p=pitch: bell(p, 1.4, box, 3))
            at += length
        for bar, name in enumerate(CHORDS):
            low, *rest = TRIADS[name]
            start = 64 * again + 4 * bar - skip * again
            if start < 64 * again:
                continue
            for beat in (0, 2):
                play(('warm', low), start + beat, .22, lambda p=low: bell(p, 1.2, warm, 3))
            for beat in (1, 3):
                for pitch in rest:
                    play(('warm', pitch), start + beat, .06, lambda p=pitch: bell(p, 1.2, warm, 3))
    for beat in range(beats):
        play(('jingle', beat % 5), beat, .10 if beat % 2 else .06, lambda s=beat % 5: jingle(s))
        play(('jingle', beat % 3), beat + .5, .035, lambda s=beat % 3: jingle(s))
    for pitch in (55, 67, 71, 74, 79, 91):
        play(('last', pitch), beats, .12, lambda p=pitch: bell(p, 2.4, box, 1.6))
    loudest = max(map(abs, mix))
    samples = array.array('h', (int(v / loudest * 26000) for v in mix))
    with wave.open(path, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.tobytes())
    print(f'{len(mix) / RATE:.1f} s')


main(sys.argv[1], sys.argv[2:] == ['short'])
