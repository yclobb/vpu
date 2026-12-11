import cv2,numpy as np,sys,pickle,importlib;sys.path.insert(0,'../attention');import footage
mod=importlib.import_module(sys.argv[1]);STEP=float(sys.argv[2]) if len(sys.argv)>2 else 0.1;R=round(0.1/STEP)
for key,t0 in (('1120',6),('1113',8)):
  gt=pickle.load(open(f'carlos_gt_{key}.pkl','rb'))
  cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
  for t in np.arange(t0,t0+22,STEP):
    cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
  per=mod.find_subject(fr); per=per[0] if isinstance(per,tuple) else per
  hit=miss=wrong=0
  for g,b in zip(gt,per[::R]):
    if g is None: continue
    if b is None: miss+=1; continue
    d=np.hypot(b['x']+b['w']/2-g[0]-g[2]/2,b['y']+b['h']/2-g[1]-g[3]/2)
    if d<=max(g[2],g[3]): hit+=1
    else: wrong+=1
  print(sys.argv[1],key,f'correct {hit}  wrong {wrong}  missing {miss}  of {sum(g is not None for g in gt)}',flush=True)
