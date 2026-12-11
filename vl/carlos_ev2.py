import cv2,numpy as np,sys,pickle;sys.path.insert(0,'../attention');import footage,subject_v2 as S
STEP=float(sys.argv[1]) if len(sys.argv)>1 else 0.1
for key,t0 in (('1120',6),('1113',8)):
  gt=pickle.load(open(f'carlos_gt_{key}.pkl','rb'))
  cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
  for t in np.arange(t0,t0+22,STEP):
    cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
  g=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in fr];cams=[(0,0)]
  for a,b in zip(g[:-1],g[1:]):
    (dx,dy),r=cv2.phaseCorrelate(a.astype(np.float32),b.astype(np.float32));cams.append((dx,dy) if r>0.1 else cams[-1])
  ov=S.still_overlay(g,cams);cands=[S.candidates(fr[i],g[i-1] if i else None,cams[i],ov) for i in range(len(fr))]
  ev=S.follow_evidence(cands,cams);sub=[];oth=[];top=0;nn=0
  for i in range(len(fr)):
    q=i*STEP/0.1
    if abs(q-round(q))>1e-6 or round(q)>=len(gt) or gt[round(q)] is None: continue
    gg=gt[round(q)]
    ks=[k for k,c in enumerate(cands[i]) if np.hypot(c[0]+c[2]/2-gg[0]-gg[2]/2,c[1]+c[3]/2-gg[1]-gg[3]/2)<=max(gg[2],gg[3])]
    if not ks: continue
    nn+=1;sb=max(ev[i][k] for k in ks);sub.append(sb);o=[ev[i][k] for k in range(len(cands[i])) if k not in ks];oth+=o
    top+= sb>=max(o) if o else 1
  print(key,'subject ev mean',round(np.mean(sub),2),'others mean',round(np.mean(oth),2),'others >0.3 per frame',round(np.mean(np.array(oth)>0.3)*np.mean([len(c) for c in cands]),1),'subject is top',top,'/',nn)
  print(' cams dx sample',[round(c[0]) for c in cams[1:15]])
