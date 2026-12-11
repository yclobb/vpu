import cv2,numpy as np,sys,pickle;sys.path.insert(0,'../attention');import footage,subject_v2 as S,player as P
for key,t0 in (('1120',6),('1113',8)):
  gt=pickle.load(open(f'carlos_gt_{key}.pkl','rb'))
  cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
  for t in np.arange(t0,t0+22,0.1):
    cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
  g=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in fr];cams=[(0,0)]
  for a,b in zip(g[:-1],g[1:]):
    (dx,dy),r=cv2.phaseCorrelate(a.astype(np.float32),b.astype(np.float32));cams.append((dx,dy) if r>0.1 else cams[-1])
  ov=S.still_overlay(g,cams)
  rv=rp=n=0;gx=[]
  for i,gg in enumerate(gt):
    if gg is None: continue
    n+=1;gx.append((gg[0]+gg[2]/2,gg[1]+gg[3]/2,gg[2],gg[3]))
    near=lambda x,y,w,h: np.hypot(x+w/2-gg[0]-gg[2]/2,y+h/2-gg[1]-gg[3]/2)<=max(gg[2],gg[3])
    cs=S.candidates(fr[i],g[i-1] if i else None,cams[i],ov)
    rv+=any(near(*c[:4]) for c in cs)
    rp+=any(near(b['x'],b['y'],b['w'],b['h']) for b in P.salient_blobs(fr[i]))
  gx=np.array(gx);print(key,'gt centre x med',np.median(gx[:,0]),'y range',gx[:,1].min(),gx[:,1].max(),'wh',np.median(gx[:,2]),np.median(gx[:,3]))
  print(key,f'candidate recall v2 {rv}/{n}  player blobs {rp}/{n}')
