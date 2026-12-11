# dev sweep: cache cands/evidence once, vary pop_w and none
import cv2,numpy as np,sys,pickle;sys.path.insert(0,'../attention');import footage,subject_v2 as S
STEP=1/30;R=3
for key,t0 in (('1120',6),('1113',8)):
  gt=pickle.load(open(f'carlos_gt_{key}.pkl','rb'))
  cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
  for t in np.arange(t0,t0+22,STEP):
    cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
  g=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in fr];cams=[(0,0)]
  for a,b in zip(g[:-1],g[1:]):
    (dx,dy),r=cv2.phaseCorrelate(a.astype(np.float32),b.astype(np.float32));cams.append((dx,dy) if r>0.1 else cams[-1])
  ov=S.still_overlay(g,cams);cands=[S.candidates(fr[i],g[i-1] if i else None,cams[i],ov) for i in range(len(fr))]
  fe=S.follow_evidence(cands,cams)
  for pw in (0.5,1.0,2.0):
    for nn in (-0.2,0.2,0.5,0.8):
      em=[e+pw*np.array([c[5] for c in cs]) for e,cs in zip(fe,cands)];path=S.viterbi(cands,em,none=nn)
      h=w=m=0
      for gi,gg in enumerate(gt):
        if gg is None: continue
        i=gi*R;k=path[i]
        if k>=len(cands[i]): m+=1;continue
        c=cands[i][k];d=np.hypot(c[0]+c[2]/2-gg[0]-gg[2]/2,c[1]+c[3]/2-gg[1]-gg[3]/2)
        if d<=max(gg[2],gg[3]): h+=1
        else: w+=1
      print(key,'pop',pw,'none',nn,f'correct {h} wrong {w} missing {m}',flush=True)
