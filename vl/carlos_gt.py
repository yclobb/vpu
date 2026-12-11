# dev-only pseudo ground truth = self-trained finder (eye-checked 30/30 on 1120); agreement = centre within max(w,h)
import cv2,numpy as np,sys,pickle;sys.path.insert(0,'../attention');import footage,subject_selftrain as T
for key,t0 in (('1120',6),('1113',8)):
  cap=cv2.VideoCapture(footage.CLIPS[key][0]);fps=cap.get(5);fr=[]
  for t in np.arange(t0,t0+22,0.1):
    cap.set(1,round(t*fps));ok,f=cap.read();fr.append(cv2.resize(f,(480,300),interpolation=cv2.INTER_AREA))
  per=T.find_subject(fr)[0]
  pickle.dump([None if b is None else (b['x'],b['y'],b['w'],b['h']) for b in per],open(f'carlos_gt_{key}.pkl','wb'))
  print(key,sum(b is not None for b in per))
