"""The 80 s film for the challenge. Clean flat shapes, Roboto, blue = seeing, orange = hearing. No outside footage.
  python pitch.py            -> vpu-film-v6.mp4
  python pitch.py check      -> check.png (one frame per scene)"""
import functools, glob, json, os, sys
import av, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
PUB = 'C:/Users/liu98/Documents/vpu-public/'
sys.path[:0] = [PUB, PUB + 'vpu', PUB + 'vl']
import demo, hear, see, vl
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
        im = words(t, size, colour, bold)
        if not right and x + im.width / (2 if centre else 1) > W - 100: print('TOO WIDE', int(x + im.width), t)
        s.put(im, x - (im.width / 2 if centre else im.width if right else 0), y, at)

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
    p.text(L, 370, 'VPU', 190, INK, True, .1); p.text(L + 6, 600, 'Eyes and ears for an LLM', 60, GREY, at=.5); p.text(L + 6, 690, 'A visual processing unit, made in software', 40, GREY, at=1.2); return p


def problem(t):
    p = Page(t); p.text(L, 110, "A lot of chat models can't play a video,", 76, INK, True, 0); p.text(L, 205, 'so people send them screenshots.', 76, INK, True, .5)
    for i in range(6):
        p.put(Image.fromarray(demo.picture((1, 5, 9, 13, 16, 22)[i])).resize((256, 144), Image.LANCZOS), L + i * 277, 370, 1.3 + i * .12)
    for i, (a, b) in enumerate((('Screenshots have no sound.', 'The model never knows the music stopped.'), ('Quick things fall in the gaps.', 'The white flash at 11 s is in none of these.'), ('More screenshots cost more.', 'One a second is about 6,000 tokens for 80 seconds.'))):
        y = 600 + i * 135; k = 2.6 + i * 1.6; p.rect(L, y + 8, 12, 100, ORANGE, 6, k); p.text(L + 44, y, a, 50, INK, True, k); p.text(L + 44, y + 62, b, 40, GREY, at=k)
    return p


def idea(t):
    p = Page(t); p.text(L, 110, 'The idea: like a GPU, but for watching video', 76, INK, True, 0)
    for j, (a, b, l1, l2, c, k) in enumerate((('CPU', 'GPU', "A CPU doesn't draw every pixel itself.", 'It hands that to a GPU.', GREY, .8), ('LLM', 'VPU', "A language model shouldn't watch every frame.", 'It hands that to a VPU.', BLUE, 3.2))):
        y = 300 + j * 310
        p.rect(L, y, 210, 210, '#f3f4f6', 24, k); p.text(L + 105, y + 66, a, 64, INK, True, k, centre=True); p.arrow(L + 240, y + 105, 130, k + .5)
        p.rect(L + 400, y, 210, 210, c, 24, k + .7); p.text(L + 505, y + 66, b, 64, BG, True, k + .7, centre=True)
        p.text(L + 680, y + 45, l1, 44, INK, at=k + .3); p.text(L + 680, y + 110, l2, 44, INK if j == 0 else BLUE, j == 1, k + .9)
    p.text(L, 930, 'It watches and listens, then sends back small pictures and short notes. (It is software, not a real chip.)', 36, GREY, at=5.4); return p


# ---- seeing: the real detector on a panning camera; a yellow box pops up at picture BOX
def panorama():
    rng = np.random.default_rng(4); im = Image.new('RGB', (2400, 360), '#14213d'); d = ImageDraw.Draw(im); x = 0
    while x < 2400:
        w, top = int(rng.integers(45, 110)), int(rng.integers(70, 240)); d.rectangle((x, top, x + w, 360), fill=['#33415c', '#415a77', '#2b3a55', '#5c677d'][rng.integers(4)])
        for yy in range(top + 14, 350, 26):
            for xx in range(x + 8, x + w - 12, 20):
                if rng.random() < .6: d.rectangle((xx, yy, xx + 9, yy + 10), fill=['#ffd166', '#8d99ae', '#cbd5e1'][rng.integers(3)])
        x += w + int(rng.integers(0, 14))
    return im


BOX, PAN = 30, 12
CITY = panorama(); CITY2 = CITY.copy(); ImageDraw.Draw(CITY2).rectangle((BOX * PAN + 330, 90, BOX * PAN + 490, 210), fill='#ffc300')
SHOTS = [np.asarray((CITY if i < BOX else CITY2).crop((i * PAN, 0, i * PAN + 640, 360))) for i in range(45)]
TINY = np.stack([cv2.resize(x[..., ::-1], (see.W, see.H), interpolation=cv2.INTER_AREA) for x in SHOTS])
NEWMAP = see.novelty(TINY, 15)[0] > see.NEW
RAWMAP = np.stack([np.zeros(TINY.shape[1:3], bool)] + [np.abs(b.astype(int) - a).max(2) > see.NEW for a, b in zip(TINY[:-1], TINY[1:])])


def light(m, colour):
    a = np.full((*m.shape, 3), 243, np.uint8); a[m] = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return Image.fromarray(a).resize((530, 298), Image.NEAREST)


def seeing(t):
    p = Page(t); i = 5 + int(min(max(0, t - 1.2) * 7, BOX - 5)); p.text(L, 90, 'How it sees', 76, INK, True, 0)
    p.text(L, 190, 'The camera is moving, so a lot changes in every frame. Then something pops up.', 44, GREY, at=.4)
    done = i == BOX
    for j, (im, name, n) in enumerate(((Image.fromarray(SHOTS[i]).resize((530, 298), Image.LANCZOS), 'The video', None), (light(RAWMAP[i], '#9ca3af'), 'Just comparing frames', RAWMAP[i].mean()), (light(NEWMAP[i], BLUE), 'What VPU says is new', NEWMAP[i].mean()))):
        x = L + j * 555; p.put(im, x, 300, .8); p.text(x, 615, name, 42, BLUE if j == 2 else INK, True, .8)
        if n is not None: p.text(x, 670, f'{100 * n:.0f}% of the picture lit up', 38, GREY, at=.8)
    for k, (a, b) in enumerate((('1', 'Work out how everything moved (optical flow) and undo it.'), ('2', 'For each spot, ask: was this colour anywhere near here a moment ago?'), ('3', "If not, it's new. Whole screen: a cut. Gone again: a flash. Stays: it appeared."))):
        y = 775 + k * 82; at = 4.6 + k * 2; p.circle(L + 28, y + 26, 56, BLUE, at); p.text(L + 28, y + 2, a, 38, BG, True, at, centre=True); p.text(L + 80, y, b, 42, INK, at=at)
    return p


# ---- hearing: real curves from hear.py
X22 = hear.load(PUB + 'demo/video.mp4')[:24 * hear.SR]; SP, FQ = hear.spec(X22); ON = hear.flux(SP, FQ); AC = hear.autocorr(ON); BPM = hear.tempo(ON)
MUSIC = np.load(HERE + '/music_prob.npy')


def curve(p, v, x, y, w, h, colour, part=1.):
    n = max(2, int(len(v) * part)); a = np.asarray(p.im).copy(); lo, hi = min(v), max(v)
    q = np.stack([x + np.arange(n) * w / (len(v) - 1), y + h - (np.asarray(v[:n]) - lo) / (hi - lo) * h], 1); rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    cv2.polylines(a, [np.round(q * 16).astype(np.int32)], False, rgb, 4, cv2.LINE_AA, 4); p.im = Image.fromarray(a)


def hearing(t):
    p = Page(t); p.text(L, 90, 'How it hears', 76, INK, True, 0); Y = (230, 480, 730)
    for j, (a, b, c) in enumerate((('Find the hits', 'Compare each slice of sound with the', 'one before. A jump in energy is a hit.'), ('Find the beat', 'Slide the hits along until they line up', f'with themselves. Here: {BPM:.0f} bpm.'), ("Check it's music", 'A small neural net (YAMNet) listens first,', "so talking doesn't get a musical key."))):
        k = .5 + j * 3.6; p.text(L, Y[j], a, 50, ORANGE, True, k); p.text(L, Y[j] + 66, b, 38, INK, at=k); p.text(L, Y[j] + 114, c, 38, INK, at=k)
    n = int(6 * hear.FPS); v = ON[:n]; g = ease(t, .9, 2.4)
    for i in range(150):
        h = 170 * min(1, v[i * n // 150:(i + 1) * n // 150].max() / v.max())
        if i / 150 < g: p.rect(960 + i * 5.5, Y[0] + 175 - max(4, h), 4, max(4, h), ORANGE, 2, -9)
    if t > 4.5:
        lo, hi = int(60 * hear.FPS / 200), int(60 * hear.FPS / 70); curve(p, AC[lo:hi], 960, Y[1] + 10, 820, 160, ORANGE, ease(t, 4.5, 2))
        bx = 960 + (60 * hear.FPS / BPM - lo) / (hi - 1 - lo) * 820; p.rect(bx - 2, Y[1], 4, 185, INK, 2, 6.2); p.text(bx + 16, Y[1] - 8, f'{BPM:.0f} bpm', 38, INK, True, 6.2)
    g = ease(t, 8.4, 2)
    for i, m in enumerate(np.array_split(MUSIC, 80)):
        if i / 80 < g: h = max(4, 140 * m.mean()); p.rect(960 + i * 10.3, Y[2] + 160 - h, 8, h, ORANGE if m.mean() > .5 else LINE, 3, -9)
    p.text(960, Y[2] + 172, f'My piano recording: {100 * (MUSIC > .5).mean():.0f}% of it heard as music', 34, GREY, at=9.6)
    p.text(L, 985, 'It also writes down loudness, silences, and where a song builds up.', 38, GREY, at=11); return p


def rows(path):
    r = [l.split(None, 1) for l in open(path, encoding='utf-8') if l.strip()]; return sorted((float(a), b.strip()) for a, b in r)


SAW, HEARD = rows(PUB + 'demo/clip/events.txt'), rows(PUB + 'demo/clip/sound.txt')
TUNE = demo.soundtrack()
WAVE = [float(np.abs(c).max()) for c in np.array_split(TUNE, 120)]


def known(row):
    """when a line can be written: a span is only known once it is over"""
    when, w = row; return when + (float(w.split()[1][:-1]) if w.startswith('silence') else 2 if w.startswith('~') else 0)


def live(t):
    p = Page(t + 9); p.text(L, 70, 'Both running on a test video', 64, INK, True)                        # +9: nothing fades in here, the video is already running
    p.im.paste(Image.fromarray(demo.picture(min(t, 23.99))).resize((960, 540), Image.LANCZOS), (L, 190))
    for i, v in enumerate(WAVE):
        h = max(6, 120 * v); p.rect(L + i * 8, 830 - h / 2, 5, round(h), ORANGE if i / 5 <= t else PALE_O, 2)
    p.rect(L + t * 40 - 2, 755, 4, 150, INK)
    p.text(L, 925, f'{t:4.1f} s', 36, GREY)
    for y, name, c, data, n in ((190, 'Saw', BLUE, SAW, 5), (580, 'Heard', ORANGE, HEARD, 5)):
        p.rect(1180, y + 8, 12, 48, c, 6); p.text(1212, y, name, 52, INK, True)
        for i, (when, w) in enumerate([r for r in data if known(r) <= t][-n:]):
            fresh = t - known((when, w)) < .8; p.text(1290, y + 84 + i * 54, f'{when:.1f}', 38, GREY, right=True); p.text(1316, y + 84 + i * 54, w, 38, c if fresh else INK)
    p.text(L, 1000, 'Actual output. The two numbers are where on screen (across, down). It got the key wrong: the tune is in A minor.', 32, GREY); return p


# ---- the live run (pitch/live): a random sealed video, VPU's notes, and what Claude said, each at the moment it was written
RUN, FROM, LONG = HERE + '/live/', 19.5, 22
def lines(f): return [l.rstrip('\n') for l in open(RUN + f, encoding='utf-8') if l.strip()]
NOTES = sorted([(float(a), a, b, BLUE) for a, b in (l.split(None, 1) for l in lines('see/events.txt'))] + [(known((float(a), b)), a, b, ORANGE) for a, b in (l.split(None, 1) for l in lines('heard.txt'))])
SAID = [(float(a), b) for a, b in (l.split('\t') for l in lines('said.txt'))]
MYSTERY = hear.load(RUN + 'mystery.mp4')
MWAVE = [float(np.abs(c).max()) for c in np.array_split(MYSTERY[int(FROM * hear.SR):int((FROM + LONG) * hear.SR)], 120)]
CAP = cv2.VideoCapture(RUN + 'mystery.mp4')


def wrap(text, size, width):
    out = ['']
    for w in text.split():
        if font(size, False).getlength(out[-1] + ' ' + w) > width: out.append(w)
        else: out[-1] = (out[-1] + ' ' + w).strip()
    return out


def claude(t):
    p = Page(99); T = FROM + t; p.text(L, 60, 'Claude, watching through VPU', 60, INK, True)
    CAP.set(cv2.CAP_PROP_POS_FRAMES, int(T * 30)); p.im.paste(Image.fromarray(cv2.resize(CAP.read()[1][..., ::-1], (960, 540))), (L, 170))
    for i, v in enumerate(MWAVE): h = max(6, 100 * v); p.rect(L + i * 8, 785 - h / 2, 5, round(h), ORANGE if i * LONG / 120 <= t else PALE_O, 2)
    p.rect(L + t * 960 / LONG - 2, 725, 4, 120, INK)
    p.text(L, 856, f'{T:.1f} s into a random video. Claude can\'t see it, only the notes.', 34, GREY)
    p.rect(1180, 178, 12, 44, BLUE, 6); p.text(1212, 170, "VPU's notes", 46, INK, True)
    for i, (at, when, w, c) in enumerate([n for n in NOTES if n[0] <= T][-5:]): p.text(1290, 240 + i * 46, f'{float(when):.1f}', 34, GREY, right=True); p.text(1312, 240 + i * 46, w, 34, c if T - at < 1 else INK)
    p.rect(1180, 498, 12, 44, INK, 6); p.text(1212, 490, 'What Claude said', 46, INK, True); y = 560
    for at, w in [q for q in SAID if q[0] <= T][-2:]:
        ls = wrap(w, 30, 545); h = 28 + 38 * len(ls); new = T - at < 1.2; p.rect(1180, y, 600, h, PALE_B if new else '#f3f4f6', 18)
        for k, l in enumerate(ls): p.text(1208, y + 12 + k * 38, l, 30)
        y += h + 14
    p.text(L, 935, 'Recorded live on a video made at random, with the answers sealed until the end.', 36, INK)
    p.text(L, 990, 'Whole minute: 15 of 16 picture events caught, tempo and silence right, 1 false note.', 36, BLUE, True); return p


# ---- VL: the code on the left is what the picture on the right is drawn from
CODE = """palette { night #14213D gold #FFC300 }
box sky at (0, 0) size 480x300 fill night
box ground at (0, 240) size 480x60 fill #33415C
poly spike at (240, 210) size 30x30 fill #E5E7EB
spike above ground gap 0 !
box player at (60, 210) size 30x30 fill gold
anim player at 0.2s {
  move to (240, 110) 0.5s ease-out
  then move to (420, 210) 0.5s ease-in
}"""
VLS = vl.parse(CODE)


def language(t):
    p = Page(t); p.text(L, 90, 'VL: a small language for describing video', 76, INK, True, 0)
    p.text(L, 190, 'A jump, written down. The picture on the right is drawn from this text alone.', 42, GREY, at=.4)
    p.rect(L, 280, 900, 540, '#f3f4f6', 20, .8)
    for i, l in enumerate(CODE.split('\n')): p.text(L + 32 + 28 * (len(l) - len(l.lstrip())), 304 + i * 49, l.strip(), 34, BLUE if l.lstrip().startswith(('anim', 'move', 'then', '}')) else INK, at=1 + i * .12)
    u = max(0, t - 2.4) % 1.9; p.put(vl.render(VLS, (480, 300), min(u, 1.25)).convert('RGB').resize((690, 431), Image.LANCZOS), 1090, 334, 1.8)
    p.text(L, 862, 'It says what is there, how things relate ("spike above ground") and how they move.', 38, INK, at=4)
    p.text(L, 930, 'Working now: reading and drawing VL. Still to build: writing it from any video automatically.', 38, GREY, at=5.4); return p


SHEET = Image.open(PUB + 'demo/pack/sheet1.png').convert('RGB')


def pack(t):
    p = Page(t); p.text(L, 110, 'Then it shrinks it all down to this', 84, INK, True, 0)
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
    p = Page(t); p.text(L, 110, 'One of the 138 questions', 46, GREY, at=0); p.text(L, 180, 'When does the loud part', 84, INK, True, .2); p.text(L, 285, 'suddenly go quiet?', 84, INK, True, .2)
    X = lambda s: L + s * 20.5
    p.rect(L, 640, 1640, 10, LINE, 5, 1)
    for s in range(0, 81, 20): p.text(X(s), 672, f'{s} s', 36, GREY, at=1, centre=True)
    p.rect(X(50) - 3, 560, 6, 170, INK, 3, 2); p.text(X(50), 500, 'Right answer: 50 s', 40, INK, True, 2, centre=True)
    p.circle(X(50), 645, 48, BLUE, 3.2); p.circle(X(77), 645, 48, GREY, 4.4)
    p.circle(L + 24, 850, 48, BLUE, 3.2); p.text(L + 70, 824, 'With VPU: "About 50 s"', 46, BLUE, True, 3.2)
    p.circle(L + 24, 940, 48, GREY, 4.4); p.text(L + 70, 914, 'Screenshots: "about 77 s". No sound in those, so it had to guess.', 46, GREY, at=4.4); return p


def how(t):
    p = Page(t); p.text(L, 110, 'Testing it without cheating', 84, INK, True, 0)
    for i, (who, a, b, c) in enumerate((('Writer', 'studies the clip and', 'writes hard questions', INK), ('Readers', 'each see one kind of pack,', 'VPU or screenshots', BLUE), ('Grader', 'marks shuffled answers,', 'not told whose is whose', ORANGE))):
        x = L + i * 590; k = .6 + i * 1.5
        if i == 0: p.rect(x, 330, 200, 200, c, 24, k); [p.rect(x + 40, 380 + j * 40, w, 14, BG, 7, k) for j, w in enumerate((120, 90, 110))]
        if i == 1: p.circle(x + 80, 430, 160, BLUE, k); p.circle(x + 270, 430, 160, '#9ca3af', k + .4)
        if i == 2: [p.rect(x + j * 70, 330 + h, 54, 200 - h, ORANGE if j != 1 else PALE_O, 10, k + j * .15) for j, h in enumerate((60, 0, 110))]
        p.text(x, 580, who, 60, INK, True, k); p.text(x, 668, a, 42, GREY, at=k); p.text(x, 722, b, 42, GREY, at=k)
        if i < 2: p.arrow(x + 420, 430, 120, k + 1)
    p.text(L, 900, 'Each job went to a different AI agent, so the grader could not favour VPU.', 46, INK, at=5.2); return p


ROUNDS = (('Round 1', 'version 2', 76.5, 74.5, 90, 'version 1 lost this round with 73'), ('Round 2', 'version 4', 86, 76, 90, 'tuned on these clips, so it looks too good'),
          ('Round 3', 'version 5', 79, 76, 90, 'new clips'), ('Round 4', 'version 5', 40.5, 42, 48, 'new clips for this version'))


def rounds(t):
    p = Page(t); p.text(L, 90, 'Four rounds, fixing it in between', 84, INK, True, 0)
    p.circle(L + 14, 236, 28, BLUE, .3); p.text(L + 44, 212, 'VPU', 40, GREY, at=.3); p.circle(L + 174, 236, 28, '#9ca3af', .3); p.text(L + 204, 212, 'Screenshots', 40, GREY, at=.3)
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
    p = Page(t); p.text(L, 90, 'All 138 questions from the last two rounds', 84, INK, True, 0)
    for j, (who, key, full, half) in enumerate((('VPU', 'VPU5', BLUE, '#93c5fd'), ('Screenshots', 'PLAIN', '#6b7280', '#d1d5db'))):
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
    p = Page(t); p.text(L, 110, '50% higher score on sound,', 84, INK, True, 0); p.text(L, 215, 'for the same number of tokens', 84, BLUE, True, .4)
    for j, (name, n, a, b) in enumerate((('Sound questions', 23, 16.5, 11), ('Everything else', 115, 103, 107))):
        y = 390 + j * 280; k = 1 + j * 1.4; p.text(L, y, name, 48, INK, True, k)
        for i, (who, v, c) in enumerate((('VPU', v := a, BLUE), ('Screenshots', b, '#9ca3af'))):
            yy = y + 76 + i * 76; g = ease(t, k + .2 + i * .15, 1); p.text(L, yy + 4, who, 40, GREY, at=k); p.rect(440, yy, 1060, 56, '#f3f4f6', 8, k)
            if g > 0: p.rect(440, yy, 1060 * v / n * g, 56, c, 8, -9)
            p.text(1530, yy + 2, f'{v:g} of {n}', 42, INK, i == 0, k + .6)
    p.text(L, 985, 'All 138 questions together: VPU 119.5, screenshots 118. Next job: better picture notes.', 36, GREY, at=4); return p


def new(t):
    p = Page(t); p.text(L, 110, "What's different about it", 84, INK, True, 0)
    for i, (a, b, c) in enumerate((('One rule for every picture event', "Cuts, flashes and pop-ups all come from the same question, in any kind of video.", BLUE),
                                   ('Sound turned into text', "A model that only takes text and pictures can answer questions about sound.", ORANGE),
                                   ('Light enough for a laptop', 'No GPU and nothing to train. Most of it is maths you can check line by line.', BLUE))):
        y = 310 + i * 230; k = .7 + i * 2; p.rect(L, y, 14, 150, c, 7, k); p.text(L + 54, y + 4, a, 60, INK, True, k); p.text(L + 54, y + 88, b, 40, GREY, at=k)
    return p


def future(t):
    p = Page(t); p.text(L, 90, 'Where this goes', 84, INK, True, 0); p.text(L, 200, 'One part watches. Another part thinks. You can improve or swap either one.', 44, GREY, at=.5)
    p.rect(L, 310, 400, 200, BLUE, 24, 1); p.text(L + 200, 350, 'VPU', 64, BG, True, 1, centre=True); p.text(L + 200, 432, 'watches and listens', 36, BG, at=1, centre=True)
    p.arrow(L + 430, 410, 160, 1.8); p.text(L + 510, 340, 'notes', 34, GREY, at=1.8, centre=True)
    p.rect(L + 620, 310, 400, 200, INK, 24, 2.2); p.text(L + 820, 350, 'An LLM', 64, BG, True, 2.2, centre=True); p.text(L + 820, 432, 'thinks and answers', 36, BG, at=2.2, centre=True)
    p.arrow(L + 1050, 410, 160, 3.2)
    p.rect(L + 1240, 310, 400, 200, ORANGE, 24, 3.4); p.rect(L + 1246, 316, 388, 188, BG, 19, 3.4); p.text(L + 1440, 350, 'MDTree', 64, ORANGE, True, 3.4, centre=True); p.text(L + 1440, 432, 'memory, early version', 36, GREY, at=3.4, centre=True)
    for i, (a, b) in enumerate((('Remember', "MDTree, from my other project, keeps notes in folders an AI can search."), ('Describe sound', 'Tell deaf and hard-of-hearing viewers what is happening in the audio.'), ('Keep you company', 'An AI that can follow a stream or a game with you, on your own laptop.'))):
        y = 590 + i * 130; k = 4.6 + i * 1.5; p.rect(L, y + 6, 12, 92, (ORANGE, BLUE, BLUE)[i], 6, k); p.text(L + 44, y, a, 46, INK, True, k); p.text(L + 44, y + 56, b, 38, GREY, at=k)
    p.text(L, 992, 'MDTree can already save notes and find them again. The rest is next.', 34, GREY, at=8.4); return p


def end(t):
    p = Page(t); p.eye(1400, 400, 320, .2); p.ear(1700, 400, 250, .4)
    p.text(L, 250, 'VPU', 170, INK, True, .1); p.text(L + 6, 455, 'Eyes and ears for an LLM', 56, GREY, at=.4)
    p.rect(L, 640, 1640, 4, LINE, 2, 1); p.text(L, 690, 'github.com/yclobb/visual-processing-unit', 56, BLUE, at=1.2)
    p.text(L, 800, 'Idea and direction by yclobb. Code written by Claude (Anthropic).', 40, GREY, at=1.8)
    p.text(L, 860, 'Music: my own piano improv, replayed on a synth.', 40, GREY, at=2.2); return p


SCENES = [(title, 5), (problem, 9), (idea, 9), (seeing, 14), (hearing, 14), (claude, LONG), (pack, 7), (language, 10), (how, 7), (question, 8), (rounds, 8), (trials, 8), (results, 9), (new, 9), (future, 12), (end, 7)]
STARTS = np.cumsum([0] + [s for _, s in SCENES]); TOTAL = int(STARTS[-1])


def frame(t):
    i = int(np.searchsorted(STARTS, t, 'right') - 1); f, d = SCENES[i]; im = f(t - STARTS[i]).im; left = d - (t - STARTS[i])
    return Image.blend(Image.new('RGB', (W, H), BG), im, max(0, left / .3)) if left < .3 else im          # short fade between scenes


def sound():
    """stereo: Lucas's track (song.py) everywhere except the demo, which plays its own sound at about the same loudness"""
    sr = demo.SR; x = np.load(HERE + '/song.npy').astype(float); s = int(STARTS[[f for f, _ in SCENES].index(claude)]) * sr; assert len(x) == TOTAL * sr
    with av.open(RUN + 'mystery.mp4') as c: r = av.AudioResampler('fltp', 'mono', sr); y = np.concatenate([g.to_ndarray()[0] for f in c.decode(audio=0) for g in r.resample(f)])
    y = y[int(FROM * sr):int((FROM + LONG) * sr)].astype(float); y *= .115 / np.sqrt((y ** 2).mean()); n = int(.03 * sr); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    x[s:s + len(y)] += y[:, None]; return np.clip(x, -.97, .97).astype(np.float32)


def main():
    if sys.argv[1:] == ['check']:
        g = [frame(STARTS[i] + (16.2 if _ is claude else d - .5)).resize((960, 540), Image.LANCZOS) for i, (_, d) in enumerate(SCENES)]
        S = Image.new('RGB', (1930, 8 * 550), '#000')
        for i, im in enumerate(g): S.paste(im, (i % 2 * 970, i // 2 * 550))
        S.save(HERE + '/check.png'); return
    with av.open(HERE + '/vpu-film-v6.mp4', 'w', options={'movflags': 'faststart'}) as out:
        v = out.add_stream('libx264', rate=FPS, options={'crf': '17', 'preset': 'fast'}); v.width, v.height, v.pix_fmt = W, H, 'yuv420p'
        a = out.add_stream('aac', rate=demo.SR); a.layout = 'stereo'
        for i in range(TOTAL * FPS): out.mux(v.encode(av.VideoFrame.from_image(frame(i / FPS))))
        out.mux(v.encode()); x = sound()
        for i in range(0, len(x), 1024):
            f = av.AudioFrame.from_ndarray(np.ascontiguousarray(x[i:i + 1024].T), format='fltp', layout='stereo'); f.sample_rate, f.pts = demo.SR, i; out.mux(a.encode(f))
        out.mux(a.encode())
    print('done', TOTAL, 's')


main()
