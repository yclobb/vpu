import json,sys
from lib import ask
sys.stdout.reconfigure(encoding='utf-8')
st=json.load(open('state.json'))
r=json.loads(ask('/',"JSON.stringify([...document.querySelectorAll('ytd-video-renderer')].map(e=>{let a=e.querySelector('a#video-title');return a&&[a.title||a.innerText,a.href.split('&')[0],(e.querySelector('badge-shape')||{}).innerText||'']}).concat([...document.querySelectorAll('a.shortsLockupViewModelHostEndpoint[title],ytm-shorts-lockup-view-model a[title]')].map(a=>[a.title,a.href,'short'])).filter(Boolean).slice(0,22))"))
st['results']=r; json.dump(st,open('state.json','w')); [print(k,'|',q[0][:95],'|',q[2].strip()) for k,q in enumerate(r)]
