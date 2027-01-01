import numpy as np, sys
a=np.load('sh_audio.npy'); a=a.mean(1) if a.ndim>1 else a; sr=48000
def feats(a, gain=1.0):
    a=a*gain; W=int(.5*sr); out=[]
    edges=np.geomspace(40,16000,25)
    for i in range(0,len(a)-W,W):
        s=a[i:i+W]; rms=np.sqrt((s**2).mean())
        if 20*np.log10(rms+1e-12) < -50: out.append(None); continue   # silence: no verdict
        P=np.abs(np.fft.rfft(s*np.hanning(W)))**2; f=np.fft.rfftfreq(W,1/sr)
        b=np.array([P[(f>=lo)&(f<hi)].sum() for lo,hi in zip(edges[:-1],edges[1:])])
        b=b/b.sum()                                   # volume removed
        layers=(b>b.max()*1e-3).sum()                 # bands within 30 dB of the strongest
        high=b[edges[1:]>4000].sum()                  # share of energy above 4 kHz
        flat=np.exp(np.log(b+1e-12).mean())/b.mean()  # 0=one tone, 1=everything at once
        # onsets per second from 10 ms energy, normalised
        e=(s.reshape(-1,480)**2).mean(1); e=e/(e.mean()+1e-12)
        ons=((e[1:]>1.8*e[:-1])&(e[1:]>1)).sum()*2
        out.append((layers,high,flat,ons))
    return out
F=feats(a)
X=np.array([[np.nan]*4 if v is None else v for v in F],float)
mu=np.nanmean(X,0); sd=np.nanstd(X,0)
H=np.nanmean((X-mu)/sd,1)                      # heaviness = mean z of the 4 volume-free cues
# volume-invariance check
F2=feats(a,gain=0.1); X2=np.array([[np.nan]*4 if v is None else v for v in F2],float)
print('max change of features when volume x0.1:', np.nanmax(np.abs(X2-X)[~np.isnan(X)[:,0]],0))
rms=[20*np.log10(np.sqrt((a[i:i+24000]**2).mean())+1e-12) for i in range(0,len(a)-24000,24000)]
for k in range(len(H)):
    if k%2==0: print(f'{k*.5:5.1f}s loud {rms[k]:6.1f}dB  heavy {H[k]:+5.2f}  ' + ('#'*int(max(0,(H[k]+2)*6)) if not np.isnan(H[k]) else '(silent)'))
np.save('heavy.npy',H)
