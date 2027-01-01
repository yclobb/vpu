"""python step.py CHOICE WANT "honest reason" [SECONDS] [WHAT]
START | STAY | SWIPE | BACK | REWATCH | SEARCH (WHAT = words) | OPEN (WHAT = result number) | FEED (back to Shorts) | LEAVE
Logs the choice, does it, waits, shows VPU's notes. What was watched goes to titles.tsv unread."""
import sys, os, time, json, urllib.parse, urllib.request
from lib import ask
sys.stdout.reconfigure(encoding='utf-8')
def w(p): return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9414' + p, b'', method='POST'), timeout=20).read())
info = lambda: json.loads(ask('/', "(()=>{let v=window.__main&&__main();return JSON.stringify([location.href,document.title,v&&v.duration||0,v?v.paused:true,!!document.querySelector('form[action*=\"sorry\"],#captcha-form')||location.href.includes('/sorry/'),document.querySelector('.ad-showing,ytd-ad-slot-renderer[is-active],ytd-reel-video-renderer[is-active] ytd-ad-slot-renderer')!=null])})()") or '["","",0,true,false,false]')
c, want, why = sys.argv[1:4]; wait = float(sys.argv[4]) if len(sys.argv) > 4 else 9; what = sys.argv[5] if len(sys.argv) > 5 else ''
F = 'state.json'; st = json.load(open(F)) if os.path.exists(F) else dict(n=0, begun=time.time(), where='feed')
mins = lambda: (time.time() - st['begun']) / 60
s = w('/state'); i = info()
if c != 'START':
    open('log.tsv', 'a', encoding='utf-8').write(f"{st['n']}\t{time.strftime('%H:%M:%S')}\t{st['where']}\t{s['seen']}\t{c}{' ' + what if what else ''}\t{want}\t{why}\n")
    if c not in ('STAY', 'REWATCH') and st['where'] != 'results': open('titles.tsv', 'a', encoding='utf-8').write(f"{st['n']}\t{st['where']}\t{i[0].split('com/')[-1]}\t{i[2]:.0f}\t{s['seen']}\t{i[1]}\n")
if c != 'START':
    t = i[1].replace(' - YouTube', '').replace('[', '(').replace(']', ')'); now = time.strftime('%H:%M'); u = i[0].split('&')[0]
    on = f'picking from search results' if st['where'] == 'results' else f"#{st['n']} [{t}]({u})"
    did = dict(STAY='stayed', SWIPE=f"swiped after {s['seen']:.0f} s", BACK='went back', REWATCH='watched it again', SEARCH=f'searched "{what}"', OPEN=f'opened result {what}', FEED='went back to the feed', LEAVE='LEFT')[c]
    open('feed.md', 'a', encoding='utf-8').write(f"- {now} {on}: {did}. {why}\n")
if c == 'LEAVE': print('left after', st['n'], 'videos,', round(mins(), 1), 'min'); sys.exit()
def moved(old):
    for _ in range(80):
        time.sleep(.1); j = info()
        if j[0] != old and (j[2] or '/results' in j[0]): return True
    print('PAGE DID NOT MOVE')
if c == 'SEARCH': ask('/go', 'https://www.youtube.com/results?search_query=' + urllib.parse.quote_plus(what)); moved(i[0]); time.sleep(3); st['where'] = 'results'
if c == 'OPEN': r = st['results'][int(what)]; ask('/go', r[1]); moved(i[0]); st['where'] = 'search'; st['n'] += 1
if c == 'FEED': ask('/go', 'https://www.youtube.com/shorts'); moved(i[0]); st['where'] = 'feed'; st['n'] += 1
if c in ('SWIPE', 'BACK'):
    if st['where'] == 'search': st['where'] = 'feed after search'
    ask('/down' if c == 'SWIPE' else '/up'); moved(i[0]); st['n'] += 1
if c == 'REWATCH': ask('/', '__main().currentTime=0;__main().play();1')
if c == 'START': st['n'] = 1
if c not in ('STAY',): time.sleep(.3); w('/new')
if st['where'] == 'results':
    json.dump(st, open(F, 'w')); time.sleep(2); import list as _l; sys.exit()
    st['results'] = r; json.dump(st, open(F, 'w')); print('RESULTS for', what); [print(k, '|', q[0][:90], '|', q[2].strip(), '| short' if '/shorts/' in q[1] else '') for k, q in enumerate(r)]; sys.exit()
json.dump(st, open(F, 'w')); time.sleep(wait); s = w('/notes'); i = info()
if i[4]: print('BOT CHECK ON PAGE')
print(f"#{st['n']} {st['where']} | {s['seen']} s in, length {i[2]:.0f} s{', PAUSED' if i[3] else ''}{', AD' if i[5] else ''} | sound {s['heard']} s, peak {s['loud']} | {mins():.1f} min\nSEEN: {'; '.join(s['ev']) or '-'}\nHEARD: {'; '.join(s['snd']) or '-'}")
