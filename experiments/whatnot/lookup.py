"""Local TCGplayer price lookup (tcgcsv daily dump in prices/).  <1 s.
  python lookup.py WORDS... [NUM]      e.g.  python lookup.py ninjask 137     python lookup.py salamence ex 177
WORDS must all be in the card name; NUM (digits) matches the start of the card number. Add 'jp' for Japanese only.
Prints market USD and LP/MP value in A$ (LP x0.8, MP x0.6), plus a max bid (~80% of LP value)."""
import sys, os, csv, glob, json, pickle, time
D = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(D, 'prices'); IDX = os.path.join(P, 'index.pkl'); AUD = 1.55

def build():
    names = {}
    for c in (3, 85):
        try: names.update({str(g['groupId']): ('JP ' if c == 85 else '') + g['name'] for g in json.load(open(f'{P}/groups_{c}.json'))['results']})
        except Exception: pass
    rows = []
    for f in glob.glob(P + '/*.csv'):
        try:
            for r in csv.DictReader(open(f, encoding='utf-8')):
                m = r.get('marketPrice') or r.get('midPrice') or ''
                if not m or not r.get('extNumber'): continue
                rows.append((r['cleanName'].lower(), r['name'], names.get(r['groupId'], r['groupId']), r['extNumber'], r.get('extRarity', ''), r.get('subTypeName', ''), float(m), float(r['lowPrice'] or 0), r['categoryId'] == '85'))
        except Exception: pass
    pickle.dump(rows, open(IDX, 'wb')); return rows

rows = pickle.load(open(IDX, 'rb')) if os.path.exists(IDX) else build()
a = [x.lower() for x in sys.argv[1:]]; if_jp = 'jp' in a; a = [x for x in a if x != 'jp']
num = next((x for x in a if x.isdigit()), None); words = [x for x in a if x != num]
hits = [r for r in rows if all(w in r[0] for w in words) and (num is None or r[3].lstrip('0').startswith(num.lstrip('0') or '0')) and (r[8] == if_jp or not if_jp)]
hits.sort(key=lambda r: -r[6])
for r in hits[:8]:
    lp = r[6] * AUD * .8
    print(f"{r[1][:34]:34} | {r[2][:26]:26} #{r[3]:9} {r[4][:16]:16} {r[5][:12]:12} US${r[6]:7.2f} -> LP A${lp:6.2f} MP A${r[6]*AUD*.6:6.2f} max A${lp*.8:5.2f}")
if not hits: print('no match')
if len(hits) > 8: print(f'... {len(hits)-8} more (add the card number)')
