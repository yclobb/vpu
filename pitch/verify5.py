import av,numpy as np
P='vpu-film-v5.mp4'; c=av.open(P); a=c.streams.audio[0]; print('length',c.duration/1e6,'audio channels',a.channels)
x=np.concatenate([f.to_ndarray() for f in c.decode(audio=0)],1).T; sr=44100; w=sr//20
r=20*np.log10(np.sqrt((x[:len(x)//w*w].reshape(-1,w,2)**2).mean((1,2)))+1e-9); runs=[]
for t in np.where(r<-50)[0]/20:
    if runs and t-runs[-1][1]<.11: runs[-1][1]=t
    else: runs.append([t,t])
print('silences',[(float(a),round(float(b-a+.05),2)) for a,b in runs],'peak',round(float(abs(x).max()),2))
for n,s,e in (('piano 1',5,49),('live',52,72),('piano 2',74,145)): y=x[s*sr:e*sr]; print(n,round(float(20*np.log10(np.sqrt((y**2).mean()))),1),'dB')
print('frames',sum(1 for _ in av.open(P).decode(video=0)))
