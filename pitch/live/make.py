"""A random 60 s video nobody has seen. What is in it goes to TRUTH_SEALED.json only."""
import json, os, random, av, numpy as np
from PIL import Image, ImageDraw
R=random.Random(os.urandom(16)); W,H,FPS,SR,D=640,360,30,44100,60
COL={'red':'#e63946','green':'#2a9d8f','blue':'#3a86ff','yellow':'#ffc300','purple':'#8338ec','orange':'#f77f00','white':'#ffffff','pink':'#ff70a6'}
cuts=sorted(R.sample(range(9,54,1),3));
while min(b-a for a,b in zip([0]+cuts,cuts+[D]))<8: cuts=sorted(R.sample(range(9,54,1),3))
E=[];scenes=[];edges=[0]+cuts+[D]
for i,(a,b) in enumerate(zip(edges,edges[1:])):
    bg=R.choice(['#14213d','#264653','#3d405b','#1b4332','#5c4033','#274c77']); style=R.choice(['city','hills','stripes']); scenes.append((a,b,bg,style,R.random()))
    if i: E.append(dict(t=a,what='cut'))
    t=a+R.uniform(2,3.5)
    while t<b-1.5:
        c=R.choice(list(COL)); k=R.choice(['appear','flash']); s=R.choice(['box','circle']); w=R.randint(110,190); x=R.randint(20,W-w-20); y=R.randint(20,H-w-40)
        E.append(dict(t=round(t,2),what=k,colour=c,shape=s,x=x,y=y,w=w,until=b if k=='appear' else round(t+.2,2))); t+=R.uniform(3.2,6)
bpm=R.choice([84,92,100,110,124,132,140]); q=R.uniform(15,45); quiet=(round(q,1),round(q+R.uniform(1.5,3.5),1))
json.dump(dict(events=E,bpm=bpm,silence=quiet),open('TRUTH_SEALED.json','w'),indent=1)
def pic(t):
    a,b,bg,style,r=next(s for s in scenes if s[0]<=t<s[1]); im=Image.new('RGB',(W,H),bg); d=ImageDraw.Draw(im); q=random.Random(r); l=tuple(min(255,int(bg[i:i+2],16)+35) for i in (1,3,5))
    if style=='city': [d.rectangle((i*80+5,q.randint(110,250),i*80+72,H),fill=l) for i in range(8)]
    if style=='hills': d.polygon([(0,260),(q.randint(100,250),q.randint(120,200)),(360,270),(q.randint(420,560),q.randint(130,220)),(W,260),(W,H),(0,H)],fill=l)
    if style=='stripes': [d.rectangle((0,i*60,W,i*60+28),fill=l) for i in range(6)]
    for e in E:
        if e['what']!='cut' and e['t']<=t<e['until'] and a<=e['t']<b: (d.rectangle if e['shape']=='box' else d.ellipse)((e['x'],e['y'],e['x']+e['w'],e['y']+e['w']),fill=COL[e['colour']])
    return np.asarray(im)
t=np.arange(D*SR)/SR; x=np.zeros(len(t)); ch=[(220,277.2,329.6),(185,220,277.2),(146.8,185,220),(164.8,207.7,246.9)]; beat=60/bpm
for i in range(int(D/beat/4)+1):
    on=(t>=i*4*beat)&(t<(i+1)*4*beat)
    for n in ch[i%4]: x[on]+=.08*sum(np.sin(2*np.pi*n*k*t[on])/k for k in (1,2,3))
rng=np.random.default_rng()
for i in range(int(D/beat)):
    j=int(i*beat*SR); n=np.arange(int(.18*SR))/SR; s=.7*np.sin(2*np.pi*(50*n+4*(1-np.exp(-30*n))))*np.exp(-18*n); s=s[:len(x)-j]; x[j:j+len(s)]+=s
    j+=int(beat/2*SR); n=np.arange(int(.05*SR))/SR; s=(.25*rng.standard_normal(len(n))*np.exp(-90*n))[:max(0,len(x)-j)]; x[j:j+len(s)]+=s
x[(t>=quiet[0])&(t<quiet[1])]=0; x=(x/abs(x).max()*.8).astype(np.float32)
with av.open('mystery.mp4','w') as o:
    v=o.add_stream('mpeg4',rate=FPS); v.width,v.height,v.pix_fmt,v.bit_rate=W,H,'yuv420p',3_000_000; a=o.add_stream('aac',rate=SR); a.layout='mono'
    for i in range(D*FPS): o.mux(v.encode(av.VideoFrame.from_ndarray(pic(i/FPS),format='rgb24')))
    o.mux(v.encode())
    for i in range(0,len(x),1024): f=av.AudioFrame.from_ndarray(x[None,i:i+1024],format='fltp',layout='mono'); f.sample_rate=SR; f.pts=i; o.mux(a.encode(f))
    o.mux(a.encode())
print('made')
