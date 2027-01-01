"""The 80 s film for the challenge. Clean flat shapes, Roboto, blue = seeing, orange = hearing. No outside footage.
  python pitch.py            -> vpu-film.mp4
  python pitch.py check      -> check.png (one frame per scene)"""
import functools, glob, json, os, sys
import av, numpy as np
from PIL import Image, ImageDraw, ImageFont
PUB = 'C:/Users/liu98/Documents/vpu-public/'
sys.path[:0] = [PUB]
import demo
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS = 1920, 1080, 30
BG, INK, GREY, LINE, BLUE, ORANGE, PALE_B, PALE_O = '#ffffff', '#111827', '#6b7280', '#e5e7eb', '#2563eb', '#f97316', '#dbeafe', '#ffedd5'
FD = os.path.dirname(sorted(glob.glob('C:/Users/liu98/AppData/Local/Roblox/Versions/*/content/fonts/Roboto-Regular.ttf'))[0])
L = 140                                                                     # left margin


@functools.lru_cache(None)
def font(size, bold): return ImageFont.truetype(f"{FD}/Roboto-{'Bold' if bold else 'Regular'}.ttf", size)


@functools.lru_cache(None)
def words(text, size, colour, bold):
    f = font(size, bold); x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new('RGBA', (x1 + 4, int(size * 1.35)), colour + '00'); ImageDraw.Draw(im).text((0, 0), text, font=f, fill=colour); return im


@functools.lru_cache(4000)
def shape(kind, w, h, colour, r=0):
    k = 4; im = Image.new('RGBA', (w * k, h * k), colour + '00'); d = ImageDraw.Draw(im); box = (0, 0, w * k - 1, h * k - 1)
    if kind == 'rect': d.rounded_rectangle(box, r * k, fill=colour)
    if kind == 'circle': d.ellipse(box, fill=colour)
    if kind == 'tri': d.polygon([(0, 0), (w * k, h * k / 2), (0, h * k)], fill=colour)
    return im.resize((w, h), Image.LANCZOS)


def ease(t, start, dur=.6):
    p = min(1, max(0, (t - start) / dur)); return 1 - (1 - p) ** 3


class Page:
    def __init__(s, t): s.t = t; s.im = Image.new('RGB', (W, H), BG)

    def put(s, im, x, y, at=0., rise=24):
        a = ease(s.t, at)
        if a <= 0: return
        y = y + rise * (1 - a)
        m = im.getchannel('A') if im.mode == 'RGBA' else Image.new('L', im.size, 255)
        if a < 1: m = m.point(lambda v: int(v * a))
        s.im.paste(im.convert('RGB'), (round(x), round(y)), m)

    def text(s, x, y, t, size=44, colour=INK, bold=False, at=0., centre=False, right=False):
        im = words(t, size, colour, bold); s.put(im, x - (im.width / 2 if centre else im.width if right else 0), y, at)

    def rect(s, x, y, w, h, c, r=0, at=0.): s.put(shape('rect', max(1, round(w)), max(1, round(h)), c, r), x, y, at)
    def circle(s, cx, cy, d, c, at=0.): s.put(shape('circle', round(d), round(d), c), cx - d / 2, cy - d / 2, at)
    def tri(s, x, y, w, h, c, at=0.): s.put(shape('tri', w, h, c), x, y, at)

    def eye(s, cx, cy, d, at=0.):
        s.circle(cx, cy, d, BLUE, at); s.circle(cx, cy, d * .5, BG, at); s.circle(cx, cy, d * .25, BLUE, at)

    def ear(s, cx, cy, d, at=0., move=True):
        w = d * .13
        for i, b in enumerate((.35, .7, 1, .55, .3)):
            h = d * b * (1 + (.18 * np.sin(s.t * 5 + i * 1.7) if move else 0)) * .9
            s.rect(cx - d / 2 + i * (d - w) / 4, cy - h / 2, w, h, ORANGE, int(w / 2), at)

    def arrow(s, x, y, w, at=0.):
        s.rect(x, y - 3, w - 18, 6, GREY, 3, at); s.tri(round(x + w - 26), y - 14, 26, 28, GREY, at)


def title(t):
    p = Page(t); p.eye(1290, 540, 360, .2); p.ear(1640, 540, 300, .5)
    p.text(L, 370, 'VPU', 190, INK, True, .1); p.text(L + 6, 600, 'Eyes and ears for an LLM', 60, GREY, at=.5); return p


def problem(t):
    p = Page(t); p.text(L, 130, 'AI can read a picture.', 84, INK, True, 0); p.text(L, 235, 'A video is harder.', 84, INK, True, .8)
    for i in range(8): p.rect(L + i * 208, 420, 184, 124, PALE_B if i % 2 else BLUE, 10, 1.4 + i * .07)
    for i, (a, b, c) in enumerate((('Cost', 'Sending lots of frames', 'uses lots of tokens.'), ('Gaps', 'Things happen', 'between the frames.'), ('Silence', 'A picture has no sound.', ''))):
        x = L + i * 570; k = 2.6 + i * 1.1
        p.rect(x, 660, 64, 8, ORANGE, 4, k); p.text(x, 690, a, 60, INK, True, k); p.text(x, 780, b, 42, GREY, at=k); p.text(x, 834, c, 42, GREY, at=k)
    return p


def idea(t):
    p = Page(t); p.text(L, 130, 'VPU watches and listens,', 84, INK, True, 0); p.text(L, 235, 'then writes it down.', 84, INK, True, .3)
    p.rect(L, 520, 300, 200, INK, 20, 1); p.tri(L + 118, 572, 80, 96, BG, 1); p.text(L + 150, 745, 'Video', 44, GREY, at=1, centre=True)
    p.arrow(490, 540, 130, 1.7); p.arrow(490, 700, 130, 1.7)
    p.eye(740, 510, 150, 2); p.text(850, 480, 'Cuts, flashes,', 40, INK, at=2); p.text(850, 528, 'new things', 40, INK, at=2)
    p.ear(740, 730, 140, 2.4); p.text(850, 700, 'Loudness, silence,', 40, INK, at=2.4); p.text(850, 748, 'rhythm', 40, INK, at=2.4)
    p.arrow(1235, 620, 130, 3.1)
    for i in range(6): p.rect(1410 + i % 3 * 126, 480 + i // 3 * 90, 114, 78, BLUE if i % 2 else PALE_B, 8, 3.5 + i * .05)
    for i, w in enumerate((366, 300, 340)): p.rect(1410, 676 + i * 30, w, 14, ORANGE if i % 2 == 0 else PALE_O, 7, 3.8)
    p.text(1593, 790, 'Small pictures + notes', 44, GREY, at=3.8, centre=True)
    p.text(L, 925, '80 seconds of video in about 3,000 tokens', 52, BLUE, True, 4.6); return p


def rows(path):
    r = [l.split(None, 1) for l in open(path, encoding='utf-8') if l.strip()]; return sorted((float(a), b.strip()) for a, b in r)


SAW, HEARD = rows(PUB + 'demo/clip/events.txt'), rows(PUB + 'demo/clip/sound.txt')
TUNE = demo.soundtrack()
WAVE = [float(np.abs(c).max()) for c in np.array_split(TUNE, 120)]


def known(row):
    """when a line can be written: a span is only known once it is over"""
    when, w = row; return when + (float(w.split()[1][:-1]) if w.startswith('silence') else 2 if w.startswith('~') else 0)


def live(t):
    p = Page(t + 9); p.text(L, 70, 'Watch it work', 64, INK, True)                        # +9: nothing fades in here, the video is already running
    p.im.paste(Image.fromarray(demo.picture(min(t, 23.99))).resize((960, 540), Image.LANCZOS), (L, 190))
    for i, v in enumerate(WAVE):
        h = max(6, 120 * v); p.rect(L + i * 8, 830 - h / 2, 5, round(h), ORANGE if i / 5 <= t else PALE_O, 2)
    p.rect(L + t * 40 - 2, 755, 4, 150, INK)
    p.text(L, 925, f'{t:4.1f} s', 36, GREY)
    for y, name, c, data, n in ((190, 'Saw', BLUE, SAW, 5), (580, 'Heard', ORANGE, HEARD, 5)):
        p.rect(1180, y + 8, 12, 48, c, 6); p.text(1212, y, name, 52, INK, True)
        for i, (when, w) in enumerate([r for r in data if known(r) <= t][-n:]):
            fresh = t - known((when, w)) < .8; p.text(1290, y + 84 + i * 54, f'{when:.1f}', 38, GREY, right=True); p.text(1316, y + 84 + i * 54, w, 38, c if fresh else INK)
    p.text(L, 1000, 'Two numbers = place on screen (across, down).  Real output, mistakes included: this tune is really in A minor.', 32, GREY); return p


SHEET = Image.open(PUB + 'demo/pack/sheet1.png').convert('RGB')


def pack(t):
    p = Page(t); p.text(L, 110, 'This is what the AI gets', 84, INK, True, 0)
    for i in range(7):
        x, y = i % 5 * 240, i // 5 * 135
        p.put(SHEET.crop((x, y, x + 240, y + 135)).resize((288, 162), Image.LANCZOS), L + i % 4 * 304, 290 + i // 4 * 178, .4 + i * .08)
    p.rect(1390, 290, 390, 340, '#f3f4f6', 16, 1)
    for i, w in enumerate(('7.08 cut', '11.03 flash', '14.06 appear', '17.00 cut black', '5.0 120 bpm', '17.1 silence 2.0s')):
        p.text(1420, 306 + i * 51, w, 36, BLUE if i < 4 else ORANGE, at=1.1 + i * .08)
    p.text(1585, 642, 'some of the notes', 32, GREY, at=1.6, centre=True)
    for i, (n, w, c) in enumerate((('24 s', 'of video', INK), ('7', 'small pictures', BLUE), ('~608', 'tokens, notes included', ORANGE))):
        x = L + i * 560; p.text(x, 740, n, 120, c, True, 1.8 + i * .5); p.text(x + 4, 890, w, 46, GREY, at=1.8 + i * .5)
    return p


def question(t):
    p = Page(t); p.text(L, 110, 'A real question from our blind test', 46, GREY, at=0); p.text(L, 180, 'When does the loud part', 84, INK, True, .2); p.text(L, 285, 'suddenly go quiet?', 84, INK, True, .2)
    X = lambda s: L + s * 20.5
    p.rect(L, 640, 1640, 10, LINE, 5, 1)
    for s in range(0, 81, 20): p.text(X(s), 672, f'{s} s', 36, GREY, at=1, centre=True)
    p.rect(X(50) - 3, 560, 6, 170, INK, 3, 2); p.text(X(50), 500, 'Right answer: 50 s', 40, INK, True, 2, centre=True)
    p.circle(X(50), 645, 48, BLUE, 3.2); p.circle(X(77), 645, 48, GREY, 4.4)
    p.circle(L + 24, 850, 48, BLUE, 3.2); p.text(L + 70, 824, 'With VPU: "About 50 s"', 46, BLUE, True, 3.2)
    p.circle(L + 24, 940, 48, GREY, 4.4); p.text(L + 70, 914, 'Plain frames: "about 77 s". They have no sound, so it was a guess.', 46, GREY, at=4.4); return p


def how(t):
    p = Page(t); p.text(L, 110, 'We tested it blind', 84, INK, True, 0)
    for i, (who, a, b, c) in enumerate((('Writer', 'studies the clip and', 'writes hard questions', INK), ('Readers', 'each see one kind of pack,', 'VPU or plain frames', BLUE), ('Grader', 'marks shuffled answers,', 'not told whose is whose', ORANGE))):
        x = L + i * 590; k = .6 + i * 1.5
        if i == 0: p.rect(x, 330, 200, 200, c, 24, k); [p.rect(x + 40, 380 + j * 40, w, 14, BG, 7, k) for j, w in enumerate((120, 90, 110))]
        if i == 1: p.circle(x + 80, 430, 160, BLUE, k); p.circle(x + 270, 430, 160, '#9ca3af', k + .4)
        if i == 2: [p.rect(x + j * 70, 330 + h, 54, 200 - h, ORANGE if j != 1 else PALE_O, 10, k + j * .15) for j, h in enumerate((60, 0, 110))]
        p.text(x, 580, who, 60, INK, True, k); p.text(x, 668, a, 42, GREY, at=k); p.text(x, 722, b, 42, GREY, at=k)
        if i < 2: p.arrow(x + 420, 430, 120, k + 1)
    p.text(L, 900, 'Every job was done by a separate AI agent.', 46, INK, at=5.2); return p


ROUNDS = (('Round 1', 'version 2', 76.5, 74.5, 90, 'version 1 lost this round with 73'), ('Round 2', 'version 4', 86, 76, 90, 'tuned on these clips, so it looks too good'),
          ('Round 3', 'version 5', 79, 76, 90, 'new clips'), ('Round 4', 'version 5', 40.5, 42, 48, 'new clips for this version'))


def rounds(t):
    p = Page(t); p.text(L, 90, 'Four rounds, wins and losses', 84, INK, True, 0)
    p.circle(L + 14, 236, 28, BLUE, .3); p.text(L + 44, 212, 'VPU', 40, GREY, at=.3); p.circle(L + 174, 236, 28, '#9ca3af', .3); p.text(L + 204, 212, 'Plain frames', 40, GREY, at=.3)
    for j, (name, ver, a, b, n, note) in enumerate(ROUNDS):
        y = 310 + j * 180; k = .8 + j * 1.3; p.text(L, y - 4, name, 46, INK, True, k); p.text(L, y + 54, ver, 36, GREY, at=k)
        for i, (v, c) in enumerate(((a, BLUE), (b, '#9ca3af'))):
            g = ease(t, k + .2 + i * .15, 1); p.rect(440, y + i * 52, 900, 42, '#f3f4f6', 6, k)
            if g > 0: p.rect(440, y + i * 52, 900 * v / n * g, 42, c, 6, -9)
            p.text(1364, y - 2 + i * 52, f'{v:g} of {n}', 36, INK, v == max(a, b), k + .6)
        p.text(440, y + 102, note, 32, GREY, at=k + .6)
    return p


CLIPS = [json.load(open(f, encoding='utf-8')) for r in ('test22', 'test23') for f in sorted(glob.glob(f'{PUB}blind_tests/{r}/*.json'))]


def trials(t):
    p = Page(t); p.text(L, 90, 'Every question, rounds 3 and 4', 84, INK, True, 0)
    for j, (who, key, full, half) in enumerate((('VPU', 'VPU5', BLUE, '#93c5fd'), ('Plain frames', 'PLAIN', '#6b7280', '#d1d5db'))):
        y = 290 + j * 370; total = 0
        for c, clip in enumerate(CLIPS):
            for q, item in enumerate(clip):
                m = item['answers'][key]['mark']; k = .5 + c * .17
                p.rect(440 + c * 50 + (24 if c > 14 else 0), y + q * 50, 42, 42, full if m == 1 else half if m == .5 else '#fee2e2', 8, k + q * .02)
                total += m if t >= k else 0
        p.text(L, y + 60, who, 48, full, True, .3); p.text(L, y + 120, f'{total:g}', 100, INK, True, .3); p.text(L, y + 232, 'of 138', 40, GREY, at=.3)
    for i, (w, c) in enumerate((('right', BLUE), ('half', '#93c5fd'), ('wrong', '#fee2e2'))): p.rect(440 + i * 190, 1010, 32, 32, c, 6, .3); p.text(484 + i * 190, 1000, w, 36, GREY, at=.3)
    p.text(1640, 1000, '1 column = 1 clip', 36, GREY, at=.3, right=True); return p


def results(t):
    p = Page(t); p.text(L, 110, 'It gives an AI hearing.', 84, INK, True, 0); p.text(L, 215, 'Seeing still needs work.', 84, GREY, True, .4)
    for j, (name, n, a, b) in enumerate((('Sound questions', 23, 16.5, 11), ('Everything else', 115, 103, 107))):
        y = 390 + j * 280; k = 1 + j * 1.4; p.text(L, y, name, 48, INK, True, k)
        for i, (who, v, c) in enumerate((('VPU', v := a, BLUE), ('Plain frames', b, '#9ca3af'))):
            yy = y + 76 + i * 76; g = ease(t, k + .2 + i * .15, 1); p.text(L, yy + 4, who, 40, GREY, at=k); p.rect(440, yy, 1060, 56, '#f3f4f6', 8, k)
            if g > 0: p.rect(440, yy, 1060 * v / n * g, 56, c, 8, -9)
            p.text(1530, yy + 2, f'{v:g} of {n}', 42, INK, i == 0, k + .6)
    p.text(L, 985, '138 questions, same token cost. Overall VPU is just ahead, 119.5 to 118: too close to call.', 36, GREY, at=4); return p


def end(t):
    p = Page(t)
    for i, (s, c) in enumerate((('Runs on a normal laptop', BLUE), ('No GPU, no API key', BLUE), ('Never uses the microphone', ORANGE))):
        p.circle(L + 14, 206 + i * 92, 28, c, .2 + i * .5); p.text(L + 56, 170 + i * 92, s, 56, INK, True, .2 + i * .5)
    p.eye(1440, 290, 260, .4); p.ear(1690, 290, 210, .6)
    p.rect(L, 560, 1640, 4, LINE, 2, 2); p.text(L, 620, 'VPU', 130, INK, True, 2.2); p.text(L + 4, 790, 'github.com/yclobb/visual-processing-unit', 54, BLUE, at=2.4)
    p.text(L + 4, 900, 'Idea and direction: yclobb.  Code written by Claude (Anthropic).', 38, GREY, at=2.8); return p


SCENES = [(title, 5), (problem, 9), (idea, 9), (live, 24), (pack, 7), (how, 8), (question, 9), (rounds, 10), (trials, 9), (results, 9), (end, 8)]
STARTS = np.cumsum([0] + [s for _, s in SCENES]); TOTAL = int(STARTS[-1])


def frame(t):
    i = int(np.searchsorted(STARTS, t, 'right') - 1); f, d = SCENES[i]; im = f(t - STARTS[i]).im; left = d - (t - STARTS[i])
    return Image.blend(Image.new('RGB', (W, H), BG), im, max(0, left / .3)) if left < .3 else im          # short fade between scenes


def sound():
    sr = demo.SR; t = np.arange(TOTAL * sr) / sr; x = np.zeros_like(t); chords = [(220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7), (164.8, 196, 246.9)]
    for bar in range(TOTAL // 4 + 1):                                     # quiet pad under the other scenes
        a = np.interp(t, [bar * 4 - .5, bar * 4 + .8, bar * 4 + 3.5, bar * 4 + 4.8], [0, 1, 1, 0]); on = a > 0
        for n in chords[bar % 4]: x[on] += .03 * a[on] * (np.sin(2 * np.pi * n * t[on]) + .3 * np.sin(2 * np.pi * 2 * n * t[on]))
    m = [a[6:] for a in sys.argv if a.startswith('music=')]
    if m:
        r = av.AudioResampler('fltp', 'mono', sr); y = np.concatenate([g.to_ndarray()[0] for f in av.open(m[0]).decode(audio=0) for g in r.resample(f)])
        y = y / (np.sqrt((y ** 2).mean()) + 1e-9) * .06; x = np.resize(y, len(t)).clip(-.8, .8).astype(float)
    s, e = STARTS[3], STARTS[4]
    x *= np.interp(t, [0, 1.5, s - 1.2, s - .1, e + .1, e + 1.2, TOTAL - 2.5, TOTAL], [0, 1, 1, 0, 0, 1, 1, 0])
    x[int(s * sr):int(s * sr) + len(TUNE)] += TUNE * .45; return x.astype(np.float32)


def main():
    if sys.argv[1:] == ['check']:
        g = [frame(STARTS[i] + (17.3 if i == 3 else d - .5)).resize((960, 540), Image.LANCZOS) for i, (_, d) in enumerate(SCENES)]
        S = Image.new('RGB', (1930, 6 * 550), '#000')
        for i, im in enumerate(g): S.paste(im, (i % 2 * 970, i // 2 * 550))
        S.save(HERE + '/check.png'); return
    with av.open(HERE + '/vpu-film.mp4', 'w', options={'movflags': 'faststart'}) as out:
        v = out.add_stream('libx264', rate=FPS, options={'crf': '17', 'preset': 'fast'}); v.width, v.height, v.pix_fmt = W, H, 'yuv420p'
        a = out.add_stream('aac', rate=demo.SR); a.layout = 'mono'
        for i in range(TOTAL * FPS): out.mux(v.encode(av.VideoFrame.from_image(frame(i / FPS))))
        out.mux(v.encode()); x = sound()
        for i in range(0, len(x), 1024):
            f = av.AudioFrame.from_ndarray(x[None, i:i + 1024].copy(), format='fltp', layout='mono'); f.sample_rate, f.pts = demo.SR, i; out.mux(a.encode(f))
        out.mux(a.encode())
    print('done', TOTAL, 's')


main()
