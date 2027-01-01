"""Whatnot Pokemon singles deal check (AUD).
  python deal.py "card name" SETID_OR_- NUMBER_OR_- COND BID [--paid-ship]
COND: mint | nm | lp | mp | hp.  Prices: pokemontcg.io TCGplayer market (USD, NM; ~2 months stale), x condition, -> AUD.
Shipping A$8.57 per show (bundles); A$10 credit once. --paid-ship = shipping already paid this show."""
import sys, json, urllib.request, urllib.parse, functools
SHIP, CREDIT = 8.57, 10.0
MULT = {'mint': (1.0, 1.0, 1.0), 'nm': (1.0, 1.0, 1.0), 'lp': (0.8, 0.75, 0.9), 'mp': (0.6, 0.5, 0.75), 'hp': (0.35, 0.25, 0.5)}

def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'deal-check'}), timeout=20))

@functools.lru_cache(None)
def fx():
    try: return get('https://open.er-api.com/v6/latest/USD')['rates']['AUD']
    except Exception: return 1.55

def price(name, sid, num):
    q = f'name:"{name}"' + (f' set.id:{sid}' if sid != '-' else '') + (f' number:{num}' if num != '-' else '')
    d = get('https://api.pokemontcg.io/v2/cards?' + urllib.parse.urlencode({'q': q, 'pageSize': 10, 'select': 'name,number,set,tcgplayer'}))['data']
    out = []
    for c in d:
        p = (c.get('tcgplayer') or {}).get('prices') or {}
        m = max([v.get('market') or v.get('mid') or 0 for v in p.values()] or [0])
        out.append((m, f"{c['name']} {c['set']['name']} #{c['number']}"))
    return sorted(out, reverse=True)

def verdict(name, sid, num, cond, bid, paid=False):
    hits = price(name, sid, num)
    if not hits: return f'{name}: no price found'
    usd, label = hits[0]; r = fx(); lo_m, m, hi_m = MULT[cond][1], MULT[cond][0], MULT[cond][2]
    val = usd * r * m
    cost = bid + (0 if paid else SHIP)
    ratio = cost / val if val else 99
    v = 'STEAL' if ratio <= .6 else 'GOOD' if ratio <= .8 else 'FAIR' if ratio <= 1 else 'OVERPAY'
    maxbid = max(0, 0.8 * val - (0 if paid else SHIP))
    s = (f"{label} [{cond.upper()}] worth ~A${val:.2f} (A${usd*r*lo_m:.0f}-{usd*r*hi_m:.0f})\n"
         f"bid A${bid:.0f} + ship {0 if paid else SHIP} = A${cost:.2f} ({ratio*100:.0f}% of value) -> {v}\n"
         f"good-deal max bid: A${maxbid:.0f}" + ('' if paid else f"  | A${CREDIT:.0f} credit -> first win costs A${max(0,cost-CREDIT):.2f}"))
    if len(hits) > 1 and num == '-': s += f"\n(other matches: {', '.join(h[1] for h in hits[1:3])})"
    return s

if __name__ == '__main__':
    a = sys.argv[1:]; paid = '--paid-ship' in a; a = [x for x in a if x != '--paid-ship']
    print(verdict(a[0], a[1], a[2], a[3].lower(), float(a[4]), paid))
