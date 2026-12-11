import cv2,numpy as np,sys;sys.path.insert(0,'../attention');import footage,subject_v2 as S,overlay as O
key,t0=sys.argv[1],float(sys.argv[2])
cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
for t in np.arange(t0,t0+22,0.1):
  cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
n=len(fr);g=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in fr];cams=[(0,0)]
for a,b in zip(g[:-1],g[1:]):
  (dx,dy),r=cv2.phaseCorrelate(a.astype(np.float32),b.astype(np.float32));cams.append((dx,dy) if r>0.1 else cams[-1])
print('cam dx median',np.median([c[0] for c in cams]),'frac |dx|>=3',np.mean([abs(c[0])>=3 for c in cams]))
ov=S.still_overlay(g,cams)
cands=[S.candidates(fr[i],g[i-1] if i else None,cams[i],ov) for i in range(n)]
print('cands/frame',np.mean([len(c) for c in cands]))
ch=S._chains(cands,cams)
sc=sorted(ch,key=lambda c:-S._score(c,cams))[:8]
for c in sc:
  xs=[b[0]+b[2]/2 for _,b in c];ys=[b[1]+b[3]/2 for _,b in c]
  print(round(S._score(c,cams),1),len(c),'x',int(np.median(xs)),'xstd',round(np.std(xs),1),'y',int(np.median(ys)),'ystd',round(np.std(ys),1),'wh',int(np.median([b[2] for _,b in c])),int(np.median([b[3] for _,b in c])))
print('--- chains near x 168')
for c in sorted(ch,key=len,reverse=True):
  xs=[b[0]+b[2]/2 for _,b in c]
  if abs(np.median(xs)-168)<30 and len(c)>=5:
    ys=[b[1]+b[3]/2 for _,b in c];print(round(S._score(c,cams),1),len(c),'frames',c[0][0],c[-1][0],'xstd',round(np.std(xs),1),'ystd',round(np.std(ys),1),'wh',int(np.median([b[2] for _,b in c])),int(np.median([b[3] for _,b in c])))
