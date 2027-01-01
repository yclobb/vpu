"""cut GD's sprite sheets into one PNG per named sprite (local use only; the art is RobTop's: never commit or share).
python extract.py GD_RESOURCES OUTDIR  -> OUTDIR/<sheet>/<sprite>.png + OUTDIR/index.tsv (sheet, name, w, h, rotated)"""
import sys, os, re, plistlib
from PIL import Image
R, O = sys.argv[1], sys.argv[2]; SHEETS = ['GJ_GameSheet', 'GJ_GameSheet02', 'GJ_GameSheet03', 'GJ_GameSheet04', 'GJ_GameSheetGlow', 'GJ_GameSheetEditor', 'FireSheet_01', 'DungeonSheet', 'GJ_ParticleSheet']
num = lambda s: [float(x) for x in re.findall(r'-?[\d.]+', s)]
os.makedirs(O, exist_ok=True); idx = open(f'{O}/index.tsv', 'w', encoding='utf-8'); n = 0
for sh in SHEETS:
    p = f'{R}/{sh}-hd.plist'
    if not os.path.exists(p): continue
    d = plistlib.load(open(p, 'rb')); im = Image.open(f"{R}/{d['metadata']['textureFileName'] if 'textureFileName' in d['metadata'] else sh + '-hd.png'}").convert('RGBA'); os.makedirs(f'{O}/{sh}', exist_ok=True)
    for name, f in d['frames'].items():
        x, y, w, h = num(f.get('textureRect') or f['frame']); rot = f.get('textureRotated', f.get('rotated', False))
        c = im.crop((int(x), int(y), int(x + (h if rot else w)), int(y + (w if rot else h))))
        if rot: c = c.rotate(90, expand=True)
        c.save(f'{O}/{sh}/{name}'); idx.write(f'{sh}\t{name}\t{int(w)}\t{int(h)}\t{int(rot)}\n'); n += 1
print('sprites', n)
