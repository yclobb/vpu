"""Lucas's piano recording -> notes (spectrum explained by harmonic templates, KL-NMF) -> soft synth. piano.npy -> synth.npy, notes.npy"""
import numpy as np
SR=22050; N=4096; HOP=441                                   # 20 ms
x=np.load('piano.npy').astype(np.float32)
X=np.r_[np.zeros(N//2,np.float32),x,np.zeros(N//2,np.float32)]
V=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(X,N)[::HOP]*np.hanning(N),axis=1)).T.astype(np.float32); f=np.fft.rfftfreq(N,1/SR)
keep=(f>50)&(f<4500); V=V[keep]; fk=f[keep]; V/=V.max()
M=np.arange(33,97); W=[]
for m in M:
    f0=440*2**((m-69)/12)
    for tilt in (.45,.7):                                    # dull and bright version of every key
        w=sum(tilt**(h-1)*np.exp(-.5*((fk-h*f0*np.sqrt(1+.0003*h*h))/7.5)**2) for h in range(1,11)); W.append(w/w.sum())
noise=np.ones_like(fk)/len(fk); W=np.array(W+[noise]).T.astype(np.float32)
H=np.ones((W.shape[1],V.shape[1]),np.float32)*V.mean()
for it in range(120): H*=(W.T@(V/(W@H+1e-9)))/(W.sum(0)[:,None]+.02)
A=H[:-1:2]+H[1:-1:2]; A/=np.percentile(A.max(0),95)
notes=[]
for k,m in enumerate(M):
    a=np.convolve(A[k],np.ones(3)/3,'same'); i=0
    while i<len(a):
        if a[i]>.09:
            j=i
            while j<len(a) and a[j]>.035:
                if j>i+6 and a[j]>1.6*a[j-4] and a[j]>.12: break      # struck again
                j+=1
            if (j-i)*.02>=.08: notes.append((i*.02,j*.02,int(m),float(a[i:j].max())))
            i=max(j,i+1)
        else: i+=1
notes.sort(); n=np.array(notes)
def ghost(r):                                                # weak next to what sounds at the same time, or a faint overtone of a lower note
    near=n[(n[:,0]<r[0]+.12)&(n[:,1]>r[0])]; top=near[:,3].max(); over=near[(near[:,3]>1.6*r[3])&np.isin(r[2]-near[:,2],(12,19,24,28,31))]
    return r[3]<.28*top or len(over)>0 and r[3]<.5 or r[1]-r[0]<.1 and r[3]<.5
n=n[[not ghost(r) for r in n]]; np.save('notes.npy',n); print(len(n),'notes, range',n[:,2].min(),n[:,2].max(),'median length',round(float(np.median(n[:,1]-n[:,0])),2))
out_sr=44100; out=np.zeros(int((len(x)/SR+3)*out_sr))
for t0,t1,m,v in n:                                          # two detuned soft voices, slow-ish attack, filter closes as the note fades
    d=t1-t0+.35; t=np.arange(int(d*out_sr))/out_sr; f0=440*2**((m-69)/12); env=np.minimum(t/.018,1)*np.exp(-t*.9)*np.clip((d-t)/.35,0,1)
    s=0
    for det in (-.0022,.0022):
        for h in range(1,9):
            if h*f0<9000: s=s+np.sin(2*np.pi*h*f0*(1+det)*t+h*.7)*h**-1.25*np.exp(-t*(h-1)*1.1)
    i=int(t0*out_sr); out[i:i+len(t)]+=min(v,1.2)**.7*env*s
d=int(.31*out_sr); e=out.copy()
for g,k in ((.22,1),(.1,2)): e[d*k:]+=g*out[:-d*k]           # light echo
e=np.tanh(e/np.percentile(np.abs(e),99.7)*.9)*.8; np.save('synth.npy',e.astype(np.float32))
def chroma(y,sr):
    n2=8192 if sr>30000 else 4096; h=sr//10; S=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.r_[y,np.zeros(n2)],n2)[::h]*np.hanning(n2),axis=1)); q=np.fft.rfftfreq(n2,1/sr); s=(q>100)&(q<2000); p=np.round(69+12*np.log2(q[s]/440)).astype(int)%12
    return np.array([S[:,s][:,p==c].sum(1) for c in range(12)])
a,b=chroma(x,SR),chroma(e,out_sr); L=min(a.shape[1],b.shape[1]); a,b=a[:,:L],b[:,:L]; loud=a.sum(0)>np.percentile(a.sum(0),15)
cc=lambda u,v:np.array([np.corrcoef(u[:,i],v[:,i])[0,1] for i in range(L)])[loud]
print('note match each 0.1 s: median',round(float(np.nanmedian(cc(a,b))),2),'| same synth 7 s out of step:',round(float(np.nanmedian(cc(a,np.roll(b,70,1)))),2))
